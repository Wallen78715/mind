# MU-MEGA-FINAL-01 — INDEPENDENT RED-TEAM HANDOFF (prepared, NOT executed by the builder)

The builder must not audit itself. This package tells an independent team where to attack.

## Candidate identity
See mega/MU-MEGA-LINEAGE.json and the candidate tag `mu-mega-final-01-builder-candidate` (created only if the
completion gate passes). Restore from the exported tarball; run `scripts/mu_completion_gate.py --runs 3`.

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
