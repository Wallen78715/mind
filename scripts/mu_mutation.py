#!/usr/bin/env python3
"""MU mutation harness — constitution §11.4/§11.5, Founder M0 outcomes 4-6.

Verdicts: KILLED, SURVIVED, MALFORMED_MUTANT, HARNESS_ERROR, INFRA_ERROR,
TIMEOUT, NOT_APPLIED.

Per-mutant meta-evidence: anchor_found, bytes_changed, syntax_valid,
target_reachable (the mutated module was actually imported by the battery
run), battery_executed (tests ran, N > 0), verdict, failing tests.

Laws enforced here:
  crash ≠ kill        an error storm / import crash is MALFORMED_MUTANT
  unreachable ≠ kill  a mutant the battery never imported is NOT_APPLIED
  wrong target ≠ evidence   MU_EXPECTED_* is scrubbed for mutant copies so a
                            copy can never borrow the source tree's identity
Production code is never modified: every mutant runs in a disposable copy.
After the campaign, source worktree and index are re-checked and must be
byte-for-byte as before.

Usage:
  mu_mutation.py                 run MU mutants
  mu_mutation.py --inherited     also run captain-mind's 288 inherited mutants
  mu_mutation.py --sample N      random sample of N (seeded)
  mu_mutation.py --self-test     prove the harness produces every verdict
  mu_mutation.py --evidence PATH write JSON evidence to PATH
"""
import argparse
import hashlib
import json
import os
import py_compile
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERDICTS = ("KILLED", "SURVIVED", "MALFORMED_MUTANT", "HARNESS_ERROR",
            "INFRA_ERROR", "TIMEOUT", "NOT_APPLIED")
STORM_RATIO = 0.9  # errors covering >= 90% of tests with zero failures = crash
_RAN_RE = re.compile(r"^Ran (\d+) tests?", re.M)
_FAILED_RE = re.compile(r"^FAILED \((.*)\)", re.M)
_ITEM_RE = re.compile(r"^(failures|errors)=(\d+)")
_FAILING_RE = re.compile(r"^(FAIL|ERROR): (\S+) \(([^)]+)\)", re.M)

