# MU-M1 — CINEMATIC MIND, LAYER I

Programme: FORGE-MU · Depends on: MU-M0, U1, U2, U3 · Authoring: CLAUDE-AUTHORED under
FOUNDER_DELEGATED_DIRECTIVE_COMPLETION from Founder §030-§037. Not founder-transmitted text.

## Ownership boundary
Everything in `mind_universe/film_mind.py` is DERIVED and lives in MIND/<uid>/. Scenes are **mirrored
from a source with provenance, not owned**: scene canon belongs to Hollywood Zero, which is NOT
CONNECTED. Every scene record carries that ownership note. The Mind reads the Universe and the
Knowledge engine and writes neither (fingerprint-proven).

## Two clocks, never collapsed
- STORY time — when things happen in the world; character knowledge is placed on this clock.
- SCREEN order — when the audience sees scenes; audience knowledge is placed on this clock.
A scene carries both. Audience state at scene N counts only scenes with screen_order ≤ N, so a later
reveal never leaks backwards, and a flashback (low story_time, high screen_order) resolves correctly on
both clocks independently. Screen order is unique per branch.

## Film causal graph
Node kinds: SCENE · WORLD_FACT · STORY_EVENT · CHARACTER_STATE · AUDIENCE_KNOWLEDGE ·
CREATIVE_DECISION · SHOT · ASSET · SOUND_ELEMENT · MUSIC_CUE. Nodes referencing Universe objects are
validated against the Universe; derived nodes can never be FACT/CANON.
Dependency kinds: DEPENDS_ON · ESTABLISHES · PAYS_OFF · REVEALS · MOTIVATES · REQUIRES_ASSET ·
CONTINUITY · EDIT_DEPENDENCY · MUSIC_DEPENDENCY · PRODUCTION_IMPLICATION. Every edge requires an
evidence id, provenance, and a non-canon truth class; self-edges refused.
Founder questions answered by bounded traversal: `what_breaks_if_removed` ("What breaks if I remove
Scene 12?") and `why_required` ("Why is this required?"). Both are DERIVED_VIEW, depth-limited, and
delete nothing.

## Scene purpose
Multiple supported purposes per scene, each with evidence, classed CREATIVE_JUDGMENT. `purposes_of`
returns `score: None` — no formulaic universal scoring, and UNKNOWN when nothing is asserted.

## Audience questions
OPEN · PARTIALLY_ANSWERED · ANSWERED · INTENTIONALLY_UNRESOLVED · ABANDONED · UNKNOWN, tracked by
screen order. A question is UNKNOWN before the scene that raises it; answering before opening is
refused; `question_state(at_scene)` counts only events at or before that scene.

## Information flow
`trace(proposition)` returns source → character path (with pathway and source character) → audience path
(with screen order) → consequences (dependent nodes), plus current world truth. DERIVED_VIEW.

## Setup / payoff
Marks: SETUP · DEVELOPMENT · REMINDER · PAYOFF, each requiring evidence. `setup_payoff_analysis`
reports *possible* orphan setups, unsupported payoffs and over-repetition as CREATIVE_JUDGMENT with an
explicit note that a setup without payoff may be intentional. Intentionality is never manufactured.

## Reveals and dramatic irony
`dramatic_irony_at_scene` requires world truth KNOWN at the scene's story time **and** audience KNOWS by
screen order; otherwise it returns UNKNOWN and claims no irony. A scene with unknown story time cannot
place character knowledge and returns UNKNOWN. `reveal_report` gives learners, belief changes
(before/after on the story clock), audience before/after on the screen clock, and later dependents.

## Defect
MU-D7 — MU's own audit ledger lived at `<runtime root>/_audit/` but the ownership census had no owner
for it, so every audit file was reported as an ORPHAN. The census found this, not a human. Fixed by
declaring AUDIT as an explicit owner namespace; MU still cannot write the CAPTAIN namespace.

## Defects found after the M1 commit (recorded honestly)
MU-D8 — the mutation harness had no baseline check: it could run a campaign against a RED battery,
in which every mutant reads as KILLED. The first 114-mutant campaign on b291eba ran exactly that way
and is therefore INVALID and discarded. Fixed: `baseline_green` runs the unmutated battery in a
disposable copy first and refuses the campaign (exit 4, evidence `refused: BASELINE_RED`) if it is not
green; the self-test also requires a green baseline.
MU-D9 — process: M1 was committed while `test_census_reports_orphans_never_adopts` was red (the
fixture never created the AUDIT ledger file before the census). The full battery was not run before
that commit. Fixed test; rule restated: no commit without a green full battery.
Also: three harness self-test control anchors had gone stale after MU-D7; a test now checks that
every control anchor (except the deliberately missing one) exists in source.

## Mutation families registered (M1_MUTATIONS, 20)
AUDIENCE_TO_CHARACTER · FUTURE_REVEAL_LEAK · FALSE_DEPENDENCY · DERIVED_TO_CANON ·
MANUFACTURED_INTENT · FORMULAIC_SCORE · IRONY_MANUFACTURED · UNBOUNDED_TRAVERSAL ·
QUESTION_ANSWERED_BEFORE_OPENED · MISSING_EVIDENCE · CLOCK_COLLAPSE · SCENE_CANON_CLAIMED.
