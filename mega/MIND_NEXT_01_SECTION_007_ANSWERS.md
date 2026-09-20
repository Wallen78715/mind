# MIND-NEXT-01 — §007 ANSWER SHEET for the deferred decision-layer cells (CA, CB, CD)

Written before any byte of implementation, from repository inspection at `2ae422d`. The directive's rule: if the
answers are weak, do not build.

Inspected: `mind_universe/decision_mind.py` (M7: unknowns/VOI, assumption register + heatmap, taste memory, dream room,
idea genealogy, synthetic lens, explanation — all DERIVED, none reaching canon); `production_mind.py` decisions
(OPEN / BLOCKED / DECIDED, deadlines, overdue, `decide()` only through the Authority read adapter);
`queries.executive_briefing` + `briefing.html` (story counts, contradictions, dramatic irony, continuity risks,
connections — **no decision-layer content**); the completion-matrix notes for CA/CB/CD.

## CB — not-a-decision filter → NOT BUILT: TRUE STOP CONDITION (§029.3)

| §007 question | Answer |
|---|---|
| New question MIND could answer | "Is this operator statement a decision?" |
| Existing question answered better | — |
| Evidence consumed | free operator text |
| Epistemic type produced | a classification of authority |
| **Authority** | **Any answer of "this IS a decision" is an authority act; any rule for what a decision is, is authority architecture.** Today decisions become decisions only through `decide()` with a founder statement verified by the Authority read adapter — deliberately. A filter, even one that only downgrades, defines the boundary of Founder authority in code. |
| Persists | the classification |
| On failure | a non-decision recorded as a decision, or a decision suppressed — both canon-adjacent |
| Proof | cannot be proven internally: the ground truth is the Founder's intent |

Verdict: §029.3 — canon/authority architecture requires a new Founder decision. Recorded as such; not built.

## CD — creative brief generation → NOT BUILT: weak answers

| §007 question | Answer |
|---|---|
| New question | "What should the creative brief say?" |
| Evidence consumed | none that exists as evidence; taste memory is patterns, not a brief |
| Epistemic type | AESTHETIC PROPOSAL / CREATIVE_JUDGMENT (the same class the AA/AC/AH lenses were deferred for) |
| Authority | none — but §013: MIND proposes, does not direct |
| Proof of value | no invariant; with no model it is a template, with a model it is §020 provider territory |

Verdict: weak answers; not built. Stays DEFERRED_BY_ARCHITECTURE.

## CA — Founder briefing engine → BUILD, scoped as a READ-ONLY COMPOSITION

The existing briefing tells a filmmaker what the story engines found. It does not tell the Founder **what is waiting
on them**: which decisions are open or blocked (and overdue), which unknowns are MATERIAL — i.e. would change an open
decision — and which assumptions are load-bearing with what would invalidate them. All of that is already computed
by M6/M7 as DERIVED views; nothing composes it for the person who has to decide.

| §007 question | Answer |
|---|---|
| New question | "What needs my decision, what unknown would change it, what am I assuming?" |
| Existing question answered better | the briefing — it currently omits the decision layer entirely |
| Evidence consumed | `production` decisions (state, deadline, overdue, depends_on); `decision.value_of_information()` (MATERIAL/IMMATERIAL/UNKNOWN with open decisions and earliest deadline); `decision.uncertainty_heatmap()` + assumption register (area, statement, invalidation triggers) |
| Epistemic type | DERIVED_VIEW composition; every item carries the class its engine gave it; nothing new is asserted |
| Authority | none. It lists; it does not decide, accept, filter or prioritise beyond the engines' own ordering |
| Persists | nothing new — derived at view time from stores that already exist |
| On failure | empty engines → empty sections, stated as such ("no open decisions recorded"), never an invented item |
| Proof | every rendered item traces to an engine record (tests assert equality with the engine outputs); negative controls: an IMMATERIAL unknown is not shown as MATERIAL, a DECIDED decision is not shown as open, an empty register shows the empty statement; mutants: section removed, MATERIAL relabelled, overdue hidden |

Boundaries kept: no orchestration authority (§017), no majority vote (§018), no model (§020), §4 untouched (§027).
This is the smallest coherent delta that makes the decision layer visible to the person it exists for.
