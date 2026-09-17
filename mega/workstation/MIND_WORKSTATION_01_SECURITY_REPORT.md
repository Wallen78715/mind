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

## §47 update — browser-origin protection (CORRECTS an earlier assessment)

An earlier version of this report said missing CSRF protection was "acceptable for a loopback-only single-user
tool". **That reasoning was incomplete.** Binding to 127.0.0.1 does not mean unreachable: any website the
operator visits in the same browser can issue a cross-site POST to the workstation. This was **demonstrated
against the real build** — a request carrying `Origin: https://evil.example` drove the anchor route and
**wrote canon** (scene story_time `None` -> `666.0`), and a forged `Host: evil.example` was accepted.

Fixed (MU-WORKSTATION-HARDENING, candidate `8098c1e`):
- **Host validation on every request** — must be a loopback name; blocks DNS rebinding.
- **Origin/Referer validation on state-changing methods** — a cross-site Origin/Referer is refused (403).
- Implemented as a pure function `check_request(...)`, independently testable.

After the fix the identical attack returns 403 with canon untouched; legitimate same-origin use is unaffected.
8 regression tests and 3 mutants (`ws_cross_site_state_change_allowed`, `ws_forged_host_accepted`,
`ws_hardening_guard_not_wired`) — all killed.

## What is NOT claimed
Not a production web service. Werkzeug's development server is used, correctly scoped for a single local user.
The hardening above is **not** a CSRF token scheme and **not** authentication: a request with no Origin and no
Referer is deliberately allowed (curl/scripts), because the threat model is the operator's *browser* being used
against them. A local process that can forge arbitrary headers already has host-level access and is outside
this boundary. This closes one demonstrated hole; it is not a security certification.
