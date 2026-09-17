# MIND WORKSTATION 01 — Final Report

**The Cinematic Director Desk: from a Python-only intelligence engine to a filmmaker-usable local workstation.**

Builder: Fable. Branch `mu-workstation-01`. Latest candidate `ab69e43` (tag `mu-workstation-07-candidate`),
chained through seven bound checkpoints back to the MU-REHEARSAL-02 lineage and the full 349/349 closure. Every
historical tag intact; the frozen MU-MEGA (`0358d58`) and Mind-closure (`332f096`) candidates untouched.

## Why this programme existed
MU-REHEARSAL-02 verified deep cinematic intelligence but found a hard product-surface gap: **0 of 18 disclosed
engines were reachable by a filmmaker without writing Python.** This programme built the desk from which a
filmmaker can actually use them — without building a second brain.

## What was built (build order steps 1-20 of §092's 31)
A local Flask workstation (bound to 127.0.0.1, no outbound network, screenplay never leaves the machine) with a
read-only query layer that composes engine calls and holds **zero reasoning of its own** (§004). Surfaces:
project import/home, screenplay navigator, scene desk (with an operable two-clocks anchor), character mind,
knowledge timeline, who-knows-what grid, story/causality, the **WHY button** (the Whitebox feature), object
continuity trace, the **What-If Lab** (isolated counterfactuals), audience/dramatic-irony, the executive
briefing, and search. A clearly-labelled synthetic demo project showcases knowledge, a secret, continuity, and
causality.

## How to run it
```
pip install -e . --no-build-isolation
python3 run_local.py           # then open http://127.0.0.1:5055/
```
Project data lives under `~/.mind_workstation` (override with `MIND_WORKSTATION_HOME`).

## Assurance
- **1183 tests** total at candidate `d476c22` (was 1087 when this report was first written), full battery green, 3 identical gate digests.
- **11 workstation mutants**, all KILLED — each guarding a specific integrity property (no backward knowledge
  leak, canon-safe what-ifs, WHY can't fake evidence, briefing can't hide risks, search can't match everything,
  truthful errors, format allowlist, scene scoping). Delta campaigns chained across all seven checkpoints.
- **Self-audit PASS, checkpoint gate PASS** at every checkpoint.
- **Clean-room restore** from the exported archive at every checkpoint: fresh `pip install` (resolving flask as
  a declared dependency), full battery, and an **18-check live-server proof** that starts the real server on a
  real socket and drives the full filmmaker journey — all green in isolation.
- **0 product defects** — the workstation added no engine logic; all findings were workstation-layer
  design/fixture matters, disclosed honestly (see FINDINGS.json).

## §82 — If Ebrahim drops a real Fountain or FDX screenplay into this tomorrow, what can he do?
He can: import it and get a project; browse every scene with its real dialogue and characters; anchor story
times and see screen-order-vs-story-time; open any character and see what they know/believe/don't, when each
thing changes, and **why** (with the evidence); ask **who knows what** at any scene and see the dramatic irony;
inspect the story's events, causal links, and any contradictions; trace any object's continuity; run a
**what-if** that removes an event and see the consequences without touching his story; read a one-screen
executive briefing; and search for anything by name. He **cannot** yet: get director/coverage, edit/rhythm, or
sound analysis through the UI (those engines exist and were tested, but have no surface yet), or a single
setup/payoff verdict (the pieces are reachable but not composed into one surface).

## §94 — What success actually means here
Success was never "a new UI exists." It is that **a filmmaker can reach MIND's real intelligence, the engines
compose into filmmaker tasks, MIND can show WHY it believes something, and every green claim corresponds to a
real, tested filmmaker experience.** That is what this candidate delivers for its built surfaces, and it states
plainly which surfaces are not yet built.

## Deliverables (this fact pack)
ARCHITECTURE.md · ENGINE_SURFACE_MATRIX.json · CAPABILITY_MATRIX.json · FILMMAKER_JOURNEYS.md · FINDINGS.json
(incl. mutation report) · SECURITY_REPORT.md · PERFORMANCE.md · BEFORE_AFTER.md · TRUTH_CEILING.md ·
NEXT_GAPS.md · this report. Runnable workstation: `run_local.py`.

## Truth ceiling (unchanged)
LOCAL FILMMAKER WORKSTATION CANDIDATE · INTERNALLY TESTED · SYNTHETICALLY REHEARSED · NOT EXTERNALLY VALIDATED ·
HZ NOT CONNECTED · CAPTAIN WRITE NONE · NO MODEL CONFIGURED · NO REAL SCREENPLAY EVER INGESTED · NO AGI CLAIM.
This programme makes the intelligence reachable; it does not raise the ceiling.

---

## WHAT HAS CHANGED SINCE THIS REPORT WAS WRITTEN (current to candidate `d476c22`)

This report described the workstation at `ab69e43`. Significant work has landed since; a reader should not
treat the above as the current picture.

**Delivered:**
- **Director Desk, Edit Room, Sound Desk, Setup/Payoff Desk, Story-Thread view** — completing every
  directive-named surface (`d0e75e9`, `23d9280`, `3f0c918`, `21d4ba1`).
- **MU-MODEL-01 — the governed natural-language layer** (`0c3afbb`, `64fe750`, `61aa914`). A filmmaker can ask
  in their own words and get an evidence-backed answer, with `--why` showing the real acquisition chain. It is
  **provider-neutral and model-OPTIONAL**: `MODEL_NOT_CONFIGURED` is the real state and the layer is fully
  useful with no model. A provider may only route to a real query and pick among MIND-owned phrasing styles —
  it can never author a fact. No provider is connected.

**Three real defects found by adversarial passes and fixed** (none of which a green test suite revealed):
- **WS-F6** audience/briefing took 3.6 s and 587 KB at 100-scene scale → bounded scan with honest labelling
  (369 ms / 60 KB). Found only after catching that the first scale measurement was *vacuous*.
- **WS-F7** a cross-site POST was **demonstrated to write canon** (`story_time None → 666.0`) → Host +
  Origin/Referer validation. This corrected an earlier assessment in this fact pack that had called missing
  CSRF "acceptable for a loopback-only tool".
- **WS-F8** the Story Threads page emitted its own 404-ing links for values containing `/` → query parameters.

**One confirmed defect deliberately NOT fixed:** `MU-F-INGEST-QUADRATIC` (ingest is O(n²); whole-store rewrite
per record). Fixing it would trade away a durability + cross-process lost-update guarantee that has since been
**verified** (640/640 records survive concurrently; removing the lock loses 173/200). It needs an explicit
decision, not a silent optimisation.

**Properties upgraded from thinly-tested to exhaustively proven:** no-backward-knowledge-leak at scale
(9,900 engine queries, 4,000 grid cells, 340 audience checks → 0 leaks, with positive controls), canon
isolation under repeated what-ifs, cross-process lost-update (with a negative control), §42 format parity
through the product surface, and §47 ingest determinism (scoped honestly to derived content, not opaque IDs).

**Current figures:** battery **1183**, 19 workstation mutants + 9 natural-language mutants, all killed.
