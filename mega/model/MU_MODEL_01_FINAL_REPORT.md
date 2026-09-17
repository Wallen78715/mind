# MU-MODEL-01 — FINAL REPORT

**The governed natural-language layer for MIND.**

Builder: Claude (repository fact authority). Branch `mu-model-01`, three frozen candidates:
`mu-model-01-candidate` (`0c3afbb`) → `mu-model-02-candidate` (`64fe750`) → `mu-model-03-candidate` (`61aa914`),
each chained to the previous by a checkpoint gate. Base: `mu-workstation-11-candidate` (`21d4ba1`).

## Why this programme existed

The machine-grounded reconnaissance found every deterministic reasoning surface built and proven, but one thing
a human still could not do: **ask MIND a question in their own words and read an answer they could trust.**
The workstation's read-only query layer had been deliberately designed to make that additive.

## What was built (three steps)

**Step 1 — the governed seam.** A provider-neutral model contract plus a deterministic NL→structured-query
interpreter. A `ModelProvider` may only *route* a question to one of the engine's real queries; it can never
author an answer. `NullProvider` is the default and the layer is fully useful with no model at all.

**Step 2 — explanation, gaps, and a usable surface.** `explain()` turns any answer into "how MIND reached
this," grounded in the engine's own WHY chain, and never fabricates a chain — where the engine has no
acquisition it says so. Honest knowledge-gaps ("what doesn't X know") report absence without asserting the
hidden fact. A real CLI (`python3 -m mind_language.cli --demo "…" --why`) makes it usable today.

**Step 3 — the safe phrasing seam.** The one piece Step 1 deferred. A provider may influence phrasing only by
*selecting among deterministic, pre-validated styles MIND owns*. No provider-authored text ever reaches the
user, so fact-injection and epistemic-label-dropping are impossible **by construction**, not by trust.

## The governance model, in one line

> **The model may choose which real question to ask, and how MIND's own words are arranged. It may never
> decide what is true.**

Every fact comes from the deterministic engine. `model_involved_in_facts` is `False` in every answer this
programme can produce, and that flag is itself mutation-guarded.

## Evidence (machine-derived at the final candidate)

- **Battery 1154/1154**, gate ×3 identical digests per candidate.
- **32 tests** in the NL suite; **9 language mutants, all KILLED** across the three campaigns.
- The mutants attack the governance directly: fabricating an answer for an unrecognized question; falsifying
  model-involvement provenance; upgrading an epistemic class to KNOWS; backward knowledge leak through NL;
  reporting a known fact as a gap; hiding the model-involvement statement; fabricating an evidence chain;
  accepting an unvalidated provider style key; letting phrasing selection flip the model-in-facts flag.
- Proven against **malicious mock providers** that try to inject "alex is the killer" via routing params, a
  false rephrase, and an invalid style key — none reaches the user.
- Self-audit PASS, checkpoint gate PASS, clean-room restore (fresh install + battery + CLI/phrasing) per
  candidate. All frozen candidates verified untouched throughout.

## Honest limitations

- **No provider is connected.** `MODEL_NOT_CONFIGURED` is the real, preserved state. The routing and phrasing
  seams are proven with mock providers only — a real provider has never been exercised.
- The deterministic interpreter covers **11 bounded intents**; it is keyword/pattern-based, not general
  language understanding. Unrecognized questions fail honestly rather than degrading.
- Phrasing styles exist for one intent (character knowledge) as the reference pattern; other intents use their
  single deterministic renderer.
- Builder-verified only. **Not independently audited.**

## What remains on the model axis

Exactly one thing: **connecting an actual authorized real provider**, gated on (a) a real provider being
available and (b) a Founder decision on provider-neutrality. Fabricating one would violate the standing law
against fake AI, so it was not done. Everything needed to plug one in — contract, validation, provenance,
governance tests, mutants — is built and frozen.

## Truth ceiling (unchanged)

INTELLIGENCE ENGINE CANDIDATE · INTERNALLY TESTED · SYNTHETICALLY REHEARSED · NOT EXTERNALLY VALIDATED ·
NOT INDEPENDENTLY AUDITED · NO MODEL CONNECTED · NO EXTERNAL SYSTEM CONNECTED · NO REAL SCREENPLAY INGESTED ·
NO AGI CLAIM.

**MIND stays MIND. Independent by default; connected by contract; evidence over claims.**
