# MIND — EXTERNAL FRONTIER

**Candidate:** `mu-final-01` · Platform API 1.3.0 · battery 1339 · 435 mutants · live proof 34/34

This document exists to draw one line: **what MIND can still improve by itself, and what now requires
something outside MIND.** Everything below is on the far side of that line. None of it can be honestly closed
by the builder, and simulating any of it to keep building would be worse than stopping.

---

## 1. REAL SCREENPLAY REQUIRED

**What is blocked:** every claim about MIND's behaviour on a real feature screenplay.

**Why the builder cannot close it.** MIND has never ingested a real screenplay. Every fixture is synthetic and
written by the builder — which means every fixture shares the builder's assumptions about what a screenplay
looks like. Writing another synthetic film does not reduce that; it re-confirms it. Two synthetic films have
been built deliberately to fight this (a narrative fixture and an adversarial one with nonlinear chronology,
byte-identical scenes and a structural revision), and the adversarial one **did** find a real defect. That is
the ceiling of what synthetic material can prove.

**What would close it:** one authorised feature screenplay, ingested with its first-pass output preserved
before any repair (§057), then classified: what MIND already handled, what it got wrong, what it could not
see at all.

**Next:** `MU-REALFILM-01`. Intake procedure is written (`MIND_FINAL_01_REALFILM_INTAKE.md`). Do not tune
anything before the first pass is captured.

---

## 2. REAL MODEL PROVIDER REQUIRED

**What is blocked:** natural-language questions beyond the 14 deterministic intents, and — more importantly —
automatic claim extraction, which is what would make dialogue-integrity analysis fast across a whole feature
instead of tagged by hand.

**Why the builder cannot close it.** Fabricating a provider would break the standing no-fake-AI law, and a
mock provider proves only that the contract holds against a mock. MIND's side is complete: the contract, the
loader, the conformance probe, the refusal paths and the governance mutants all exist and are tested, including
against hostile mock providers that try to author facts.

**Important correction to an earlier statement.** An earlier analysis said a provider was required to unlock
dialogue integrity. That was wrong, and was corrected: `MU-CLAIM-01` made claim tagging reachable by hand, so
the capability **works today**. A provider would make it fast, not possible. Nothing is blocked on it.

**What would close it:** an adapter for a real provider, set via `MIND_MODEL_PROVIDER`, plus a decision about
which provider and what data may leave the machine.

**Next:** `MU-MODEL-02`, only if still justified after real-film use.

---

## 3. HOLLYWOOD ZERO REQUIRED

**What is blocked:** any claim of HZ integration.

**Why the builder cannot close it.** There is no HZ service to connect to. Contract validation is not
connection, and building a fake HZ and calling the result an integration would be dishonest. MIND's side is a
read-only adapter contract that **refuses** any adapter exposing write, mutate or execute.

**What would close it:** a real HZ service and separate authorisation.

**Status: NOT_CONNECTED, and correctly so.**

---

## 4. REAL FILMMAKER REQUIRED

**What is blocked:** every claim about whether MIND is *useful*.

**Why the builder cannot close it.** The builder can prove MIND is correct, consistent, honest about its
limits and hard to fool. None of that is the same as a filmmaker finding it worth opening twice. Usefulness is
a judgment only a practitioner can make, and the builder is the worst possible judge of it.

**What would close it:** a filmmaker using MIND on their own material, unassisted, and saying what they
actually reached for and what they ignored.

---

## 5. INDEPENDENT AUDITOR REQUIRED

**What is blocked:** the word "audited".

**Why the builder cannot close it.** By rule and by logic: builder testing is not independent review, however
thorough. This programme has repeatedly found defects in its own prior work — a 10x performance defect, a
cross-site canon write, a 500-ing briefing, an inflated truth ceiling, a denial of service, two surfaces
publishing conclusions MIND itself knew were untrustworthy — which is evidence the method works, and equally
evidence that a builder's self-review keeps finding things it previously missed.

**What would close it:** an independent technical reviewer working from the assurance package, told what was
tested and *not* told what to conclude.

---

## 6. SECURITY SPECIALIST REQUIRED

**What is blocked:** the words "secure" and "security certified".

**Why the builder cannot close it.** The builder has attacked MIND repeatedly and found real defects (a
demonstrated cross-site canon write, a demonstrated denial of service). That raises confidence; it does not
constitute certification, and the absence of further findings by the same attacker is weak evidence.

**What would close it:** a specialist review of the local service boundary, the storage layer, the adapter
loading path and the ingestion parsers.

---

## 7. LEGAL / PRIVACY REVIEW REQUIRED

**What is blocked:** any claim about clearance, licensing or privacy compliance.

**Why the builder cannot close it.** MIND models clearance state (TEMP / CLEARED / UNKNOWN) and refuses to
infer it — but modelling clearance is not clearing anything. Screenplay IP is the most sensitive asset MIND
touches, and what a future adapter could expose is a legal question, not an engineering one.

**What would close it:** a review of data residency, the adapter boundary, and what leaves the machine.

---

## 8. PRODUCTION ENVIRONMENT REQUIRED

**What is blocked:** "production ready".

**Why the builder cannot close it.** MIND runs locally, loopback-bound, single-user, with a durable local
store. It has never run anywhere else, and no scalability claim is made. The measured performance figures
describe one container.

---

## 9. FOUNDER DECISION REQUIRED

| decision | builder's recommendation |
|---|---|
| Connect a model provider | Optional. Not blocking; would speed up claim tagging. |
| Authorise `MU-REALFILM-01` | **Recommended next.** It is the largest remaining unknown. |
| The ingest-persistence tradeoff | **Recommend keeping the current architecture.** See `MIND_FINAL_01_STORAGE_DECISION.md`: the durability guarantee is measured and load-bearing; the quadratic cost is bounded at the product boundary and irrelevant at feature scale. |
| Commission independent assurance | Recommended before any external claim is made. |
| Lion Land | Out of scope, and should stay out until MIND has met a real screenplay. |

---

## What is NOT on this frontier

These were once here and have been closed internally, so they should not be re-raised as external blockers:

* filmmaker-reachability of the engines — closed (dark-intelligence sweep, input paths, surfaces)
* dialogue-integrity analysis — closed by hand-tagging; no provider needed
* cross-surface consistency after retraction — closed, with two real defects fixed
* counterfactual and draft isolation — proved
* adapter plug-and-play — built and validated
