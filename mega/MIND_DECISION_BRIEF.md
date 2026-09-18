# MIND — DECISION BRIEF

One page. Machine-derived at candidate `d476c22` (docs current to `321c940`). Everything below is backed by
evidence in the repository; nothing here is aspiration.

---

## Where MIND is

A **local filmmaker workstation over a governed cinematic reasoning engine**, reachable two ways: by
navigation (27 web routes) and by question (11 natural-language intents + CLI). No model required, no external
system connected, nothing frozen ever modified.

| | |
|---|---|
| Battery | **1270/1270**, gate ×3 identical digests |
| Mutants | **31 workstation + 12 language + 10 draft + 3 delta**, all killed |
| Engines filmmaker-reachable | **14 of 18** (was 0 before the workstation programme; `hz` and `model` need external systems) |
| Live-server proof | 34/34 over a real socket |
| Frozen anchors | `0358d58`, `332f096`, `21d4ba1` — untouched all session |

**Proven properties** (each with positive/negative controls so none can pass vacuously):
no backward knowledge leak at scale (9,900 engine queries, 4,000 grid cells, 340 audience checks → 0 leaks) ·
canon isolation under repeated what-ifs (byte-identical throughout) · cross-process lost-update safety
(640/640 survive; removing the lock loses 173/200) · Fountain/FDX parity through the product surface · ingest
determinism (scoped to derived content, not opaque IDs).

**Defects found and fixed by attacking my own claims** — none surfaced by a green test suite:
performance (3.6 s → 369 ms) · a **demonstrated cross-site canon write** · self-generated broken links.

**Truth ceiling, unchanged:** internally tested, synthetically rehearsed, **not** externally validated, **not**
independently audited, no real screenplay ever ingested, no model connected, no AGI claim.

---

## The five open decisions

Only you can make these. Each line says what it costs and what it buys.

**1. Connect a real model provider** — *the biggest product unlock, and now a small task.*
Costs: write a small adapter (two methods) and set one environment variable. **MIND's entire side is built and
validated** (MU-CONNECT-01): it imports your adapter, checks it against the contract, probes its safety rules,
and refuses it with a specific reason if it does not conform. Buys: far more than better question-answering. It also **unlocks dormant cinematic intelligence** —
MIND can already tell a character who is SINCERELY WRONG from one who may be LYING, per line, per
scene, but the capability never fires because nothing links dialogue to the claims it makes. A provider
supplies exactly that linkage (it proposes the claim; the engine judges). Also feeds character arc,
relationship and power analysis, all built and currently UNKNOWN for want of observations. See
`mega/MIND_DORMANT_CAPABILITY_ANALYSIS.md`. Plus natural-language questions beyond the 14 bounded intents. Template: `mega/MIND_CONNECTION_GUIDE.md`. I cannot supply the provider itself; fabricating
one would break the standing no-fake-AI law.

**2. Authorise the ingest-persistence fix** — *the one open defect.*
Costs: an explicit decision to trade away part of a **verified** durability + lost-update guarantee, then a
careful rebuild of the storage layer. Buys: ingest stops being O(n²) (800 scenes: 29 s → seconds). Note the
practical impact is small — a typical 100–200 scene feature already ingests in 0.6–2.2 s. **My recommendation:
don't, yet.** The guarantee is load-bearing and the pain is theoretical for real scripts.

**3. ~~MU-DRAFT-01~~ — DONE** (steps 1-5, plus MU-PRODUCTION-01 steps 1-3, MU-META-01 and MU-META-02).
Draft intelligence, production intelligence, coverage and self-knowledge are all built, frozen and reachable.
Nothing on this line is outstanding.

**4. External assurance.**
Costs: a genuinely separate evaluator. Buys: the one claim I structurally cannot provide — by the programme's
own rule, builder testing is never independent review, however thorough.

**5. Real filmmaker validation.**
Costs: a filmmaker and an authorised screenplay. Buys: the difference between "synthetically rehearsed" and
"actually validated" — currently the largest gap between what MIND is and what it claims.

---

## If you want my read

**MU-DRAFT-01 (3)** is where the next real product value is: screenplays change, and MIND currently models a
single frozen draft. **Filmmaker validation (5)** is what would most improve the honesty of every claim above.
**The provider (1)** is the biggest capability unlock but depends on availability. I'd leave **(2)** alone and
treat **(4)** as a later gate.

Connecting (1) or (2) is now a bounded adapter-writing task rather than a programme — see
`mega/MIND_CONNECTION_GUIDE.md`. Say a number and I'll start.
