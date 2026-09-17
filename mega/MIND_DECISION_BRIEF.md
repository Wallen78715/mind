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
| Battery | **1183/1183**, gate ×3 identical digests |
| Mutants | **19 workstation + 9 language**, all killed |
| Engines filmmaker-reachable | **11 of 18** (was 0 before the workstation programme) |
| Live-server proof | 24/24 over a real socket |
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

**1. Connect a real model provider** — *the biggest product unlock.*
Costs: a provider choice + your provider-neutrality decision. Buys: natural-language questions beyond the 11
bounded intents. Everything needed is built and frozen — contract, validation, provenance, governance tests,
mutants. I cannot fabricate one; that would break the standing no-fake-AI law.

**2. Authorise the ingest-persistence fix** — *the one open defect.*
Costs: an explicit decision to trade away part of a **verified** durability + lost-update guarantee, then a
careful rebuild of the storage layer. Buys: ingest stops being O(n²) (800 scenes: 29 s → seconds). Note the
practical impact is small — a typical 100–200 scene feature already ingests in 0.6–2.2 s. **My recommendation:
don't, yet.** The guarantee is load-bearing and the pain is theoretical for real scripts.

**3. MU-DRAFT-01 — draft/revision intelligence.**
Costs: a new programme. Buys: FDX↔FDX supersession, change detection, knowledge/continuity deltas across
drafts. This is the most *filmmaker-valuable* unbuilt capability, because real screenplays change constantly.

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

Say a number and I'll start.
