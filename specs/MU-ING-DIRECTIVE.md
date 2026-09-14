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
  dialogue line recorded with evidence id `fountain:<hash12>#S<n>:L<k>`; report is OBSERVATION with
  `promoted: []`. Same version re-ingested → idempotent (`already_ingested`). A DIFFERENT version while scenes
  exist → refused (INGEST_REFUSED): draft supersession over existing scenes is NOT BUILT and is recorded as
  debt rather than invented.

## What this does not do (by design)
No story time, no events, no facts, no relationships are inferred from prose. After ingestion the Mind
correctly answers UNKNOWN for anything that needs a story clock. Those anchors must come as evidence
(founder statements or additional sources), not from the parser.

## Mutation families (ING_MUTATIONS, 8)
CLOCK_COLLAPSE · ALIAS_CONFUSION · MISSING_PROVENANCE · MISCLASSIFICATION · SILENT_OMISSION · SILENT_OVERWRITE.
