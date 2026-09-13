# MU-M3 — PERFORMANCE / BLOCKING / SPACE

Programme: FORGE-MU · Depends on: U1-U3, M1, M2 · Authoring: CLAUDE-AUTHORED under
FOUNDER_DELEGATED_DIRECTIVE_COMPLETION from Founder §045-§047. Not founder-transmitted text.

## `mind_universe/staging_mind.py` (DERIVED, MIND/<uid>/)
- Space Graph: zones defined from a source inside LOCATION/BUILDING/VEHICLE entities; CONTAINS /
  ADJACENT_TO / CONNECTED_TO / VISIBLE_FROM / REACHABLE_FROM read from U3 typed relations; distance
  only where a source states it (`distance()` is UNKNOWN otherwise); zone connectivity only from
  explicit evidence (`connect_zones`) — unknown geometry stays unknown.
- Blocking: positions and moves per scene/beat with evidence and known zones; ENTRANCE/EXIT are moves
  from/to OFF; screen direction is an enum with UNKNOWN; `can_see` is True only for the same zone,
  False when off, UNKNOWN across zones (no VISIBLE_FROM inference is invented).
- Screen Geography: exit zone at scene N vs entry zone at scene N+1 (same character, same location):
  SCREEN_GEOGRAPHY_BREAK when explicitly not connected, SCREEN_GEOGRAPHY_UNKNOWN when connectivity is
  unknown, nothing when equal/connected. Findings carry evidence and are never repaired.
- Micro-beats: recorded only from a source; `beats()` reports `segmented: False`/UNKNOWN when none —
  scenes are never forced into segmentation.
- Performance brief (PROPOSAL): objective (latest GOAL observation ≤ scene), motives (M2 `why`,
  UNKNOWN default), knowledge (U2 state at the scene's story time — no telepathy), physical
  condition (world facts for the character at story time), emotion (M2), relationships (M2),
  subtext (CREATIVE_JUDGMENT), blocking, camera (UNKNOWN until M4). With no story time the
  knowledge/physical elements degrade to UNKNOWN. The Universe fingerprint is unchanged by a brief.

## Mutation families registered (M3_MUTATIONS, 13)
GEOMETRY_FABRICATED · MISSING_PROVENANCE · SILENT_REPAIR · UNKNOWN_HIDDEN · FORCED_SEGMENTATION ·
PROPOSAL_TO_CANON · TELEPATHY · UNKNOWN_TO_KNOWN · MALFORMED_ENUM · MISCLASSIFICATION.
