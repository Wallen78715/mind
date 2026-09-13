# MU-MM1 — META-MIND, PACKAGE 1 (§5.1-§5.10)

Programme: FORGE-MU · Depends on: Layer I (U1-U3, M1-M7, X1) · Authoring: CLAUDE-AUTHORED under
FOUNDER_DELEGATED_DIRECTIVE_COMPLETION from constitution §5 intro and §5.1-§5.10. Not founder-transmitted.
Layer II reasons about Layer I's records, not about the movie.

## `mind_universe/meta_mind.py` (DERIVED, MIND/<uid>/meta_*.json)
- 5.1 Epistemic Auditor: sweeps the 50 Layer I derived store files; findings DERIVED_RECORD_CLAIMS_FACT/
  CANON, UNKNOWN_TRUTH_LABEL, MISSING_PROVENANCE, UNSUPPORTED_CONFIDENCE (ESTIMATED without evidence),
  OUTLIVED_SOURCE (provenance version ≠ current source version). Records are never modified (fingerprint-proven).
- 5.2 Reasoning Lineage: INPUT · RULE · TOOL · MODEL · CONCLUSION · CONFLICT · RESULT steps with support
  edges to earlier steps only; a step can never conclude FACT/CANON; no hidden chain-of-thought is relied on.
- 5.3 Circular Reasoning: cycles over support edges (lineage or supplied claim edges); cycles with no
  independent evidence are MUTUAL_SUPPORT_WITHOUT_INDEPENDENT_EVIDENCE.
- 5.4 Evidence Diversity: records grouped by provenance source family; `single_source_corroboration`
  when one family carries every record.
- 5.5 Contradiction Core: same (subject, predicate), different values → TRUE_CONTRADICTION vs
  VERSION_DIFFERENCE / TIME_DIFFERENCE / SCOPE_DIFFERENCE; nothing resolved.
- 5.6 Minority Report: synthesis keeps the majority as PROPOSAL and preserves all dissent plus the
  strongest dissent (most evidence); `promote_by_majority` always refuses.
- 5.7 Critic Council: eleven fixed-remit critics (CONTINUITY … EPISTEMIC_INTEGRITY); findings need
  evidence, carry severity NOTE/CONCERN/BLOCKER, never repair; rotation order from a seed.
- 5.8 Self-Calibration: predictions in LOW/MEDIUM/HIGH bands (no fake precision); outcomes need evidence;
  hit rates per domain and band; OVERCONFIDENT_HIGH_BAND / UNDERCONFIDENT_LOW_BAND flags.
- 5.9 Error Memory: REASONING_FAILURE · MISSED_CONTRADICTION · FALSE_POSITIVE · UNSUPPORTED_CERTAINTY ·
  KNOWLEDGE_LEAKAGE with adjudicator, evidence and a recurrence probe; recurrences tracked.
- 5.10 Staleness / Invalidation: `advance_source` records a new source version (with evidence);
  `stale_records` lists every derived record from an older version; `publish_gate` refuses stale publish
  (audited STALE_PUBLISH_REFUSED).

## Mutation families (MM1_MUTATIONS, 19)
MISSED_FINDING · STALE_MEMORY_ACCEPTED · SILENT_REPAIR · DERIVED_TO_CANON · HIDDEN_CHAIN ·
CIRCULAR_EVIDENCE_ACCEPTED · CONSENSUS_TO_TRUTH · FALSE_CONTRADICTION · DISSENT_LOST · MISSING_PROVENANCE ·
FIXED_CRITIC · FAKE_PRECISION · STALE_PUBLISH.
