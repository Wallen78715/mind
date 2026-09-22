# MIND — FINAL CLOSURE row 17: invalidation / staleness mechanisms, mapped and reconciled (§012)

Derived mechanically at `a466850` (every product function with ≥3 staleness/supersession/carry references: 30), then
read. Each mechanism answers a *scoped* question; the table says which. Where two mechanisms answered the SAME question
they were checked for disagreement.

| Question | Authority (one) | Consumers that must agree with it | Stale state visible? |
|---|---|---|---|
| Which version of each source is current? | `MetaMind.advance_source` → `sources` register (evidence required; advanced on every draft supersession — before the first, the live scenes' version is the only one) | `MetaMind.epistemic_audit` / `stale_records` / `publish_gate`; `queries.stale_proposition_keys` (reuses `stale_records`); `queries.character_profile`, `self_knowledge_view`; **`draft_carry.current_source_version` (reconciled here)** | Yes: OUTLIVED_SOURCE findings; STALE publish refusal; profile marks stale propositions |
| Which scene analyses may carry to a new draft? | `draft_carry.plan_carry_forward` (content signature per scene, current draft only) | `draft_delta` (reports the plan), `app.import_draft`, `apply_carry_forward` | Yes: CARRIED / NEEDS_REVIEW / mis-attached per scene, with reasons |
| Is a fact / scene / anchor superseded? | `Universe._supersede_locked`; `FilmMind.retire_scenes`; `FilmMind.anchor_story_time` (via `platform.anchor`) | world_state (valid ranges), scenes report (retired kept, marked) | Yes: superseded records kept with truth, never deleted |
| Is an assumption invalidated? | `DecisionMind.invalidate` | `uncertainty_heatmap`; `queries.founder_decision_brief` (lists only non-invalidated assumptions) | Yes: heatmap counts invalidated per area |
| Is emotional continuity stale? | `CharacterMind.emotional_continuity(current_source_versions=...)` — caller-supplied map | no product caller today (grep: 0 call sites) | Only if a caller supplies the register |
| Is a runtime lock stale? | `IsolatedRuntimeRoot.acquire` | — (process coordination, not story truth) | n/a |

**The one disagreement found and repaired.** `draft_carry.current_source_version` inferred the current draft from the
most recently recorded dialogue line; the register is the declared authority. A new draft with no dialogue left the
inference on the old draft, and the carry-forward plan called changed scenes "unchanged" (reproduced). It now reads
the register for the source the live scenes cite (the register records moves; before the first supersession the live
scenes' own version is the only one); a test pins it equal to the register and to the live scenes'
provenance after every ingest, and a causal mutant (restore the dialogue inference) is killed by its owning check.

**Recorded, not built.** `emotional_continuity` accepts a caller-supplied version map and has no product caller; any
future caller must pass the register (noted for the Brain Passport). Staleness is advanced only when a MetaMind is
supplied to the ingestor: the platform always supplies one; direct ingestor use without it says so in its report
(`staleness_recorded: false`, with the call to make).
