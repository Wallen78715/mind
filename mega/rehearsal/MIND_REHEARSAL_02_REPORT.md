# MU-REHEARSAL-02 — THE CINEMATIC INTELLIGENCE PRESSURE LAB

Status: IN PROGRESS, substantial and genuine. Builder: Fable. Branch `forge/mind-rehearsal-02`.
Latest bound checkpoint: `57acaaa` (tag `mind-rehearsal-02d32-candidate`), chained back through every
earlier checkpoint to the full 349/349 closure campaign on `332f096`. All ten synthetic rehearsal films are
test fixtures, clearly not Founder IP, built for this programme only.

This report is evidence, not architecture optimism. Where nothing was found, that is stated as
SURVIVED_TESTED_ATTACKS, not "proven safe." Where something was found, it is named, reproduced, fixed, and
proven fixed. Where something was not yet tested, that is stated plainly rather than implied.

## What was actually run

| Film | Domain | Result |
|---|---|---|
| A — The Secret Film | knowledge, belief, secret, reveal, no-telepathy | 14/14, found+fixed **MU-D29** |
| B — The Object Film | setup/payoff, continuity, causality, audience | 10/10, no defect |
| C — The Broken Timeline Film | two clocks, heading-vs-anchor consistency | 11/11, no defect |
| D+E+H — The Two Fires (causal reasoning) | false cause, contradiction, counterfactual | 15/15 + 16/16 (two independent runs), found+fixed **MU-D30**, no defect in either |
| I — The Character Film | says/knows/motive/agency as separate tracks | 14/14, found+fixed **MU-D31** |
| Parity + Hostile + Connection | Fountain↔FDX equivalence, hostile content, bridge/HZ validators | 35/35, no defect |
| Systematic sweep after MU-D31 | codebase-wide pattern search | found+fixed **MU-D32** |

**115/115 rehearsal findings pass. 4 confirmed product defects found and fixed, each under full discipline**
(isolated repro, minimal repair, regression test, mutation coverage, full battery, gate, self-audit, checkpoint
gate, clean-room restore). Full detail: `MIND_REHEARSAL_02_FINDINGS.json`. Per-film status matrix:
`MIND_REHEARSAL_02_SCENARIO_MATRIX.json`.

**Not yet run:** F (Coverage/camera-staging-editorial creative judgment), G (Sound), the realistic-scale
(90–120 scene) synthetic screenplay, a full formal disconnected-machinery census across every engine (one
targeted sweep was done and it found MU-D32; a complete one has not).

## The one real shape all four defects share

MU-D29, D31, and D32 are not three unrelated bugs plus one coincidence — D31 and D32 are literally the same
defect in two engines, and D29 is a close cousin: **code that works correctly when a test constructs state
directly with everything already known, but breaks when driven through the only path a real operator actually
uses** (ingest a screenplay, THEN anchor story time — always in that order, never the reverse). Every existing
unit test that predates this programme built its fixtures the first way. None of the four defects would have
been caught by adding more tests in that same style; each needed either an adversarial timing attack (D29) or
literally replaying the real ingest→anchor sequence instead of the shortcut (D31, D32). This is exactly the
class of "shallow composition" gap the programme was designed to surface, and precisely why end-to-end
rehearsal through the real pipeline is worth more than another isolated unit test.

MU-D30 is a different shape: a measurement tool (the evidence-integrity sweep) that couldn't distinguish its
own object's two different kinds of "evidence" field — source citations versus internal record cross-
references — and so manufactured a false positive on every real finding the causality engine ever produced.

## Filmmaker value review — QUALITATIVE, NOT MACHINE FACT

Based only on what has actually been driven end-to-end so far, not on architecture documents:

**What would genuinely save a screenwriter or continuity supervisor time today:**
- A real "who knew what when" check across a full draft — this now demonstrably works, including the sharp
  edge cases (simultaneous learning, a character's *different* wrong belief not bleeding into a query about
  the true fact) that a human continuity pass tends to miss precisely because they're subtle.
- Attribute continuity (prop location, costume, injury) across a script, now that MU-D32 is fixed — a writer
  could genuinely ask "does this object's journey make sense" and get a real, evidenced answer instead of
  silence.
- The Fountain/FDX parity result means a writer's existing FDX drafts are not a second-class citizen: the same
  analysis applies regardless of which tool they wrote in.

**What is impressive internally but not yet useful to a filmmaker:**
- Setup/payoff detection genuinely works, but only by manually composing three separate calls (continuity +
  causality + audience state) — there is no single "was this a real setup" question a writer could ask today
  without knowing the internals. That composition gap is real work, not creative interpretation.
- Everything under Layer III (staging quality, coverage, editorial rhythm, sound-as-information) remains
  entirely unpressure-tested by this programme. Until Scenarios F and G run, no honest claim can be made about
  whether the cinematic-craft side of the platform is production-shaped or still shallow.

**The single most consequential finding for a filmmaker specifically:** before this programme, a writer who
asked the platform "does this prop's story make sense" (continuity_report) or "does what she said match what
she knows" (says_vs_knows) would have silently gotten an empty or UNKNOWN answer on virtually EVERY real
screenplay, because both fixed workflows are the only ones the platform's own CLI and README actually
document. That is now fixed and independently re-verified in a third narrative (Scenario B).

## Answering §051's final question, honestly, with what exists today

**If a serious screenwriter handed Mind a screenplay tomorrow:** it would correctly ingest it (Fountain or
FDX), correctly separate screen order from story time once anchored, correctly track who knows what and when
without ever inventing knowledge a character has no path to, correctly track prop/costume/injury continuity
across the whole draft, correctly distinguish a real causal claim from mere scene adjacency, and correctly
resist a hostile note embedded in the script trying to talk its way into canon, HZ, or the Captain namespace.
It would NOT yet tell the writer anything about whether a scene is well-covered, whether an edit's rhythm
works, or whether sound is carrying information the way the writer intends — those floors are unexercised.

**The three highest-value things still preventing this from being a genuinely powerful cinematic intelligence
product**, in the order this rehearsal programme actually surfaced them:
1. **The cinematic-craft floor (camera, staging, editorial, sound) is completely unpressure-tested.** Given
   how much was wrong in the narrative/continuity floor before this programme touched it, an untested craft
   floor should not be assumed sound merely because its code exists and has unit tests written the "direct
   API" way — that is exactly the blind spot that hid MU-D31 and MU-D32.
2. **No real screenplay has ever been run through any of this.** Every result above, including every fixed
   defect, is proven only against synthetic fixtures built specifically to exercise a known mechanism. A real
   draft, with real writer messiness, is a different and harder test the platform has never faced.
3. **Setup/payoff, and likely other "obviously useful" filmmaker questions, require manual composition of
   several low-level calls today.** The underlying pieces are correct (now that D32 is fixed), but there is no
   single, documented, operator-facing question a writer can ask and get the composed answer directly.

## Truth ceiling (unchanged)

SANDBOX_LOCAL · BUILDER_VERIFIED · NOT INDEPENDENTLY AUDITED · NOT PRODUCTION/RELEASE READY · HZ NOT CONNECTED ·
CAPTAIN NAMESPACE WRITE FORBIDDEN (re-proven, fingerprint-checked, in every rehearsal scenario) · NO REAL
SCREENPLAY EVER INGESTED, ONLY TEST FIXTURES · NO MODEL PROVIDER CONFIGURED · NO AGI CLAIM. This rehearsal
programme adds evidence; it does not raise the ceiling.