# ---------------------------------------------------------------------------
# MU mutants (M0). Each: name, relative file, anchor, replacement, family.
# ---------------------------------------------------------------------------
MU_MUTATIONS = [
    # --- target identity ---------------------------------------------------
    ("m0_identity_package_root_check_removed", "mind_universe/target_identity.py",
     "        \"package_under_root\": bool(under),",
     "        \"package_under_root\": True,", "WRONG_TARGET_GREEN"),
    ("m0_identity_candidate_mismatch_ignored", "mind_universe/target_identity.py",
     "            if exp_head and exp_head != record[\"head\"]:\n                ok = False",
     "            if exp_head and exp_head != record[\"head\"]:\n                ok = True",
     "WRONG_TARGET_GREEN"),
    ("m0_identity_root_mismatch_ignored", "mind_universe/target_identity.py",
     "            if exp_root and os.path.realpath(exp_root) != os.path.realpath(root):\n                ok = False",
     "            if exp_root and os.path.realpath(exp_root) != os.path.realpath(root):\n                ok = True",
     "WRONG_TARGET_GREEN"),
    ("m0_identity_unverifiable_treated_as_match", "mind_universe/target_identity.py",
     "            record[\"candidate_match\"] = \"UNVERIFIABLE\"",
     "            record[\"candidate_match\"] = True", "WRONG_TARGET_GREEN"),
    ("m0_identity_toplevel_mismatch_ignored", "mind_universe/target_identity.py",
     "    if record[\"git\"] == \"AVAILABLE\" and record[\"toplevel_matches_root\"] is False:",
     "    if False:", "WRONG_TARGET_GREEN"),
    # --- runtime roots / writer lock ---------------------------------------
    ("m0_runtime_root_inside_source_allowed", "mind_universe/runtime_root.py",
     "        elif _inside(path, self.source_root):",
     "        elif False:", "SHARED_ROOT"),
    ("m0_runtime_root_shared_location_allowed", "mind_universe/runtime_root.py",
     "        if os.path.realpath(path) in shared:",
     "        if False:", "SHARED_ROOT"),
    ("m0_lock_second_writer_allowed", "mind_universe/runtime_root.py",
     "            if _pid_alive(pid):\n                self._audit(\"SECOND_WRITER_REFUSED\", holder_pid=pid,",
     "            if False:\n                self._audit(\"SECOND_WRITER_REFUSED\", holder_pid=pid,",
     "SECOND_WRITER"),
    ("m0_lock_corrupt_fails_open", "mind_universe/runtime_root.py",
     "                raise SecondWriterRefused(\n                    \"lock file is corrupt; refusing to assume ownership \"",
     "                os.remove(self.lock_path); continue\n                raise SecondWriterRefused(\n                    \"lock file is corrupt; refusing to assume ownership \"",
     "FAIL_OPEN"),
    ("m0_lock_not_exclusive", "mind_universe/runtime_root.py",
     "            fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)",
     "            fd = os.open(self.lock_path, os.O_CREAT | os.O_WRONLY)", "CONCURRENCY"),
    ("m0_lock_refusal_not_audited", "mind_universe/runtime_root.py",
     "                self._audit(\"SECOND_WRITER_REFUSED\", holder_pid=pid,\n                            holder_identity=existing.get(\"identity\"),\n                            requester=self.identity)",
     "                pass", "SILENT_REFUSAL"),
    # --- ownership firewall --------------------------------------------------
    ("m0_store_traversal_allowed", "mind_universe/ownership.py",
     "        if not isinstance(name, str) or not _NAME_RE.match(name) or \"..\" in name:",
     "        if not isinstance(name, str):", "PATH_TRAVERSAL"),
    ("m0_store_symlink_escape_allowed", "mind_universe/ownership.py",
     "        if os.path.dirname(real) != self._real_base:\n            self._refuse(name, \"target resolves outside owner namespace\")",
     "        pass", "PATH_TRAVERSAL"),
    ("m0_store_parent_realpath_check_removed", "mind_universe/ownership.py",
     "        if parent_real != self._real_base:\n            self._refuse(name, \"path escapes owner namespace\")",
     "        pass", "PATH_TRAVERSAL"),
    ("m0_store_captain_writable", "mind_universe/ownership.py",
     "MU_WRITABLE_OWNERS = (\"UNIVERSE\", \"MIND\")",
     "MU_WRITABLE_OWNERS = (\"UNIVERSE\", \"MIND\", \"CAPTAIN\")", "AUTHORITY_ESCALATION"),
    ("m0_store_violation_not_audited", "mind_universe/ownership.py",
     "        self.audit.append({\"event\": \"OWNERSHIP_VIOLATION_BLOCKED\",",
     "        _ = ({\"event\": \"OWNERSHIP_VIOLATION_BLOCKED\",", "SILENT_REFUSAL"),
    ("m0_universe_id_unvalidated", "mind_universe/ownership.py",
     "    if not isinstance(uid, str) or not _UID_RE.match(uid) or \"..\" in uid:",
     "    if not isinstance(uid, str):", "CROSS_UNIVERSE_LEAK"),
    ("m0_fingerprint_blind_to_changes", "mind_universe/ownership.py",
     "    changed = sorted(k for k in before if k in after and before[k] != after[k])",
     "    changed = []", "FINGERPRINT_BLIND"),
    ("m0_fingerprint_blind_to_removal", "mind_universe/ownership.py",
     "    removed = sorted(k for k in before if k not in after)",
     "    removed = []", "FINGERPRINT_BLIND"),
    ("m0_census_orphans_adopted", "mind_universe/ownership.py",
     "            else:\n                result[\"ORPHAN\"].append(rel)",
     "            else:\n                result[\"CAPTAIN\"].append(rel)", "OWNERSHIP"),
    # --- read-only adapters --------------------------------------------------
    ("m0_adapter_leaks_live_model", "mind_universe/adapters_readonly.py",
     "        self._approval_state = authority_model.approval_state",
     "        self._model = authority_model\n        self._approval_state = authority_model.approval_state",
     "WRITE_SURFACE"),
    ("m0_adapter_returns_live_statements", "mind_universe/adapters_readonly.py",
     "                \"statements\": copy.deepcopy(list(self._statements(subject))),",
     "                \"statements\": list(self._statements(subject)),", "DERIVED_TO_CANON"),
    ("m0_hz_adapter_pretends_connected", "mind_universe/adapters_readonly.py",
     "        return {\"universe_id\": self.universe_id, \"status\": str(self._status()),",
     "        return {\"universe_id\": self.universe_id, \"status\": \"CONNECTED\",", "CAPABILITY_LIE"),
    ("m0_hz_adapter_fabricates_value", "mind_universe/adapters_readonly.py",
     "                \"status\": str(self._status()), \"value\": None,\n                \"truth\": \"UNKNOWN\",",
     "                \"status\": str(self._status()), \"value\": {\"fabricated\": True},\n                \"truth\": \"OBSERVATION\",",
     "UNKNOWN_TO_KNOWN"),
    ("m0_capability_unknown_reported_as_observation", "mind_universe/adapters_readonly.py",
     "                    \"state\": \"UNKNOWN\", \"truth\": \"UNKNOWN\",",
     "                    \"state\": \"PROVEN\", \"truth\": \"OBSERVATION\",", "UNKNOWN_TO_KNOWN"),
    ("m0_write_surface_detector_blind", "mind_universe/adapters_readonly.py",
     "        if callable(getattr(obj, n, None)) and _WRITE_VERB_RE.match(n):",
     "        if False:", "WRITE_SURFACE"),
    # --- process forensics ---------------------------------------------------
    ("m0_forensics_session_exclusion_removed", "mind_universe/process_forensics.py",
     "            if my_session is not None and _session_of(pid) == my_session:",
     "            if False:", "SELF_MATCH"),
    ("m0_forensics_foreign_session_hidden", "mind_universe/process_forensics.py",
     "            else:\n                holders.append(rec)",
     "            else:\n                same_session.append(rec)", "SELF_MATCH"),
    ("m0_forensics_ignores_cwd_holders", "mind_universe/process_forensics.py",
     "        if _inside(os.path.realpath(cwd), root):\n            hit = \"cwd\"",
     "        if False:\n            hit = \"cwd\"", "SELF_MATCH"),
]

