# MU-WORKSTATION-01 — Architecture Decision

## §001/§002 re-derivation (not the directive's reported state)

The directive's "reported starting state" (candidate `70f2e9e`, platform 1.2.0, "1023/1023 tests") is stale —
expected, since MU-REHEARSAL-02 ran to completion after that snapshot was written. Actual state at programme
start:

| | |
|---|---|
| Branch created for this programme | `mu-workstation-01`, from `7c2c603` |
| `7c2c603` is | the tip of `forge/mind-rehearsal-02`, itself chained through `mind-rehearsal-02d32-candidate` (`57acaaa`) back to the full 349/349 closure campaign |
| Tests at branch point | 1031/1031 green |
| Tags | 48, all historical, none moved |
| MU-D29–D32 | all fixed and bound on this exact lineage |

The workstation is therefore built on the most-tested, most-defect-fixed version of the engines that exists,
not on the directive's older snapshot. This is deliberate: the whole point of MU-WORKSTATION-01 is exposing
intelligence MU-REHEARSAL-02 just spent an entire programme verifying and repairing.

## §007 runtime architecture decision

**Decision: a local Flask application (stdlib-adjacent, already installed, not a new dependency to add
speculatively) serving server-rendered HTML (Jinja2, autoescape on) plus a small JSON API, run with Werkzeug's
built-in development server bound to `127.0.0.1` only.**

Derived, not assumed:
- `flask` (3.1.3), its templating engine `jinja2` (3.1.6), and its WSGI toolkit `werkzeug` (3.1.7) are **already
  installed in this environment** — nothing new is being introduced speculatively. `pyproject.toml`'s
  `dependencies` will declare it explicitly (matching the precedent set when `defusedxml` was added for FDX),
  so a real install pulls in exactly this, not whatever happens to be present.
- No other web framework, ORM, database, or frontend build toolchain (React/Vue/Next.js/Electron/FastAPI+ASGI
  server) exists anywhere in this repository. Introducing one would violate §007's explicit instruction not to
  blindly add a large dependency tree, and nothing about this product's scope needs one: it is a single-user,
  local, desktop-style tool, not a multi-user web service.
- Jinja2's autoescaping is **on by default** for `.html` templates, which is the single most important security
  property for §045/§061 (screenplay text — the one thing this whole product renders from an untrusted
  source — must never become live HTML/script). This is verified explicitly in the test suite below, not
  assumed from Flask's defaults.
- Werkzeug's development server is explicitly a *development* server; for a local single-user tool run by one
  person on their own machine, bound to loopback only, this is an honest, correctly-scoped choice — not a
  production web service and never described as one (§047, §090).

## §008 local-first consequences of this choice

- The server binds to `127.0.0.1` and nothing else; it is never reachable from another machine on the network
  by default.
- All state (the `MindPlatform` runtime root, ingested screenplay text, every derived record) lives in a local
  runtime directory on the machine running the server. Nothing is uploaded anywhere by this code.
- No CDN, no external font, no analytics/telemetry call exists anywhere in the templates or the server code.
  Verified by construction (nothing in this package makes an outbound request) and re-checked in the security
  pass before checkpoint.
- This is **not** the same runtime as an Artifact published through Claude's own tools — an Artifact is hosted
  on Anthropic's infrastructure, which would violate "no screenplay transmission" the moment real screenplay
  text flowed through it. The workstation is delivered as a **downloadable local application** the person
  installs and runs on their own machine, exactly as §009's "install/start the product" language implies.

## What this decision explicitly defers (§070–§072 firewalls, unchanged)

- No draft/revision version control (MU-DRAFT-01).
- No production scheduling/budgeting (MU-PRODUCTION-01).
- No live model/LLM integration (MU-MODEL-01) — the workstation must be, and is, useful with
  `NATURAL LANGUAGE MODEL: NOT CONFIGURED` shown truthfully wherever relevant.
- No HZ, Captain, or Lion Land connection of any kind.
