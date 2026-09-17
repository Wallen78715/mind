# MU-WORKSTATION-01 — Security Report

Scope: the workstation is a local Flask surface over the existing engines. It adds an HTTP/rendering layer;
its security burden is (1) not weakening any engine safety property, and (2) not introducing web
vulnerabilities. Both are tested, not asserted.

## §44/§45 — Screenplay content is untrusted, and stays text
Every place the workstation renders screenplay-derived content — dialogue, scene headings, character names,
object names, event descriptions — it flows through Jinja2's autoescaping (on by default for .html templates;
nothing is marked `| safe`). Verified by direct attack, not assumption:
- Hostile `<script>` and `<img onerror>` in **dialogue text** → escaped (`test_dialogue_text_xss_escaped_on_scene_desk`).
- Hostile `<script>` in a **scene heading** → escaped (`test_scene_heading_xss_escaped_on_screenplay_navigator`).
- Hostile **project name**, **filename**, **file extension**, and **search term** → escaped
  (`XSSTests`, `SearchTests.test_search_term_is_escaped_not_executed`).
None of the injected markup ever appears unescaped in any rendered page.

## §46 — File safety
Ingestion uses ONLY the canonical Fountain/FDX ingestors — the workstation implements no parser of its own, so
it inherits every ingestor security property proven across the Mind programme:
- Unsupported extension → refused (400), never guessed.
- Malformed FDX → refused (422) with the real exception type shown, never swallowed.
- **XXE-bearing FDX** (DTD + external entity) → refused by the ingestor's `defusedxml` DTD protection (422).
- Non-UTF-8 Fountain → refused (400), never silently mangled (mutation-guarded).
- Oversized input → capped at the HTTP layer (16 MB) and again by the ingestor.
Verified by `RefusalTests`.

## §41/§48 — Canon and Captain boundaries
- The What-If Lab route **fingerprints MAIN canon (facts/events/relations) before and after** creating a
  counterfactual and refuses (500, honest error) if they differ. A test asserts byte-identical canon across a
  real what-if. The engine's own branch isolation is thereby double-checked at the surface.
- No workstation route writes to the Captain namespace; `doctor().captain.write` is shown as FORBIDDEN and the
  workstation creates no write path. (The engines forbid it; the surface only displays the status.)

## §47 — Local service safety
- The server binds to **`127.0.0.1` only** — verified literally in `run_local.py` source and by a live-server
  proof that starts the real process. Not reachable from another host by default.
- `debug=False` in the run command — no interactive debugger, no code execution console.
- No outbound network call exists anywhere in the workstation package: no CDN, no external font, no analytics,
  no telemetry. A screenplay never leaves the machine.

## §49 — HZ / model honesty
The workstation shows `Hollywood Zero: NOT CONNECTED` and `model: NOT_CONFIGURED` as read from `doctor()`. It
never implies HZ is running or that a model was involved; the Briefing states explicitly that no language model
was used and none is required.

## What is NOT claimed
Not a production web service. Werkzeug's development server is used, correctly scoped for a single local user.
No CSRF tokens on the POST routes (what-if creation, anchoring, import) — acceptable for a loopback-only
single-user tool, and recorded here honestly rather than papered over; a future multi-user or exposed
deployment would require them (see NEXT_GAPS).
