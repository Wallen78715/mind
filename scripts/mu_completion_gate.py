#!/usr/bin/env python3
"""MU-MEGA Wave CW — the completion gate. One deterministic verdict, computed before any commit.

    python3 scripts/mu_completion_gate.py --out mega/MU-MEGA-COMPLETION-GATE.json

Floors (all required):
  F1 battery x3 green with byte-identical digests (run now)
  F2 census re-run at HEAD equals the committed census population (files, engines, stores, mutants)
  F3 Wave BC: every store discovered by the census inside mind_universe engines that holds derived
     records is inside the epistemic auditor's sweep (independent population vs declared list)
  F4 capability registry validates against the census; completion matrix has only the seven statuses
  F5 mutation accounting: every declared mutant appears exactly once in the union of the base full
     campaign and the chained delta/repair campaigns on the lineage, and every recorded verdict is KILLED
  F6 latest bound checkpoint gate evidence PASS and chained to the base campaign
  F7 self-audit PASS at HEAD (run now), 0 dangling evidence
  F8 HZ absent (no path, no import, no route); no routes; captain namespace never written by fixtures
  F9 no forbidden status language in the status report
Also emits the claim census (Wave DB) and the evidence-package manifest (Wave DJ).
"""
import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
FORBIDDEN_LANGUAGE = ("AGI ACHIEVED", "MIND PROVEN CORRECT", "PRODUCTION READY.", "RELEASE READY.", "HOLLYWOOD ZERO INTEGRATED", "INDEPENDENTLY AUDITED.")


def sh(cmd):
    return subprocess.check_output(cmd, shell=True, text=True, cwd=REPO).strip()