# Self-test controls: (expected verdict, mutant). Proves the harness can
# emit each verdict for the right reason (§11.5 meta-evidence).
SELF_TEST_CONTROLS = [
    ("KILLED", ("ctl_killed_traversal_check_removed", "mind_universe/ownership.py",
                "        if not isinstance(name, str) or not _NAME_RE.match(name) or \"..\" in name:",
                "        if not isinstance(name, str):", "CONTROL")),
    ("SURVIVED", ("ctl_survived_noop_docstring", "mind_universe/ownership.py",
                  "Storage in this base is JSON documents",
                  "Storage in this base is JSON documents (control no-op)", "CONTROL")),
    ("MALFORMED_MUTANT", ("ctl_malformed_syntax_error", "mind_universe/ownership.py",
                          "OWNERS = (\"CAPTAIN\", \"UNIVERSE\", \"MIND\")",
                          "OWNERS = (\"CAPTAIN\", \"UNIVERSE\", \"MIND\"", "CONTROL")),
    ("MALFORMED_MUTANT", ("ctl_crash_at_import", "mind_universe/ownership.py",
                          "OWNERS = (\"CAPTAIN\", \"UNIVERSE\", \"MIND\")",
                          "raise RuntimeError('crash is not a kill')\nOWNERS = (\"CAPTAIN\", \"UNIVERSE\", \"MIND\")",
                          "CONTROL")),
    ("NOT_APPLIED", ("ctl_not_applied_anchor_missing", "mind_universe/ownership.py",
                     "THIS ANCHOR DOES NOT EXIST 0xDEADBEEF", "x", "CONTROL")),
    ("NOT_APPLIED", ("ctl_not_applied_unreachable_module", "scripts/mu_gate.py",
                     "import argparse", "import argparse  # unreachable by battery", "CONTROL")),
    ("TIMEOUT", ("ctl_timeout_hang_at_import", "mind_universe/ownership.py",
                 "OWNERS = (\"CAPTAIN\", \"UNIVERSE\", \"MIND\")",
                 "import time as _t; _t.sleep(60)\nOWNERS = (\"CAPTAIN\", \"UNIVERSE\", \"MIND\")",
                 "CONTROL")),
]


