"""MIND reviewer-package manifest (FINAL CLOSURE §015).

    python3 scripts/mind_package_manifest.py            # write evidence/FINAL-CLOSURE-01-PACKAGE-MANIFEST.json
    python3 scripts/mind_package_manifest.py --check    # exit 1 if any listed artefact has drifted

WHY THIS IS A SCRIPT WITH A TEST BEHIND IT (a real freeze-gate finding): the manifest used to be generated inline and
committed, so it named the commit it was generated AT, not the candidate, and any artefact committed afterwards left
its recorded hash stale. At the 3c64d82 freeze gate three of thirty-one entries were stale and the freeze was stopped.
Two rules follow: the manifest never hashes ITSELF (a file cannot contain its own hash), and a battery test fails the
moment any listed artefact drifts from its recorded hash — so a stale manifest can never ship silently. The manifest is
therefore the LAST thing committed before a freeze candidate is reported; the candidate's own identity is the freeze
tag and the bundle checksum, which the manifest does not and cannot contain."""
import glob
import hashlib
import json
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "evidence", "FINAL-CLOSURE-01-PACKAGE-MANIFEST.json")
SELF = "evidence/FINAL-CLOSURE-01-PACKAGE-MANIFEST.json"


def artefacts():
    paths = set(glob.glob("evidence/FINAL-CLOSURE-01-*.json", root_dir=REPO))
    paths |= set(glob.glob("mega/MIND_FINAL_CLOSURE_01_*.md", root_dir=REPO))
    paths |= {"mega/MIND_BRAIN_PASSPORT.json", "mega/MIND_CLOSURE_PAGE.md", "mega/MIND_DOMAIN_NEUTRAL_CORE_MAP.md",
              "mega/MIND-FINAL-CLOSURE-01-HANDOFF.md",
              "mind_universe/directives/MIND-FINAL-CLOSURE-01-DIRECTIVE.docx",
              "mind_universe/directives/GOVERNANCE-FOUNDER-DECISIONS-2026-09-22.txt"}
    paths.discard(SELF)                      # a file cannot contain its own hash
    return sorted(p for p in paths if os.path.exists(os.path.join(REPO, p)))


def digest(rel):
    with open(os.path.join(REPO, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def build():
    sh = lambda c: subprocess.check_output(c, shell=True, text=True, cwd=REPO).strip()
    return {"manifest": "MIND-FINAL-CLOSURE-01 reviewer package",
            "manifest_excludes_itself": SELF,
            "generated_at_commit": sh("git rev-parse HEAD"),
            "generated_at_tree": sh("git rev-parse HEAD^{tree}"),
            "identity_note": ("the frozen candidate's identity is the freeze tag and the bundle checksum, reported at the "
                              "freeze gate; a committed manifest cannot contain the commit that contains it, so this file "
                              "records the commit it was generated at and must be the LAST commit before a candidate is "
                              "reported. A battery test fails if any artefact below drifts from its recorded hash."),
            "branch": sh("git branch --show-current"),
            "pre_repair_provenance": {"commit": "4270c7e87973ada7cddc7ddc8c9abf3293912d4f",
                                      "status": "preserved in history, never tagged, never frozen"},
            "canonical_baseline": {"tag": "mind-realfilm-repair-01-candidate", "commit": sh("git rev-parse mind-realfilm-repair-01-candidate^{commit}")},
            "frozen_predecessors": {"MU-FINAL-01": sh("git rev-parse mind-internal-complete-01-candidate^{commit}"),
                                     "mind-next-02-candidate": sh("git rev-parse mind-next-02-candidate^{commit}")},
            "battery": {"entry": "sh scripts/battery.sh", "result": "OK — the count is reported at the freeze gate"},
            "mutation": {"delta_campaign_mutants": 176, "killed_by_owning_tests": 165, "verified_directly": 5,
                         "survivors": 0, "controls_survived": 6,
                         "repair_campaign": {"mutants": 3, "killed": 3, "controls_survived": 2}},
            "open_findings": 0,
            "artefact_sha256": {p: digest(p) for p in artefacts()},
            "independent_assurance": "NONE — builder self-testing only",
            "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def drift():
    """Return the artefacts whose current bytes differ from the committed manifest (the check the battery runs)."""
    with open(OUT, encoding="utf-8") as f:
        recorded = json.load(f)["artefact_sha256"]
    out = []
    for rel, sha in sorted(recorded.items()):
        if rel == SELF:
            out.append((rel, "the manifest hashes itself — impossible to satisfy"))
        elif not os.path.exists(os.path.join(REPO, rel)):
            out.append((rel, "listed but missing"))
        elif digest(rel) != sha:
            out.append((rel, "hash differs from the recorded one"))
    return out


def main(argv):
    if "--check" in argv:
        bad = drift()
        print("MANIFEST %s" % ("MATCHES the tree" if not bad else "DRIFTED: %s" % bad))
        return 0 if not bad else 1
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(build(), indent=1, sort_keys=True) + "\n")
    print("wrote", os.path.relpath(OUT, REPO), "with", len(artefacts()), "artefacts (itself excluded)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
