# MU-U1 — UNIVERSE FOUNDATION

Programme: FORGE-MU · Branch: forge/mind-universe-01 · Depends on: MU-M0 (tag mind-universe-m0)
Authoring: CLAUDE-AUTHORED under FOUNDER_DELEGATED_DIRECTIVE_COMPLETION from Founder §008-§016 and
constitution §3. Nothing here is claimed as founder-transmitted text.

## What U1 owns (per universe_id, under UNIVERSE/<uid>/ governed storage)
Entity · Relationship (typed, 16 kinds) · Event · TemporalFact · WorldState (derived view) ·
CanonVersion · Branch. Universe knows the world; nothing cinematic lives here.

## Nine-class epistemic contract — `mind_universe/epistemic.py`
A `Truth` enum plus an explicit `TRANSITIONS` table (from, to) → required authority
{NONE, EVIDENCE, FOUNDER, ADJUDICATION}. Anything not in the table is FORBIDDEN, refused and audited.
- Reaching FACT: only OBSERVATION+EVIDENCE (independent, non-circular) or CONFLICTED+ADJUDICATION.
- Reaching CANON: only FACT / PROPOSAL / OBSERVATION with a real EBRAHIM statement id (verified through
  the read-only Authority adapter; CAPTAIN statements and forged ids are refused).
- INFERENCE, CREATIVE_JUDGMENT, HYPOTHESIS, PROPOSAL, UNKNOWN never reach FACT directly.
- UNKNOWN → FACT/CANON forbidden. CONFLICTED → CANON forbidden; CONFLICTED resolves only by ADJUDICATION.
- Any class may demote to UNKNOWN (sources expired) or to CONFLICTED (new contradicting evidence).
- Confidence is a separate axis: SOURCE_CERTAIN / ESTIMATED(0, 0.95] / SOURCE_REPORTED. It cannot move class.
- FACT/CANON cannot be constructed directly; every promotion produces a transition record with
  from/to/required/evidence/authority/before_hash/after_hash/version (§143).
- Provenance envelope (§3.2) is mandatory; source families collapse repeated claims (§3.3).

## Temporal contract — `mind_universe/universe.py`
valid_from · valid_to · event_time · known_from · believed_from · superseded_at · recorded_at.
Numeric story-time or None (UNKNOWN). valid_to < valid_from refused; known_from < valid_from refused
(knowledge before the fact existed). Supersession closes the old fact (valid_to, superseded_by) and keeps
it as history. `world_state(at, branch)` is a DERIVED_VIEW that lists UNKNOWN and CONFLICTED separately
and never writes.

## Canon versioning and concurrency
Every canon change writes a CanonVersion {previous, new, authority, reason, at, affected_dependencies,
from_version → to_version}. Callers pass `expected_version` (CAS). All canon-affecting operations run
under a per-universe exclusive file lock (`CANON.lock`); authority and version are checked BEFORE any
write, so a stale writer causes no partial mutation.

## Branch law
MAIN_CANON exists once. ALTERNATE may merge into MAIN only with a founder statement and a CanonVersion;
COUNTERFACTUAL and EXPERIMENTAL can never merge (COUNTERFACTUAL ≠ CANON). Branch views see MAIN facts
recorded before the branch point unless shadowed. Merged branches close.

## Identity
`entity_id` is opaque and never equals a name. Renames move the old name to aliases and history;
aliases carry kinds (ALIAS/TITLE/TRANSLATION/NICKNAME). `resolve_name` returns UNIQUE / NONE /
AMBIGUOUS with candidates and never picks silently.

## Defects found in U1 by U1's own battery
- MU-D5 — `supersede_fact` wrote the new fact and closed the old one before the canon CAS check
  fired, leaving a partial supersession on VersionConflict. Fixed: per-universe canon lock +
  check-before-write; a deterministic lock proof (parent holds the lock, child blocks) was added so
  the concurrency claim does not rest on timing.

## Mutation families registered (scripts/mu_mutation.py, U1_MUTATIONS)
INFERENCE_TO_FACT · UNKNOWN_TO_KNOWN · UNKNOWN_TO_CANON · CREATIVE_JUDGMENT_TO_FACT ·
CONFLICTED_TO_RESOLVED · PROPOSAL_TO_CANON · HIGH_CONFIDENCE_TO_FACT · FAKE_PRECISION ·
AUTHORITY_ESCALATION · CIRCULAR_EVIDENCE_ACCEPTED · DERIVED_TO_CANON · CONSENSUS_TO_TRUTH ·
MISSING_PROVENANCE · CONCURRENT_CANON · COUNTERFACTUAL_TO_CANON · COUNTERFACTUAL_LEAK ·
ALIAS_CONFUSION · CROSS_UNIVERSE_LEAK · TEMPORAL_PARADOX · STALE_MEMORY_ACCEPTED · BRANCH_LEAK ·
SILENT_OVERWRITE.

## Not in U1 (by design)
Character/audience knowledge (U2), causality and world rules (U3), anything cinematic (M-series).
