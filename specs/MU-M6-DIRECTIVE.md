# MU-M6 — CONTINUITY / FRICTION / IMPOSSIBLE MOVIE / CONSTRAINTS / BLAST RADIUS / DECISIONS

Programme: FORGE-MU · Depends on: U1-U3, M1-M5 · Authoring: CLAUDE-AUTHORED under
FOUNDER_DELEGATED_DIRECTIVE_COMPLETION from constitution §4.28-§4.33. Not founder-transmitted text.

## `mind_universe/production_mind.py` (DERIVED, MIND/<uid>/)
- Continuity Detective (§4.28): tracked attributes (COSTUME · HAIR · PROP · WEATHER · TIME_OF_DAY · INJURY ·
  LOCATION) per subject per scene; changes between consecutive story-time scenes are
  ATTRIBUTE_CHANGE_EXPLAINED (an event with the subject lies between) or _UNEXPLAINED. The report folds in
  U3 world contradictions (WORLD_*), M3 screen geography, and M2 says-vs-knows over lines with claims
  (DIALOGUE_*). Every finding carries evidence and `repaired: False`; the Universe fingerprint is unchanged.
- Creative Friction (§4.29): PHYSICAL · RIGHTS · ASSETS · SCHEDULE · COST · CAPABILITY collisions with
  evidence; CAPABILITY frictions must cite a capability read from the registry through the read-only
  adapter (unknown capability refused) — capability truth is never asserted by the Mind.
- Constraint/Theorem Layer (§4.31) and Impossible Movie (§4.30): hard requirements only in formal domains
  (TIME · LOCATION · AVAILABILITY · POSSESSION · RIGHTS · DEPENDENCY · CAPABILITY · RESOURCE · RULE);
  taste-worded requirements refused (TASTE_AS_CONSTRAINT_REFUSED). `impossible()` returns minimal
  contradiction sets: requirement vs requirement on the same (subject, predicate), and requirement vs
  current FACT/CANON world value (OBSERVATION does not count). Nothing is resolved.
- Blast Radius (§4.32): a change to a graph node propagates along evidence-backed dependencies and is
  bucketed into scenes / character states / shots / assets / sound / music / world facts / story events /
  creative decisions / audience knowledge, plus rights requirements and review decisions. Nothing changes.
- Decision Intelligence (§4.33): decisions with dependencies (graph nodes or other decisions), deadline,
  reversibility, option value, regret exposure, consequences; BLOCKED while dependencies are undecided;
  `decide` requires a verified EBRAHIM statement; overdue computed against a supplied `now`.

## Defect found by the M6 battery
MU-D10 — U3 stored derived contradiction findings and counterfactual registers in the UNIVERSE (canon)
namespace. The continuity report's canon-fingerprint assertion caught it. Fixed: WorldCausality routes
`findings`/`counterfactuals` to a MIND-namespace store; links and rules (world knowledge) stay in
UNIVERSE; a U3 test now asserts the split and a mutant guards it.

## Mutation families (M6_MUTATIONS, 15)
SILENT_REPAIR · MISSED_FINDING · CAPABILITY_FABRICATED · TASTE_PROVEN · OBSERVATION_AS_FACT ·
CANON_WRITE_BY_MIND · DEPENDENCY_IGNORED · AUTHORITY_ESCALATION · DERIVED_IN_CANON.
