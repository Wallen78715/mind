# MU-M2 — CHARACTER INTELLIGENCE

Programme: FORGE-MU · Depends on: U1-U3, M1 · Authoring: CLAUDE-AUTHORED under
FOUNDER_DELEGATED_DIRECTIVE_COMPLETION from Founder §038-§044. Not founder-transmitted text.

## Engines — `mind_universe/character_mind.py` (all DERIVED, MIND/<uid>/)
- Character Arc: evidence-backed observations per dimension (BELIEF · GOAL · BEHAVIOR · RELATIONSHIP ·
  EMOTION · AGENCY) at scenes; `arc()` lists changes where consecutive evidence differs. `template: None`
  — no three-act or other universal shape. KNOWLEDGE cannot be asserted here: it is derived from U2 for
  the propositions requested (KNOWLEDGE_DIMENSION_IS_READ_FROM_U2 refusal).
- Motivation: EXPLICIT (needs the quoted line/action) · SUPPORTED_INFERENCE · POSSIBLE_INTERPRETATION ·
  UNKNOWN. `why()` returns the strongest supported class and all candidates; with no evidence it answers
  UNKNOWN and never invents a motive.
- Agency: CHOICE · REACTION · COERCION · EXTERNAL_FORCE · ACCIDENT · UNKNOWN per outcome, optional actor.
  `agency_profile` returns counts and `score: None`.
- Relationship / Power: directional observations (UP/DOWN/STABLE/UNKNOWN) on TRUST · CONFLICT ·
  DEPENDENCE · POWER · KNOWLEDGE · AFFECTION · DISTANCE · ALLIANCE with evidence; `measurement: None`.
  `power(a, b, scene)` reports who holds situational leverage from POWER evidence at or before the
  scene, UNKNOWN by default; no future evidence leaks backwards.
- Emotional Continuity Twin: {state, intensity_band, cause, evidence} per scene; scalars refused;
  `emotional_continuity` orders on the STORY clock, reports what changed / what caused it (UNKNOWN when
  absent) / whether the previous state supports the current (HYPOTHESIS when unsupported), lists scenes
  with unknown story time, and flags STALE entries when a current source version differs.
- Subtext: CREATIVE_JUDGMENT with basis GOAL/BELIEF/BEHAVIOR/RELATIONSHIP/CONTEXT; `canonical=True` is
  refused (SUBTEXT_CANON_REFUSED).
- Says-vs-knows: a line's claim checked against the speaker's U2 state at the scene's story time —
  CONSISTENT · SINCERE_BUT_FALSE · POSSIBLE_LIE_OR_ERROR · UNSUPPORTED_CLAIM · UNKNOWN (no story time).
  Analysis, not judgment; contradiction may be intentional.
- Behavior-vs-dialogue: pairs lines with BEHAVIOR observations in the same scene; surfaced, not judged.

## Mutation families registered (M2_MUTATIONS, 18)
EMOTION_INVENTED · FAKE_SCALAR · MOTIVATION_INVENTED · INTERPRETATION_TO_CANON · RELATIONSHIP_TO_FACT ·
UNIVERSAL_SCORE · KNOWLEDGE_CONTAMINATION · STALE_MEMORY_ACCEPTED · UNKNOWN_TO_KNOWN · FUTURE_LEAK ·
CLOCK_COLLAPSE · SILENT_OMISSION · MALFORMED_INPUT.