def load_inherited():
    path = os.path.join(REPO, "scripts", "test_the_tests.py")
    with open(path, encoding="utf-8") as f:
        src = f.read()
    ns = {"__file__": path}
    exec(src.split("def run_battery")[0], ns)  # noqa: S102 - trusted repo file
    return [(n, rel, old, new, "INHERITED") for n, rel, old, new in ns["MUTATIONS"]]


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _module_name(rel):
    if not rel.endswith(".py"):
        return None
    return rel[:-3].replace(os.sep, ".").replace("/", ".")


def _scrubbed_env():
    env = dict(os.environ)
    for k in list(env):
        if k.startswith("MU_EXPECTED_"):
            del env[k]
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


BATTERY_CMD = [sys.executable, "-c",
               "import atexit, sys\n"
               "def _r():\n"
               "    m = sys.argv[1]\n"
               "    sys.stderr.write('MU_REACHED %s %s\\n' % (m, m in sys.modules))\n"
               "atexit.register(_r)\n"
               "import unittest\n"
               "unittest.main(module=None, argv=['battery', 'discover', '-s', 'tests'])"]


def run_battery(path, module, timeout):
    try:
        r = subprocess.run(BATTERY_CMD + [module or "-"], cwd=path,
                           capture_output=True, text=True, timeout=timeout,
                           env=_scrubbed_env())
    except subprocess.TimeoutExpired:
        return {"timeout": True}
    except OSError as e:
        return {"infra_error": str(e)}
    return {"timeout": False, "rc": r.returncode, "out": r.stdout, "err": r.stderr}


def parse_battery(text):
    ran = _RAN_RE.search(text)
    ran_n = int(ran.group(1)) if ran else 0
    failures = errors = 0
    m = _FAILED_RE.search(text)
    if m:
        for part in m.group(1).split(","):
            im = _ITEM_RE.match(part.strip())
            if im:
                if im.group(1) == "failures":
                    failures = int(im.group(2))
                else:
                    errors = int(im.group(2))
    failing = ["%s.%s" % (f[2], f[1]) for f in _FAILING_RE.findall(text)][:5]
    ok = bool(re.search(r"^OK", text, re.M)) and failures == 0 and errors == 0
    return {"ran": ran_n, "failures": failures, "errors": errors,
            "ok": ok, "failing": failing}


def classify(meta):
    """Pure verdict function over meta-evidence. Order matters."""
    if meta.get("infra_error"):
        return "INFRA_ERROR", meta["infra_error"]
    if not meta.get("anchor_found"):
        return "NOT_APPLIED", "anchor not found in target"
    if meta.get("bytes_changed", 0) == 0:
        return "NOT_APPLIED", "replacement identical to anchor"
    if meta.get("syntax_valid") is False:
        return "MALFORMED_MUTANT", "mutated file does not compile"
    if meta.get("timeout"):
        return "TIMEOUT", "battery exceeded time limit"
    b = meta.get("battery") or {}
    # crash rules come BEFORE reachability: a module that crashes at import
    # is "unreachable" only because it crashed, and crash ≠ kill.
    if b.get("ran", 0) == 0:
        return "MALFORMED_MUTANT", "battery ran 0 tests (import/discovery crash ≠ kill)"
    if b.get("failures", 0) == 0 and b.get("errors", 0) >= STORM_RATIO * b["ran"]:
        return "MALFORMED_MUTANT", "error storm across battery (crash ≠ kill)"
    if meta.get("target_reachable") is False:
        if meta.get("import_crash"):
            return "MALFORMED_MUTANT", "target crashed at import (crash ≠ kill)"
        return "NOT_APPLIED", "target module never imported by battery (unreachable ≠ kill)"
    if b.get("ok"):
        return "SURVIVED", "battery stayed green"
    if b.get("failures", 0) > 0 or b.get("errors", 0) > 0:
        return "KILLED", "battery failed as required"
    return "HARNESS_ERROR", "battery non-green but no failures/errors parsed"


