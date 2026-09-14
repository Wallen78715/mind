# MU-ING — SOURCE INGESTION (Fountain screenplays)

Programme: FORGE-MU · Depends on: U1, M1, M2 · Authoring: CLAUDE-AUTHORED under the constitution's
provenance envelope (§3.2) and the Founder's "no real source has ever been loaded" gap. Not founder-transmitted.

## `mind_universe/ingest.py`
- `source_of(text)`: source_id `fountain:<sha256[:12]>`, source_version = full sha256. Change one byte and every
  derived record becomes STALE under MM1's staleness engine (tested).
- `parse_fountain(text)`: conservative. Scene headings (INT./EXT./INT./EXT./EST./I/E. or forced '.'), location /
  time-of-day split on ' - ' only when present (else UNKNOWN); character cues (all-caps line between a blank and
  a non-blank line, extensions V.O./O.S./O.C./CONT'D stripped and kept); dialogue until a blank line;
  parentheticals; transitions ('... TO:'); title page 'Key: value'. Anything uncertain (text before the first
  heading, an all-caps line with nothing after it) is UNPARSED with a reason — never dropped, never guessed.
- `FountainIngestor.ingest(text)`: scenes registered in SCREEN order with story time UNKNOWN (a script gives
  the order the audience sees, not when things happen); LOCATION and CHARACTER entities created once with
  screenplay provenance or resolved through `resolve_name` (AMBIGUOUS is reported, never picked); every
  dialogue line recorded with evidence id `screenplay:<doc>@<version12>#S<n>:L<k>` (bound to the draft version); report is OBSERVATION with
  `promoted: []`. Same version re-ingested → idempotent (`already_ingested`). A DIFFERENT version while scenes
  exist → refused (INGEST_REFUSED): draft supersession over existing scenes is NOT BUILT and is recorded as
  debt rather than invented.

## What this does not do (by design)
No story time, no events, no facts, no relationships are inferred from prose. After ingestion the Mind
correctly answers UNKNOWN for anything that needs a story clock. Those anchors must come as evidence
(founder statements or additional sources), not from the parser.

## Mutation families (ING_MUTATIONS, 8)
CLOCK_COLLAPSE · ALIAS_CONFUSION · MISSING_PROVENANCE · MISCLASSIFICATION · SILENT_OMISSION · SILENT_OVERWRITE.

## Addendum — draft supersession (built; closes the debt above)
- MU-D17: document identity had been the content hash, so a second draft looked like an unrelated source and
  staleness could not link drafts. Now `source_id = screenplay:<slug of the declared name>` (stable) and
  `source_version = sha256(text)`.
- Same document, new version: the old draft's live scenes are RETIRED (kept under `<ref>@<version12>`,
  `retired: True`, truth STALE, evidence recorded, SCENES_RETIRED audited); the new draft's scenes take the live
  refs; MM1 `advance_source` is called when the ingestor holds a MetaMind (otherwise the report says so), which
  makes every derived record from the old draft STALE and unpublishable; a conservative scene diff (matched by
  exact heading in order: ADDED / REMOVED / CHANGED-dialogue / unchanged) is reported; draft history is kept.
- `FilmMind._load("scenes")` returns live scenes only, so no engine mixes a superseded draft into a derived view;
  `_load_all_scenes()` exposes the raw table; `scene(<retired ref>)` refuses with a clear message.
- A DIFFERENT document in the same universe is still refused (multi-document universes NOT BUILT).
- Mutation families (DRAFT_MUTATIONS, 8): IDENTITY_IS_VERSION · STALE_MIXED_INTO_LIVE · STALE_PUBLISH ·
  MISSED_FINDING · MISSING_PROVENANCE · CROSS_DOCUMENT_MIX.

## ING2 — real-world Fountain elements (2026-09-14)
Boneyard (`/* */`) and notes (`[[ ]]`) are stripped from the story stream BEFORE parsing and kept as
records with their line numbers (line numbering stays stable, so evidence locators do not shift); they can
never become ACTION or a cue. Sections (`#`) and synopses (`=`) are STRUCTURE, not story. Page breaks (`===`)
are recorded. Centered text (`> <`) is CENTERED, not action. Forced action (`!`) is ACTION with the marker
removed. Inside dialogue: `(MORE)` / `(CONT'D)` continuation artifacts are CONTINUATION (never speech), lyrics
(`~`) are LYRIC (not a spoken claim), and a `^` dual-dialogue marker is kept as a flag, not part of the name.
Ingestion records only DIALOGUE lines as lines. Tests use original text. 9 ING2 mutants.
