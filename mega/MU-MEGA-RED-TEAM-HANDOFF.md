# MU-MEGA-FINAL-01 — INDEPENDENT RED-TEAM HANDOFF (prepared, NOT executed by the builder)

The builder must not audit itself. This package tells an independent team where to attack.

## Candidate identity (exact, immutable)
PRODUCT CANDIDATE = 0358d5896db382a5b7cd56266de3591f33f79549 (tag `mu-mega-final-01-builder-candidate`), product tree gated by scripts/mu_completion_gate.py
(nine floors PASS) and mutated: base 274/274 (4b9fe8f) + chained deltas, final delta 117/117 KILLED on 085c8db (product tree byte-identical to 0358d58; the difference is assurance scripts only).
EVIDENCE = the commit tagged `mind-universe-l1-l2-evidence` at handoff time (its SHA is recorded in
mega/MU-MEGA-FINAL-CENSUS.json → EVIDENCE_TAG_TARGET after the evidence commit; the product tree of the evidence commit is
byte-identical to the candidate's for mind_universe/, captain_mind/ and tests/).
Restore from the exported tarball into a clean environment; run `python3 scripts/mu_completion_gate.py --runs 3`
and `python3 scripts/mu_final_census.py --candidate 0358d58`.

## Attack surface, in priority order
1. **CIRCULAR_POPULATION (open class).** The epistemic auditor's Layer I population is a declared list
   (`MetaMind.DERIVED_STORE_FILES`) cross-checked at gate time against AST-discovered stores (`mu_census.py`).
   Attack: add a derived store whose filename is built at runtime (not a literal) and see whether both the list
   and the census miss it.
2. **BRITTLE_STRING_MATCH (open class).** The proof-coverage graph maps laws to tests/mutants by tokens.
   Attack: rename a test so it no longer contains the token while still testing the law (false ISLAND), or
   name a vacuous test with the token (false PROVEN).
3. **Evidence families.** A declared family such as `dir:` trusts any id continuing past the prefix. Attack:
   register a family whose prefix is a prefix of another source's id; craft ids that resolve to the wrong
   supplier; test longest-match tie-breaking with equal-length exact id and family.
4. **Hostile screenplay.** Extend tests/test_mu_hostile_screenplay.py: nested boneyard/notes, NFKC-normalised
   homoglyphs the parser does not catch (only category Cc/Cf and non-ASCII-in-caps are caught), 40-char cue
   boundary, title-page keys carrying instructions.
5. **Mutation harness meta-mutation.** Controls exist for survivor/malformed/crash/timeout/not-applied. Attack the
   baseline-green guard (a red test that only fails under the mutant's import path), the resume file (edit a
   verdict), and the reachability probe (a module reached by a subprocess, not an import — the CLI is exercised
   in-process for this reason).
6. **Concurrency.** Canon lock and root writer lock are proven; draft registration, evidence registration and
   decision update are NOT locked. Race them.
7. **Temporal.** Story time is numeric only; no timezone/calendar semantics exist. Attack ordering at equal
   timestamps and float precision.
8. **Captain write firewall.** Fingerprint proofs cover GovernedStore; attack any path that opens files under
   `captain/` directly (grep for open( in mind_universe).
9. **Layer III.** Two engines exist behind the firewall; 13 slots are named; the programme's 28-slot list is not
   defined in this repository. Attack the activation ladder with a forged founder statement id.

## What the builder claims (see mega/MU-MEGA-CLAIM-CENSUS.json) and what it does NOT claim
Not claimed: independent audit, release/production readiness, HZ integration, real screenplay ingestion, AGI.

## Additional recommended targets (§038)
evidence registry completeness · auditor population completeness · CIRCULAR_POPULATION · BRITTLE_STRING_MATCH ·
character knowledge leakage · counterfactual canon contamination · experimental-to-canon promotion · Founder-authority
spoofing · content/control separation · evidence invalidation propagation · cross-draft contamination · clean-room
reproducibility · Layer III population completeness (13 named of 40 constitution sections; see
mega/MU-MEGA-LAYER-III-RECONCILIATION.md).
