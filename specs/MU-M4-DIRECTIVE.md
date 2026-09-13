# MU-M4 — CAMERA / COVERAGE / VISUAL GRAMMAR / MOTIF

Programme: FORGE-MU · Depends on: M1-M3 · Authoring: CLAUDE-AUTHORED under
FOUNDER_DELEGATED_DIRECTIVE_COMPLETION from constitution §4.19-§4.23. Not founder-transmitted text.

## `mind_universe/camera_mind.py` (DERIVED, MIND/<uid>/)
- Shot register: size/movement enums with UNKNOWN, optional positive lens_mm, subjects validated against
  the Universe, material PLANNED or AVAILABLE (AVAILABLE only with evidence that material exists). Each
  shot registers a SHOT node in the film causal graph (OBSERVATION, never canon).
- Camera Intention Graph (§4.19): SCENE_PURPOSE · AUDIENCE_INFORMATION · EMOTIONAL_RELATION · MOVEMENT ·
  FRAMING · DEPENDENCY, each CREATIVE_JUDGMENT with evidence. A shot cannot serve a scene purpose that no
  evidence asserts for the scene (CAMERA_INTENT_PURPOSE_NOT_ASSERTED). `why_shot` is UNKNOWN by default.
- Coverage Intelligence (§4.20): declared editorial options with structured needs; `coverage(scene,
  material)` reports SUPPORTED/UNSUPPORTED per need and option, measured only against declared
  intentions and only against material of the requested status (PLANNED ≠ AVAILABLE). With no options
  declared the answer is UNKNOWN — conventional coverage is never a law to measure against.
- Shot Necessity (§4.21): unique vs shared evidenced intentions per shot → UNIQUE_VALUE ·
  POSSIBLY_REDUNDANT · NO_EVIDENCED_INTENTION; `deleted: []` always.
- Visual Grammar Memory (§4.22): tendencies on LENS · DISTANCE · MOVEMENT · FRAMING · LIGHTING · PALETTE ·
  CONTRAST · BLOCKING · TEXTURE from project evidence; APPROVED only with a verified EBRAHIM statement
  (CAPTAIN/forged refused); `style_of=<named creator>` is refused outright (STYLE_CLONING_REFUSED).
- Visual Rhyme / Contrast / Motif (§4.23): IMAGE · MOVEMENT · COLOR · OBJECT · GESTURE · COMPOSITION
  occurrences with evidence; rhymes need ≥2 occurrences; intentionality UNKNOWN unless `motif_intent`
  supplies evidence; contrasts recorded explicitly with intentionality UNKNOWN.

## Defect found by the M4 battery
Coverage option order depended on JSON key order (random ids) — nondeterministic output. Fixed by
ordering on (recorded_at, option_id); the test is run three times.

## Mutation families (M4_MUTATIONS, 14)
MISSING_PROVENANCE · MANUFACTURED_INTENT · UNKNOWN_TO_KNOWN · SIMULATION_AS_REALITY · CONVENTION_AS_LAW ·
AUTO_DELETE · MISCLASSIFICATION · STYLE_CLONING · AUTHORITY_ESCALATION · FALSE_PATTERN.
