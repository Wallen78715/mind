# MU-X1 — CROSS-ENGINE INTELLIGENCE (emergent, beyond the specification)

Authoring: CLAUDE-AUTHORED under the constitution's §093/§154 mandate ("what becomes possible now?").
Not founder-transmitted; not in the Founder's package list. Each capability is a fold over evidence the
engines already classify; nothing new is inferred and nothing is written.

- `audience_lead(character, scene)` — every proposition the audience has learned by screen order that the
  character does not hold at the scene's story time (DOES_NOT_KNOW / FALSE_BELIEF / SUSPECTS), plus what is
  shared. UNKNOWN when the scene has no story time. Answers "What does the audience know that Alex doesn't?"
- `information_load()` — first audience exposure per scene by screen order; counts only, no judgement.
- `scene_knowledge_audit(scene)` — every line with attached claims checked with M2 `says_vs_knows`;
  flags UNSUPPORTED_CLAIM / POSSIBLE_LIE_OR_ERROR as analysis (a lie may be intentional).
- `emotion_cause_check(character)` — emotional states whose `cause_proposition` the character cannot hold
  at that time: EMOTION_CAUSED_BY_UNHELD_KNOWLEDGE (possible missing acquisition path).

Hooks added to M2 for evidence only: `record_line(..., claims=[...])`, `emotional_state(..., cause_proposition=...)`.
Mutation families (X1_MUTATIONS, 6): FUTURE_REVEAL_LEAK · TELEPATHY · UNKNOWN_TO_KNOWN · DOUBLE_COUNT ·
SILENT_OMISSION · MISSED_FINDING.