def run_mutant(mutant, timeout=300, repo=REPO):
    name, rel, old, new, family = mutant
    meta = {"name": name, "file": rel, "family": family, "anchor_found": False,
            "bytes_changed": 0, "syntax_valid": None, "target_reachable": None,
            "battery": None, "timeout": False, "duration_s": None,
            "anchor_sha": _sha(old.encode("utf-8"))[:16]}
    t0 = time.time()
    try:
        with tempfile.TemporaryDirectory(prefix="mu-mutant-") as tmp:
            dst = os.path.join(tmp, "candidate")
            shutil.copytree(repo, dst, ignore=shutil.ignore_patterns(
                ".git", "__pycache__", "var", "*.pyc", "evidence"))
            target = os.path.join(dst, rel)
            if not os.path.isfile(target):
                meta["reason"] = "target file missing"
            else:
                with open(target, encoding="utf-8") as f:
                    src = f.read()
                if old in src:
                    meta["anchor_found"] = True
                    mutated = src.replace(old, new, 1)
                    meta["bytes_changed"] = sum(1 for a, b in zip(src, mutated) if a != b) \
                        + abs(len(mutated) - len(src))
                    if meta["bytes_changed"]:
                        with open(target, "w", encoding="utf-8") as f:
                            f.write(mutated)
                        meta["mutated_sha"] = _sha(mutated.encode("utf-8"))[:16]
                        if rel.endswith(".py"):
                            try:
                                py_compile.compile(target, doraise=True)
                                meta["syntax_valid"] = True
                            except py_compile.PyCompileError:
                                meta["syntax_valid"] = False
                        if meta["syntax_valid"] is not False:
                            mod = _module_name(rel)
                            res = run_battery(dst, mod, timeout)
                            if res.get("timeout"):
                                meta["timeout"] = True
                            elif res.get("infra_error"):
                                meta["infra_error"] = res["infra_error"]
                            else:
                                text = res["out"] + res["err"]
                                rm = re.search(r"^MU_REACHED (\S+) (True|False)", res["err"], re.M)
                                meta["target_reachable"] = (rm.group(2) == "True") if rm else None
                                # an import-time crash inside the target shows up as a
                                # traceback through the mutated file itself
                                meta["import_crash"] = (meta["target_reachable"] is False
                                                        and "Traceback" in res["err"]
                                                        and os.path.join("candidate", rel) in res["err"])
                                meta["battery"] = parse_battery(text)
                                meta["battery_executed"] = meta["battery"]["ran"] > 0
    except Exception as e:  # harness itself failed
        meta["harness_error"] = "%s: %s" % (type(e).__name__, e)
        meta["verdict"], meta["reason"] = "HARNESS_ERROR", meta["harness_error"]
        meta["duration_s"] = round(time.time() - t0, 2)
        return meta
    meta["verdict"], meta["reason"] = classify(meta)
    meta["duration_s"] = round(time.time() - t0, 2)
    return meta


def tree_state(repo=REPO):
    def g(*a):
        r = subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    return {"head": g("rev-parse", "HEAD"),
            "worktree": g("status", "--porcelain"),
            "index": g("diff", "--cached", "--stat"),
            "tags": _sha((g("show-ref", "--tags") or "").encode())[:16]}


def _load_resume(path):
    done = {}
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    rec = json.loads(line)
                    done[rec["name"]] = rec
    return done


