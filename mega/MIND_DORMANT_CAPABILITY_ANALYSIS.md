# MIND — WHAT IS BUILT BUT DORMANT

A capability-vs-reachability analysis, derived by running the system at candidate `c5006db`.

> **CORRECTION (issued after this analysis was first written).** The original figure published here was 160.
> It was **overstated**. The scan looked only at surface files, so any engine method reached *indirectly* —
> for example through `platform.report("clock")` dispatch — was wrongly counted as unreachable. Following one
> level of indirection gives the accurate figure: **152 genuinely unreachable, of 238**. Eight were reachable
> all along, including `cross_checks.heading_clock_consistency`, for which I nearly built a duplicate surface
> before checking. The headline finding below is unaffected: dialogue integrity was verified dormant by
> running it, not inferred from a count.

**Headline: MIND can reason about substantially more than the product currently lets a filmmaker enter or
see — and the gap is not missing code.** Of 238 public engine methods, **152 are never reachable from any
product surface, directly or through platform dispatch.** That number alone would be misleading, so it is broken down honestly below.

---

## The split

| category | count | what it means |
|---|---|---|
| **INPUT** — records or mutates | ~63 | needs a data-entry surface that does not exist |
| **READ** — computes only | ~89 | could be displayed today *if its inputs existed* |
| reached by the product | 86 | 79 directly, 7 through platform dispatch |

The workstation ingests a screenplay and displays derived analysis. It has no general data-entry surface, so
engines that depend on a human *telling MIND things* (a character's motivation, a shot's intent, a blocking
move, a production friction) can only ever hold what a screenplay itself provides. That is a product-scope
fact, not a defect — but it is worth stating plainly rather than leaving the capability matrix to imply
everything is live.

---

## The finding that matters: dialogue integrity is complete and dormant

MIND can already distinguish, for any line of dialogue:

| speaker's state | verdict MIND gives |
|---|---|
| knows what they claim | `CONSISTENT` |
| holds a false belief and says it | **`SINCERE_BUT_FALSE`** — wrong, not dishonest |
| does not hold what they assert | **`POSSIBLE_LIE_OR_ERROR`** — flagged, never accused |

Verified on an original screenplay: Mara truthfully says the ledger is in the safe (`CONSISTENT`); Declan
sincerely repeats a falsehood he believes (`SINCERE_BUT_FALSE`); a speaker asserting what they do not hold is
`POSSIBLE_LIE_OR_ERROR` and flagged, with MIND's own note that *"a lie may be intentional; an unsupported claim
may be a missing path."* It surfaces the possibility and leaves the judgement to the filmmaker.

**This is entirely dormant.** `scene_knowledge_audit` iterates `line["claims"]` — the propositions a line
asserts. Ingestion cannot populate that: a Fountain parser reads words, not claims. Nothing links dialogue to
meaning, so the audit checks nothing and the capability never fires.

## UPDATE — it has since been woken (MU-CLAIM-01)

This analysis concluded that a model provider would supply the missing claim linkage. True, but incomplete:
a filmmaker willing to tag claims **by hand had no way to do it either**, because `record_line(claims=...)`
can only tag a line as it is created. `CharacterMind.record_claim()` and a dialogue-integrity surface now
close that, so **the capability works today**. A provider would make it fast across a feature rather than make
it possible. Nothing here is blocked on an external system.

## What unlocks it

Exactly one thing: **claim linkage** — knowing that the line *"She keeps it in the boathouse"* asserts
`LEDGER_LOCATION = BOATHOUSE`. That can come from:

1. **a human tagging claims** — precise, and unbearably slow across a feature; or
2. **a model provider** — reading the prose and *proposing* the claim.

Option 2 fits MIND's existing governance exactly, with no change to any rule. The provider reads prose and
proposes "this line claims X". The deterministic engine then decides the verdict from recorded knowledge
states. **The model reads; MIND judges.** That is the division of labour the provider contract was built for,
and it is already validated by MU-CONNECT-01.

## Why this changes the provider decision

The decision brief costed a model provider as *"natural-language questions beyond the 14 bounded intents."*
That undersold it. Connecting a provider also unlocks:

* **dialogue integrity** — who is lying, who is merely wrong, per scene, across the film;
* **scene knowledge audits** — automatically, rather than only where a human has tagged claims;
* and it feeds the same claim data into character arc, relationship and power analysis, which are built and
  currently sit at `UNKNOWN` for want of observations.

That is a materially larger prize than better question-answering, and it is the strongest concrete argument
for decision 1 in the brief.

## What is NOT claimed

* No provider is connected. This describes what *would* be unlocked, not what works today.
* A provider proposing claims does not gain authority: it proposes, the engine judges, and every existing
  governance mutant still applies.
* The INPUT-gated engines (staging, camera intent, production friction, character observation) are **not**
  unlocked by a provider. They need a human to enter production reality, and no model should invent it.

## Pinned so it cannot rot

`tests/test_narrative_logic_guarantees.py` now holds the dormant capability under test: that the audit finds
nothing without claim linkage, and that with it, each of the three verdicts is produced correctly — including
that a sincerely-wrong character is **not** called a liar, and that a flag is analysis rather than an accusation.
