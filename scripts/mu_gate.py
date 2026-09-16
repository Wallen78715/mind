#!/usr/bin/env python3
"""MU-M0 gate — the serious battery for the forge.

Produces machine-readable evidence (Founder M0 outcomes 1-3, 9, 17-20):

  identity         exact repo root / branch / HEAD / tree / expected candidate
  wrong_tree       negative controls: a battery pointed at the wrong HEAD,
                   the wrong root, a claim without git, or a tree missing its
                   target marker is REFUSED; the correct candidate is ACCEPTED
  battery          N runs, every run OK, byte-identical candidate digest
  refs             protected tags unchanged across the gate
  source           master worktree HEAD/status unchanged across the gate
  forge            worktree + index clean after the gate
  writers          self-match-safe process forensics: no other holder

Nothing here modifies the repository. Copies live in temp roots.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from mind_universe import target_identity as ti  # noqa: E402
from mind_universe import process_forensics as pf  # noqa: E402

FAKE_SHA = "0" * 40
# MU-D25: accept both the name-form and the docstring-form verbose result line; the earlier pattern silently
# dropped every test that has a docstring (31 of 1006), leaving those identities out of the digest
_RESULT_RE = re.compile(r"^.+ \.\.\. (ok|FAIL|ERROR|skipped.*)$", re.M)


def git(path, *args):
    r = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def scrubbed(extra=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("MU_EXPECTED_")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.update(extra or {})
    return env


def identity_probe(path, extra_env):
    r = subprocess.run([sys.executable, "-m", "mind_universe.target_identity"],
                       cwd=path, capture_output=True, text=True, env=scrubbed(extra_env))
    return {"rc": r.returncode, "refused": "TARGET_IDENTITY_REFUSED" in r.stderr,
            "stderr_tail": r.stderr.strip().splitlines()[-1:] }


def wrong_tree_controls(repo):
    """Every negative control must be REFUSED; the positive control must pass."""
    out = {}
    with tempfile.TemporaryDirectory(prefix="mu-wrongtree-") as tmp:
        copy_git = os.path.join(tmp, "copy_with_git")
        shutil.copytree(repo, copy_git, ignore=shutil.ignore_patterns("__pycache__", "var"))
        copy_head = git(copy_git, "rev-parse", "HEAD")
        # 1 wrong HEAD claimed
        out["wrong_head"] = identity_probe(copy_git, {ti.ENV_EXPECTED_HEAD: FAKE_SHA})
        # 2 wrong repository claimed (source root while running in the copy)
        out["wrong_root"] = identity_probe(copy_git, {ti.ENV_EXPECTED_ROOT: repo})
        # 3 claim without git (copy without .git, expected head supplied)
        copy_nogit = os.path.join(tmp, "copy_no_git")
        shutil.copytree(repo, copy_nogit, ignore=shutil.ignore_patterns(".git", "__pycache__", "var"))
        out["claim_without_git"] = identity_probe(copy_nogit, {ti.ENV_EXPECTED_HEAD: copy_head})
        # 4 missing target marker (tests/ removed)
        copy_nomarker = os.path.join(tmp, "copy_no_marker")
        shutil.copytree(repo, copy_nomarker, ignore=shutil.ignore_patterns(".git", "__pycache__", "var", "tests"))
        out["missing_marker"] = identity_probe(copy_nomarker, {})
        # 5 positive control: correct candidate in the copy is ACCEPTED
        out["correct_candidate"] = identity_probe(copy_git, {ti.ENV_EXPECTED_HEAD: copy_head,
                                                             ti.ENV_EXPECTED_ROOT: copy_git})
        # 6 mismatch also refused when BOTH are supplied and one is wrong
        out["correct_root_wrong_head"] = identity_probe(copy_git, {ti.ENV_EXPECTED_HEAD: FAKE_SHA,
                                                                    ti.ENV_EXPECTED_ROOT: copy_git})
    negatives = ["wrong_head", "wrong_root", "claim_without_git", "missing_marker",
                 "correct_root_wrong_head"]
    out["pass"] = all(out[k]["refused"] and out[k]["rc"] != 0 for k in negatives) \
        and out["correct_candidate"]["rc"] == 0 and not out["correct_candidate"]["refused"]
    return out


def digest_from_stderr(stderr):
    """Pure digest of a verbose unittest run: every result line (name-form or docstring-form) plus RAN/MATCHED.
    ok is False unless the run reported OK and every executed test has an intact result line."""
    lines = sorted(m.group(0) for m in _RESULT_RE.finditer(stderr))
    ran = re.search(r"^Ran (\d+) tests?", stderr, re.M)
    n = int(ran.group(1)) if ran else None
    ok = bool(re.search(r"^OK\s*", stderr, re.M)) and n is not None and len(lines) == n and n > 0
    digest = hashlib.sha256(("\n".join(lines) + "\nRAN=%s MATCHED=%d" % (n if n is not None else "?", len(lines))).encode("utf-8")).hexdigest()
    return {"lines": lines, "ran": n or 0, "matched": len(lines), "ok": ok, "digest": digest}


def battery_run(repo, expected_head):
    env = scrubbed({ti.ENV_EXPECTED_HEAD: expected_head, ti.ENV_EXPECTED_ROOT: repo})
    pre = subprocess.run([sys.executable, "-m", "mind_universe.target_identity"], cwd=repo,
                         capture_output=True, text=True, env=env)
    if pre.returncode != 0:
        return {"ok": False, "reason": "identity refused", "stderr": pre.stderr[-400:]}
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                       cwd=repo, capture_output=True, text=True, env=env)
    d = digest_from_stderr(r.stderr)
    return {"ok": d["ok"] and r.returncode == 0, "ran": d["ran"], "digest": d["digest"],
            "result_lines": d["matched"], "identity": pre.stdout.strip()[:2000]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--evidence", default=None)
    ap.add_argument("--source-root", default=None, help="master worktree to monitor")
    a = ap.parse_args(argv)
    t0 = time.time()
    ev = {"gate": "MU-M0", "repo": REPO, "started_at": t0}

    rec = ti.resolve()
    ev["identity"] = rec
    try:
        ti.assert_target(rec)
        ev["identity_ok"] = True
    except ti.TargetIdentityError as e:
        ev["identity_ok"] = False
        ev["identity_error"] = str(e)
        print("GATE: identity REFUSED:", e)
        return _finish(ev, a, False)
    head = rec["head"]
    refs_before = git(REPO, "show-ref", "--tags")
    src = a.source_root
    src_before = {"head": git(src, "rev-parse", "HEAD"), "status": git(src, "status", "--porcelain")} if src else None

    print("GATE: wrong-tree negative controls")
    ev["wrong_tree"] = wrong_tree_controls(REPO)
    print("      ", "PASS" if ev["wrong_tree"]["pass"] else "FAIL",
          {k: ("REFUSED" if v["refused"] else "accepted") for k, v in ev["wrong_tree"].items() if k != "pass"})

    print("GATE: battery x%d with candidate digest" % a.runs)
    runs = [battery_run(REPO, head) for _ in range(a.runs)]
    ev["battery"] = {"runs": [{k: v for k, v in r.items() if k != "identity"} for r in runs],
                     "all_ok": all(r["ok"] for r in runs),
                     "digests_identical": len({r.get("digest") for r in runs}) == 1,
                     "tests": runs[0].get("ran") if runs else 0}
    for i, r in enumerate(runs, 1):
        print("       run %d: %s %s tests digest %s" % (i, "OK" if r["ok"] else "FAIL", r.get("ran"), (r.get("digest") or "")[:16]))

    ev["refs"] = {"before": hashlib.sha256((refs_before or "").encode()).hexdigest()[:16],
                  "after": hashlib.sha256((git(REPO, "show-ref", "--tags") or "").encode()).hexdigest()[:16],
                  "count": len((refs_before or "").splitlines())}
    ev["refs"]["unchanged"] = ev["refs"]["before"] == ev["refs"]["after"]
    if src:
        src_after = {"head": git(src, "rev-parse", "HEAD"), "status": git(src, "status", "--porcelain")}
        ev["source"] = {"root": src, "before": src_before, "after": src_after,
                        "unchanged": src_before == src_after, "clean": src_after["status"] == ""}
    ev["forge"] = {"worktree_clean": git(REPO, "status", "--porcelain") == "",
                   "index_clean": git(REPO, "diff", "--cached", "--stat") == "",
                   "head": git(REPO, "rev-parse", "HEAD")}
    ev["writers"] = pf.writers_on(REPO)
    ev["writers"]["no_other_writer"] = not ev["writers"]["holders"]

    ok = (ev["identity_ok"] and ev["wrong_tree"]["pass"] and ev["battery"]["all_ok"]
          and ev["battery"]["digests_identical"] and ev["refs"]["unchanged"]
          and ev["forge"]["worktree_clean"] and ev["forge"]["index_clean"]
          and ev["writers"]["no_other_writer"] and (not src or ev["source"]["unchanged"]))
    return _finish(ev, a, ok)


def _finish(ev, a, ok):
    ev["pass"] = ok
    ev["duration_s"] = round(time.time() - ev["started_at"], 1)
    if a.evidence:
        with open(a.evidence, "w", encoding="utf-8") as f:
            json.dump(ev, f, indent=1, sort_keys=True)
    print("GATE MU-M0:", "PASS" if ok else "FAIL",
          "| identity=%s wrong_tree=%s battery=%s/%s refs=%s forge_clean=%s writers=%s" % (
              ev.get("identity_ok"), ev.get("wrong_tree", {}).get("pass"),
              ev.get("battery", {}).get("all_ok"), ev.get("battery", {}).get("tests"),
              ev.get("refs", {}).get("unchanged"),
              ev.get("forge", {}).get("worktree_clean") and ev.get("forge", {}).get("index_clean"),
              ev.get("writers", {}).get("no_other_writer")))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