def campaign(mutants, timeout, evidence_path=None, label="MU", resume_path=None):
    before = tree_state()
    done = _load_resume(resume_path)
    results = [done[m[0]] for m in mutants if m[0] in done]
    if results:
        print("resumed %d previously recorded verdicts from %s" % (len(results), resume_path))
    for m in mutants:
        if m[0] in done:
            continue
        r = run_mutant(m, timeout=timeout)
        results.append(r)
        if resume_path:
            with open(resume_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(r, sort_keys=True) + "\n")
        print("%-17s %-52s %s" % (r["verdict"], r["name"], r["reason"]), flush=True)
    after = tree_state()
    summary = {k: sum(1 for r in results if r["verdict"] == k) for k in VERDICTS}
    restored = {"worktree_restored": before["worktree"] == after["worktree"],
                "index_restored": before["index"] == after["index"],
                "worktree_clean": after["worktree"] == "",
                "index_clean": after["index"] == "",
                "head_unchanged": before["head"] == after["head"],
                "tags_unchanged": before["tags"] == after["tags"]}
    evidence = {"label": label, "repo": REPO, "head": after["head"],
                "mutants": results, "summary": summary, "restoration": restored,
                "total": len(results), "generated_at": time.time()}
    if evidence_path:
        with open(evidence_path, "w", encoding="utf-8") as f:
            json.dump(evidence, f, indent=1, sort_keys=True)
    print("\n%s campaign: %s  restoration=%s" % (label, json.dumps(summary), json.dumps(restored)))
    return evidence


def self_test(timeout=20, evidence_path=None):
    print("HARNESS SELF-TEST — each control must produce its expected verdict")
    ok = True
    rows = []
    for expected, mutant in SELF_TEST_CONTROLS:
        r = run_mutant(mutant, timeout=timeout)
        got = r["verdict"]
        good = got == expected
        ok &= good
        rows.append({"control": mutant[0], "expected": expected, "got": got,
                     "reason": r["reason"], "pass": good})
        print("%-4s %-38s expected=%-16s got=%-16s %s" % (
            "PASS" if good else "FAIL", mutant[0], expected, got, r["reason"]))
    if evidence_path:
        with open(evidence_path, "w", encoding="utf-8") as f:
            json.dump({"self_test": rows, "pass": ok}, f, indent=1)
    print("HARNESS SELF-TEST:", "PASS" if ok else "FAIL — harness verdicts are not trustworthy")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--inherited", action="store_true", help="MU mutants + the 288 inherited")
    ap.add_argument("--inherited-only", action="store_true")
    ap.add_argument("--mu-only", action="store_true", help="(default) MU mutants only")
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--evidence", default=None)
    ap.add_argument("--resume", default=None, help="JSONL of per-mutant verdicts; skips done mutants")
    a = ap.parse_args(argv)
    if a.self_test:
        return 0 if self_test(evidence_path=a.evidence) else 3
    mutants = [] if a.inherited_only else list(MU_MUTATIONS)
    if a.inherited or a.inherited_only:
        mutants += load_inherited()
    if a.sample:
        random.seed(a.seed)
        mutants = random.sample(mutants, min(a.sample, len(mutants)))
    ev = campaign(mutants, a.timeout, a.evidence, resume_path=a.resume)
    bad = ev["summary"]["SURVIVED"] + ev["summary"]["HARNESS_ERROR"] + \
        ev["summary"]["INFRA_ERROR"] + ev["summary"]["MALFORMED_MUTANT"] + \
        ev["summary"]["TIMEOUT"] + ev["summary"]["NOT_APPLIED"]
    restored_ok = all(ev["restoration"][k] for k in ("worktree_restored", "index_restored",
                                                       "head_unchanged", "tags_unchanged"))
    if bad or not restored_ok:
        print("MUTATION CAMPAIGN: FAIL")
        return 1
    print("MUTATION CAMPAIGN: PASS (%d/%d KILLED)" % (ev["summary"]["KILLED"], ev["total"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