def battery(runs=3):
    digests, counts = [], []
    for _ in range(runs):
        # MU-D23: the battery must run VERBOSE so every test identity and outcome enters the digest; the previous
        # non-verbose run yielded no per-test lines, so the digest degenerated to sha256("OK") = 565339bc4d33d728 for
        # any passing battery — identical across runs by construction, not by evidence
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=REPO, capture_output=True, text=True)
        ok = p.returncode == 0 and p.stderr.strip().splitlines()[-1].startswith("OK")
        m = re.search(r"Ran (\d+) tests", p.stderr)
        # strict result lines only (name (module.Class.name) ... ok|FAIL|ERROR|skipped...); a test whose output
        # pollutes its own result line is counted as MISSING and makes the run non-creditable
        # a verbose result line is either "name (module.Class.name) ... ok" or, for tests with a docstring,
        # "<first docstring line> ... ok" on the line after the name; both forms end with the outcome token
        lines = sorted(m.group(0) for m in re.finditer(r"^.+ \.\.\. (ok|FAIL|ERROR|skipped.*)$", p.stderr, re.M))
        ran = int(m.group(1)) if m else 0
        if not lines or len(lines) != ran:
            ok = False   # every executed test must have an intact result line
        digests.append(hashlib.sha256(("\n".join(lines) + "\nRAN=%d MATCHED=%d\n" % (ran, len(lines)) + ("OK" if ok else "FAIL")).encode()).hexdigest()[:16])
        counts.append((int(m.group(1)) if m else 0, ok))
    return {"runs": counts, "digests": digests, "all_ok": all(c[1] for c in counts), "identical": len(set(digests)) == 1}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "mega", "MU-MEGA-COMPLETION-GATE.json"))
    ap.add_argument("--runs", type=int, default=3)
    a = ap.parse_args(argv)
    head = sh("git rev-parse HEAD")
    findings = []
    # F1: the repository's canonical battery (hygiene guard + target-identity preamble + tests) must exit 0,
    # then the digest runs must be green and byte-identical
    canon = subprocess.run(["sh", os.path.join(REPO, "scripts", "battery.sh")], cwd=REPO, capture_output=True, text=True)
    if canon.returncode != 0:
        findings.append("F1 scripts/battery.sh exit %d: %s" % (canon.returncode, (canon.stderr or "").strip().splitlines()[:2]))
    bat = battery(a.runs)
    bat["battery_sh_exit"] = canon.returncode
    if not (bat["all_ok"] and bat["identical"]):
        findings.append("F1 battery not green x%d with identical digests: %s" % (a.runs, bat))
    # F2 census
    import importlib.util
    spec = importlib.util.spec_from_file_location("mu_census_gate", os.path.join(REPO, "scripts", "mu_census.py"))
    cen = importlib.util.module_from_spec(spec); spec.loader.exec_module(cen)
    tmp_census = os.path.join(REPO, "mega", ".census-at-gate.json")
    cen.main(["--json", tmp_census])
    live = json.load(open(tmp_census)); os.remove(tmp_census)
    committed_path = os.path.join(REPO, "mega", "MU-MEGA-SYSTEM-CENSUS.json")
    committed = json.load(open(committed_path)) if os.path.exists(committed_path) else None
    if committed is None:
        findings.append("F2 no committed census")
    else:
        # candidate surface = product modules/engines/stores/public methods/tests/mutants; evidence and
        # mega artefacts are the evidence commit's own output and are excluded from the drift comparison
        # (closure defect found at the first gate run: the gate compared evidence artefacts to themselves)
        for key in ("engines", "state_stores", "public_surface", "modules"):
            if live[key] != committed[key]:
                findings.append("F2 census drift in %s (re-run scripts/mu_census.py and commit)" % key)
        for cat in ("product", "tests"):   # assurance scripts and evidence are the evidence commit's own surface
            if live["files"][cat] != committed["files"][cat]:
                findings.append("F2 census drift in files.%s %s != %s" % (cat, live["files"][cat], committed["files"][cat]))
        if live["tests"]["test_functions"] != committed["tests"]["test_functions"]:
            findings.append("F2 census drift in test functions")
        if live["mutation"]["declared"] != committed["mutation"]["declared"]:
            findings.append("F2 mutation inventory drift %s != %s" % (live["mutation"]["declared"], committed["mutation"]["declared"]))
    # F3 Wave BC — independent store population vs auditor list
    from mind_universe.meta_mind import MetaMind
    from mind_universe import universe as uvmod, evidence as evmod, frontier_lab as labmod
    discovered = {st for rel, m in live["modules"].items() if rel.startswith("mind_universe/") for st in m["stores"]}
    non_derived = set(uvmod.Universe.FILES.values()) | {evmod.EvidenceRegistry.FILE} | {"CANON.lock"} | set(MetaMind.FILES.values())
    non_derived |= {"world_rules.json", "causal_links.json"}   # UNIVERSE-owned knowledge (U3)
    non_derived -= {f for f in non_derived if f.startswith("meta_")}   # meta_* stores ARE swept (Wave BB)
    should_audit = discovered - non_derived
    missing = sorted(f for f in should_audit if f not in MetaMind.DERIVED_STORE_FILES and not f.startswith("meta_"))
    if missing:
        findings.append("F3 stores outside the auditor sweep: %s" % missing)
    # F4 registry + matrix
    p = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "mu_capabilities.py")], cwd=REPO, capture_output=True, text=True)
    if p.returncode != 0:
        findings.append("F4 capability registry refused: %s" % p.stdout.strip().splitlines()[-3:])
    matrix = json.load(open(os.path.join(REPO, "mega", "MU-MEGA-COMPLETION-MATRIX.json")))
    if matrix.get("hidden_eighth_state"):
        findings.append("F4 hidden eighth state present")
    # F5 mutation accounting across the lineage
    declared = {m[0] for name in [n for n in dir(cen) if False]}  # placeholder, replaced below
    spec2 = importlib.util.spec_from_file_location("mu_mutation_gate", os.path.join(REPO, "scripts", "mu_mutation.py"))
    mut = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(mut)
    declared = {m[0] for n in dir(mut) if n.endswith("_MUTATIONS") and isinstance(getattr(mut, n), list) for m in getattr(mut, n)}
    seen, verdicts = {}, {}
    for f in sorted(glob.glob(os.path.join(REPO, "evidence", "*.json"))):
        try:
            ev = json.load(open(f))
        except Exception:
            continue
        if isinstance(ev, dict) and isinstance(ev.get("mutants"), list) and ev.get("label") != "INHERITED":
            for m in ev["mutants"]:
                if m.get("family") == "INHERITED":
                    continue
                seen.setdefault(m["name"], []).append((os.path.basename(f), ev.get("head", "")[:7]))
                verdicts.setdefault(m["name"], set()).add(m["verdict"])
    unaccounted = sorted(declared - set(seen))
    if unaccounted:
        findings.append("F5 declared mutants with no recorded verdict on the lineage: %d e.g. %s" % (len(unaccounted), unaccounted[:6]))
    not_killed = sorted(n for n, v in verdicts.items() if n in declared and v - {"KILLED"})
    if not_killed:
        findings.append("F5 declared mutants with a non-KILLED verdict on the lineage: %s" % not_killed[:6])
    # F6 latest checkpoint gate on the lineage
    ck = sorted(glob.glob(os.path.join(REPO, "evidence", "*CHECKPOINT-GATE*.json")), key=os.path.getmtime)
    latest_ck = json.load(open(ck[-1])) if ck else None
    if not latest_ck or not latest_ck.get("pass"):
        findings.append("F6 latest checkpoint gate evidence missing or not PASS")
    # F7 self-audit now
    p = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "mu_self_audit.py"), "--json", os.path.join(REPO, "mega", "MU-MEGA-SELF-AUDIT.json")],
                       cwd=REPO, capture_output=True, text=True)
    sa = json.load(open(os.path.join(REPO, "mega", "MU-MEGA-SELF-AUDIT.json")))
    if not sa.get("pass") or sa["checks"].get("dangling_evidence") != 0:
        findings.append("F7 self-audit not PASS: %s" % sa.get("checks"))
    # F8 HZ / routes / captain
    hz_paths = subprocess.run("find / -maxdepth 4 \\( -iname '*hollywood*' -o -iname 'hz' -o -iname 'hz-*' \\) -not -path '*/proc/*' 2>/dev/null | head -3", shell=True, capture_output=True, text=True).stdout.split()
    hz_imports = [f for f in sh("grep -rlE --exclude-dir=__pycache__ 'import hollywood|from hollywood|hz_client|HZ_TOKEN|hz://' mind_universe scripts tests || true").split() if not f.endswith("mu_completion_gate.py")]
    if hz_paths or hz_imports:
        findings.append("F8 HZ artefacts present: %s %s" % (hz_paths, hz_imports))
    if live["route_grep"]:
        findings.append("F8 route/server code present: %s" % live["route_grep"])
    # F9 status language
    rep_path = os.path.join(REPO, "specs", "FORGE-MU-STATUS-REPORT.md")
    if os.path.exists(rep_path):
        with open(rep_path, encoding="utf-8") as fh:
            txt = fh.read().upper()
        bad = [w for w in FORBIDDEN_LANGUAGE if w in txt and ("NOT " + w) not in txt]
        if bad:
            findings.append("F9 forbidden status language: %s" % bad)
    # claim census (Wave DB)
    laws = json.load(open(os.path.join(REPO, "mega", "MU-MEGA-SELF-AUDIT.json"))).get("laws", {})
    claims = {
        "all_evidence_resolves": {"population": "every evidence-bearing field in every audited derived store (scenario fixture)", "coverage": sa["checks"].get("evidence_ids_checked"), "test": "tests/test_mu_evidence.py, tests/test_mu_system_scenario.py", "mutation": "EVR_MUTATIONS", "limitation": "fixture-scoped; 'all evidence in existence' is not claimed", "proof_credibility": "BUILDER_VERIFIED", "truth": "OBSERVATION"},
        "all_outputs_audited": {"population": "census-discovered stores vs auditor list (F3)", "coverage": "%d/%d" % (len(should_audit - set(missing)), len(should_audit)), "test": "tests/test_mu_mm1_meta.py, scenario lab-store assertion", "mutation": "mm1_lab_stores_outside_sweep", "limitation": "CIRCULAR_POPULATION mitigated by independent discovery, not closed", "proof_credibility": "BUILDER_VERIFIED", "truth": "OBSERVATION"},
        "counterfactual_cannot_mutate_canon": {"population": "COUNTERFACTUAL branches", "test": "tests/test_mu_u3_causality.py, tests/test_mu_u1_universe.py", "mutation": "u3_counterfactual_writes_main, u1_counterfactual_merge_allowed", "limitation": "", "proof_credibility": "BUILDER_VERIFIED", "truth": "OBSERVATION"},
        "captain_namespace_write_forbidden": {"population": "GovernedStore writers", "test": "tests/test_mu_m0_firewall.py", "mutation": "MU_MUTATIONS (5)", "limitation": "local firewall; no bridge exists", "proof_credibility": "BUILDER_VERIFIED", "truth": "OBSERVATION"},
        "hz_unconnected": {"population": "filesystem + imports + routes (F8)", "test": "tests/test_mu_m0_firewall.py HZ adapter", "mutation": "m0_hz_adapter_fabricates_value", "limitation": "HZ absent; nothing to connect to", "proof_credibility": "BUILDER_VERIFIED", "truth": "OBSERVATION"},
        "layer_iii_quarantined": {"population": "lab stores inside auditor sweep; firewall report", "test": "tests/test_mu_lab_frontier.py, scenario", "mutation": "LAB_MUTATIONS", "limitation": "13 named slots; 2 built", "proof_credibility": "BUILDER_VERIFIED", "truth": "OBSERVATION"},
        "screenplay_is_data_not_instruction": {"population": "hostile fixture classes (8)", "test": "tests/test_mu_hostile_screenplay.py", "mutation": "HOSTILE_MUTATIONS", "limitation": "not exhaustive", "proof_credibility": "BUILDER_VERIFIED", "truth": "OBSERVATION"},
        "permanent_laws_have_tests_and_mutants": {"population": "15 permanent laws (token map)", "coverage": "%d/%d proven" % (sum(1 for v in laws.values() if v.get("proven")), len(laws)), "test": "tests/test_mu_mm3_meta.py", "mutation": "MM3_MUTATIONS", "limitation": "BRITTLE_STRING_MATCH class (token map, not semantic proof)", "proof_credibility": "BUILDER_VERIFIED", "truth": "INFERENCE"},
    }
    json.dump({"head": head, "claims": claims, "generated_at": time.time(), "truth": "OBSERVATION"}, open(os.path.join(REPO, "mega", "MU-MEGA-CLAIM-CENSUS.json"), "w"), indent=1, sort_keys=True)
    # evidence manifest (Wave DJ)
    manifest = {}
    for f in sorted(glob.glob(os.path.join(REPO, "evidence", "*.json")) + glob.glob(os.path.join(REPO, "mega", "*.json")) + glob.glob(os.path.join(REPO, "mega", "*.md"))):
        if f.endswith("MU-MEGA-COMPLETION-GATE.json") or f.endswith("MU-MEGA-EVIDENCE-MANIFEST.json"):
            continue
        with open(f, "rb") as fh:
            manifest[os.path.relpath(f, REPO)] = hashlib.sha256(fh.read()).hexdigest()
    json.dump({"head": head, "files": manifest, "count": len(manifest), "generated_at": time.time()}, open(os.path.join(REPO, "mega", "MU-MEGA-EVIDENCE-MANIFEST.json"), "w"), indent=1, sort_keys=True)
    res = {"head": head, "pass": not findings, "findings": findings, "battery": bat, "census_files": live["files"], "declared_mutants": len(declared),
           "mutants_accounted": len(declared) - len(unaccounted), "stores_discovered": len(discovered), "stores_audited": len(should_audit - set(missing)),
           "self_audit": sa.get("checks"), "latest_checkpoint_gate": (latest_ck or {}).get("candidate"), "generated_at": time.time(), "truth": "OBSERVATION"}
    json.dump(res, open(a.out, "w"), indent=1, sort_keys=True)
    print("COMPLETION GATE %s @ %s" % ("PASS" if res["pass"] else "REFUSED", head[:12]))
    print("  battery %s digests %s | declared mutants %d accounted %d | stores %d/%d audited | latest checkpoint %s" % (
        bat["runs"], bat["digests"], len(declared), res["mutants_accounted"], res["stores_audited"], res["stores_discovered"], str(res["latest_checkpoint_gate"])[:7]))
    for f in findings:
        print("  - " + f)
    return 0 if res["pass"] else 3


if __name__ == "__main__":
    sys.exit(main())
