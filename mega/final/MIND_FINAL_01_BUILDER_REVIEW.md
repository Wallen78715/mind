# MIND — QUALITATIVE BUILDER REVIEW AND SKEPTIC PASS

**This is builder self-assessment, not external validation.** Its value is candour, not authority.

---

## §086 — Candid review

### What is MIND unusually good at?

**Refusing to say more than it can support.** This is the deepest thing in the system and it is not
cosmetic — it is enforced in the engine, not in the copy. `acquire()` refuses a knowledge state with no named
source. `impossible()` reasons only over formal domains. Coverage has three states and two of them are
UNKNOWN. The scorecard has no single number *by design*, because one number would hide which dimension is
failing. Roughly 435 mutants exist mostly to make dishonesty fail a test.

**Knowledge modelling.** The character/audience/world separation with story-time reasoning is the most
complete part of the system, and it survived every attack: 9,900 queries with zero backward leaks, nonlinear
chronology, retraction, and a careful modeller (me) making four separate mistakes that the engine caught.

**Explaining itself.** Every conclusion has a WHY path to a real derivation, not a generated justification.

### What remains awkward?

**Entering anything that is not the screenplay.** Frictions, requirements, clearance, observations and claims
all now have input paths, but they are forms with typed predicates and values. A filmmaker writes prose; MIND
wants `LEDGER_LOCATION = BOATHOUSE`. That gap is real and no amount of polish inside this repository closes it
— it is exactly what a model provider would soften.

**The demo is the only easy start.** Importing your own screenplay and getting to anything interesting still
requires anchoring scenes and entering analysis by hand.

### Which capability is deepest? Which surface is shallowest?

Deepest: knowledge/belief/audience. Shallowest: **staging and camera** — the engines are rich (blocking,
geography, motif, shot grammar) and almost nothing is reachable, because all of it needs data entry nobody
would plausibly do by hand.

### What still requires Python?

Nothing for the core journey. The remaining Python-only paths are the deliberately internal ones: Layer III
frontier lab, exploratory decision-mind, and the meta-mind assurance machinery.

### What existing engine remains most underused?

`decision_mind`. It models ideas, assumptions, taste and value-of-information, and the product surfaces only
decisions-as-proposals.

### What product behaviour is most fragile?

**Scene identity across revisions.** It is content-based because scene refs are reused positionally, and the
adversarial film proved the danger is real: a removed scene repointed a ref and a desk kept showing the old
analysis. That is fixed and guarded, but this is the area where I would expect the next real-film defect.

### What would a real filmmaker likely test first?

"Import my script and tell me something I didn't know." MIND's honest answer today is largely *"anchor your
scenes and tell me what you already know, and I will keep it consistent."* That is genuinely valuable for a
long-running project and genuinely underwhelming in the first five minutes.

### What could embarrass MIND in first real-film use?

1. **Ingestion surprises.** Real screenplays contain dual dialogue, intercuts, `(CONT'D)`, montages, numbered
   scenes and hand-edited headings. Two synthetic fixtures cannot cover that distribution.
2. **The empty-project experience.** A fresh import produces UNKNOWN nearly everywhere, which is *correct* and
   could easily read as *broken*.
3. **Entity resolution.** Two characters with similar names, or a name that changes mid-script.
4. **Silence about what it cannot see.** MIND says nothing about theme, tone, structure or whether the script
   is any good — correctly, but a filmmaker may expect otherwise.

### What should NOT be built next?

* Another engine. There are 18 and roughly half are input-starved.
* Another dashboard.
* Scheduling, budgeting or call sheets — explicitly forbidden and rightly so.
* A fake provider or a fake HZ.
* Prettification refactors of stable architecture.

---

## §087 — Skeptic pass: what would make each impressive claim false?

| claim | what would falsify it | attempted? | result |
|---|---|---|---|
| "No backward knowledge leak" | a state reading KNOWS before its acquisition time | yes, 9,900 queries + positive controls | held |
| "Counterfactuals never touch canon" | any canon byte changing after a what-if | yes, fingerprinted | held |
| "No surface serves stale conclusions" | a cached or recorded-state answer surviving a canon change | yes, incl. a genuine read-write cache mutant | held (2 defects found and fixed first) |
| "Repetition is not a setup" | a repeated line appearing as a setup | yes, adversarial film | held |
| "Operator input is distinguishable" | operator provenance reading as screenplay | yes, mutant | held |
| "Captain write is impossible" | any configuration granting it | yes, env + adapter attack | held |
| "Ingestion is safe" | a hostile screenplay executing or escaping | yes, XSS/XML/oversize | held; a DoS was found and fixed |
| "MIND is honest about limits" | a surface upgrading an epistemic class | yes, repeatedly | held; 3 defects found and fixed |

**The pattern worth naming:** the attacks that found defects were the ones where I built *new data shapes*
(an adversarial revision, a superseded fact, an oversized import) rather than re-running existing tests. The
attacks that found nothing were mostly re-confirmations.

**What I am least confident about, honestly:** that the synthetic fixtures resemble real screenplays. That is
the single assumption this whole body of evidence rests on, and it is the one thing I cannot test from here.
