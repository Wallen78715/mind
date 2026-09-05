#!/usr/bin/env python3
"""TEST THE TESTS (mutation harness).

For each deliberate sabotage of a core defense, copy the repo to a temp
dir, apply the mutation, run the full battery there, and REQUIRE the
battery to FAIL. A surviving mutant means the tests are lying.
Production code is never modified — only disposable copies.
"""
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MUTATIONS = [
    ("authority_founder_only_disabled", "captain_mind/authority.py",
     "if stype in FOUNDER_ONLY and actor is not Actor.EBRAHIM:",
     "if False:"),
    ("audit_chain_verification_disabled", "captain_mind/audit.py",
     "if _entry_hash(body) != entry.get(\"hash\"):",
     "if False:"),
    ("capability_gate_disabled", "captain_mind/capability.py",
     "if st not in EXECUTABLE_STATES:",
     "if False:"),
    ("hz_boundary_silent_pass", "captain_mind/hz_boundary.py",
     "raise HZBoundaryViolation(",
     "return None and ("),
    ("replay_check_disabled", "captain_mind/contract.py",
     "if command[\"command_id\"] in self._nonces:",
     "if False:"),
    ("identity_fingerprint_constant", "captain_mind/identity.py",
     "return hashlib.sha256(blob).hexdigest()",
     "return 'constant'"),
    ("privilege_check_disabled", "captain_mind/contract.py",
     "if actor is not Actor.EBRAHIM:",
     "if False:"),
    ("stale_check_disabled", "captain_mind/contract.py",
     "if age > MAX_COMMAND_AGE_SECONDS:",
     "if False:"),
]


def run_battery(path):
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                       cwd=path, capture_output=True, text=True, timeout=300)
    return r.returncode


def main():
    killed, survived = [], []
    for name, rel, old, new in MUTATIONS:
        with tempfile.TemporaryDirectory() as tmp:
            dst = os.path.join(tmp, "mutant")
            shutil.copytree(REPO, dst, ignore=shutil.ignore_patterns(
                ".git", "__pycache__", "var", "*.pyc"))
            target = os.path.join(dst, rel)
            src = open(target, encoding="utf-8").read()
            if old not in src:
                print(f"MUTATION ERROR: pattern not found for {name}")
                survived.append(name)
                continue
            with open(target, "w", encoding="utf-8") as f:
                f.write(src.replace(old, new, 1))
            rc = run_battery(dst)
            if rc != 0:
                print(f"KILLED   {name} (battery failed as required)")
                killed.append(name)
            else:
                print(f"SURVIVED {name} (battery stayed green — TESTS ARE WEAK)")
                survived.append(name)
    print(f"\nmutants killed: {len(killed)}/{len(MUTATIONS)}")
    if survived:
        print("SURVIVING MUTANTS:", ", ".join(survived))
        sys.exit(1)
    print("TEST-THE-TESTS: PASS")


if __name__ == "__main__":
    main()
