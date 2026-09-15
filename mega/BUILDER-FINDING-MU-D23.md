# BUILDER FINDING MU-D23 — vacuous battery digest in the completion gate (assurance defect)

DISCOVERED: 2026-09-16, by the builder, while running a ten-run flake campaign on the platform rehearsal candidate.
CLASS (builder's own classification, subject to independent adjudication): CONFIRMED_ASSURANCE_DEFECT
SEVERITY (builder's estimate): MEDIUM — no product behaviour is affected; a determinism claim in frozen closure
evidence is weaker than stated.

WHAT: `scripts/mu_completion_gate.py::battery` ran the battery non-verbose, so no per-test lines existed; the
digest degenerated to sha256("OK")[:16] = 565339bc4d33d728 for ANY passing battery, regardless of which tests ran.
"byte-identical digest 565339bc4d33d728" therefore proves only that the battery passed each time, not that the same
tests ran. The same value appears in the frozen MU-MEGA closure (F1 for 981 tests) and in the earlier
completion-gate runs; it would have been identical for 900 tests or 1005.

WHAT STILL STANDS: `scripts/mu_gate.py` runs the battery verbose and hashes every result line; its digests vary
with test identity (e.g. 9faafed1256dad8e @972 tests, 23837ca884621283 @1001, 5eb… per candidate) and were
identical x3 at every checkpoint. The clean-room reproduction of the MU-MEGA candidate also reproduced the mu_gate
digest, so the determinism evidence for the frozen candidate rests on mu_gate.py, not on the completion gate's F1.

FROZEN ARTIFACTS: not modified. MU-MEGA candidate 0358d58, evidence 0a4f302 and the independent-audit package
(99992cad…) stand as delivered; this finding is an addendum for the independent auditor and the adjudicator.

FORWARD REPAIR (platform branch only): the completion gate now runs verbose, hashes every test line plus the run
count, and refuses a battery that reports no test lines; a regression test asserts two different passing test
populations produce different digests and that 565339bc4d33d728 can no longer appear. The flake campaign is
recorded with the repaired digest.

REPAIR OF FROZEN EVIDENCE: NOT PERFORMED (prohibited); adjudication required.
