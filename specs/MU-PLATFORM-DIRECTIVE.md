# MU-PLATFORM-01 — PLUG-AND-PLAY SURFACE (forward branch forge/mind-universe-platform-01)

Founder authorization (2026-09-15): "continue building as much as possible towards a plug-and-play ready platform."
The frozen candidate 0358d58 and its evidence tags are untouched; this branch starts from the evidence commit 0a4f302.
Authoring: CLAUDE-AUTHORED. Not independently audited. The truth ceiling is unchanged.

## What "plug-and-play" means here, and what it does not
Plug-and-play = a stable, versioned, installable, machine-validated surface that a future governed consumer can plug into
WITHOUT anything being connected now. It does NOT mean: Hollywood Zero connected, a Captain bridge, a live model provider,
a real screenplay, production or release readiness.

## Built
- `pyproject.toml` — installable distribution `mind-universe 1.0.0` (setuptools; `pip install -e . --no-build-isolation`
  in an offline sandbox); console script `mu` → `mind_universe.cli_entry:main`.
- `mind_universe/platform.py` — `MindPlatform(runtime_root, universe_id)` wires every engine exactly as the system scenario
  does. PLATFORM_API_VERSION = 1.0.0; the operation list is frozen by test (`anchor, doctor, ingest, register_ingestor,
  register_source, report, resolve_evidence, to_json`). `doctor()` reports namespaces, orphans, Captain (write FORBIDDEN,
  bridge NONE), Hollywood Zero (NOT CONNECTED via the captain lineage's contract object), model provider (NOT_CONFIGURED),
  Layer III states (all OFF) and breaches, evidence registry, audit-chain integrity. `ModelProviderSeam` refuses with
  MODEL_NOT_CONFIGURED instead of manufacturing output (§508). Source ingestors are pluggable by name; unknown formats are
  refused, never guessed.
- `mind_universe/contracts/` — dependency-free shape + truth-label contracts for platform outputs (scene, ingest_report,
  evidence_resolution, audience_lead, clock_consistency, continuity_report, doctor, knowledge_state). A derived output
  claiming FACT/CANON is a contract violation. Contracts grant no authority.
- `mind_universe/cli_entry.py` — `mu version | surface | doctor | ingest | source | anchor | report | resolve`; engine
  refusals surface as `refused` with exit 3.

## Specified, NOT connected (Waves BP/BQ of MU-MEGA remain unconnected by law)
### Governed Knowledge Bridge (Captain ⇄ Mind) — request/response contract
request = {request_id, domain ∈ {WORLD, CHARACTER, SCENE, EVIDENCE}, purpose, minimum_data, epistemic_class_required,
evidence_ids[], provenance, authority (founder statement id or NONE), expiry}. response = {request_id, payload with truth
labels, epistemic_class, evidence_ids[], provenance, limitations[], authority = NONE}. The Mind never writes the Captain
namespace through this bridge; a write requires a separately authorized programme. No implementation exists; the read
adapters are the only live seam.
### HZ Future Contract — Mind-side outputs HZ might consume
scene analysis · character knowledge state · continuity finding · causal graph · creative options · production
observations · evidence bundle. Each output states WHAT IT IS / WHAT IT IS NOT / EPISTEMIC CLASS / EVIDENCE / LIMITATIONS /
AUTHORITY = NONE. The contracts module is the validation seam; `HZReadAdapter` answers NOT CONNECTED.

## Mutation families (PLATFORM_MUTATIONS, 8)
FAKE_PROVIDER · FORMAT_GUESSED · DANGLING_EVIDENCE_ACCEPTED · STATE_HIDDEN · UNVERSIONED_SURFACE · DERIVED_TO_CANON ·
UNKNOWN_LABEL_ACCEPTED · REFUSAL_HIDDEN.

## Added: production-document ingestion (Wave BH readiness) and machine-checkable bridge/HZ contracts
- `mind_universe/ingest_shotlist.py` — CSV shot lists with a DECLARED column mapping (required: scene, label; optional:
  size, movement, lens_mm, framing, subjects). Columns are never guessed; unmapped columns and unparseable rows are reported;
  unknown sizes/movements become UNKNOWN and are counted; unresolvable or ambiguous subject names are reported, never picked;
  shots are PLANNED with per-row evidence ids `shotlist:<doc>@<hash12>#R<n>`; the versioned document is registered in the
  evidence registry; a shot list never creates scenes. Platform format name: `shotlist-csv`.
- `validate_bridge_request/response` and `validate_hz_output` make the bridge and HZ contracts machine-checkable
  (write refused, authority always NONE, FACT/CANON never asserted, connection never claimed). Still NOT connected.
- Mutation families (SHOTLIST_MUTATIONS, 8): FORMAT_GUESSED · UNKNOWN_TO_KNOWN · SILENT_CREATION · ALIAS_CONFUSION ·
  MISSING_PROVENANCE · CAPTAIN_WRITE · AUTHORITY_ESCALATION · HZ_FAKE_CONNECTION.
