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
| F+G — Coverage & Sound | camera coverage/necessity, sound as information | 15/15, no defect |
| Craft floor round 2 (adversarial) | motif/rhyme, music clearance boundary, redundancy | 18/18, no defect |
| §027 realistic scale | 100 scenes, 200 lines, interleaved knowledge/secrets/continuity | 6/6 correctness checks pass |

**154/154 rehearsal findings pass. 4 confirmed product defects found and fixed, each under full discipline**
(isolated repro, minimal repair, regression test, mutation coverage, full battery, gate, self-audit, checkpoint
gate, clean-room restore). Full detail: `MIND_REHEARSAL_02_FINDINGS.json`. Per-film status matrix:
`MIND_REHEARSAL_02_SCENARIO_MATRIX.json`.

This completes every scenario letter from the original directive (A/B/C/D/E/F/G/H/I) plus §027's scale test.
**Now addressed since the last version of this report:** a systematic method-level disconnected-machinery
census (§035) — 223 public engine methods checked, 223/223 reachable, zero genuine orphans, with an honest
caveat that this proves reachability only, not correctness under real operator sequencing (the class of bug
that produced MU-D31/D32, which this kind of census cannot detect by construction — end-to-end rehearsal
through the real pipeline remains the higher-value signal for that).

**Still not claimed complete:** real-screenplay testing — every result in this entire programme, including
every fixed defect, rests on synthetic fixtures built to exercise known mechanisms; no real screenplay has
ever been supplied or ingested.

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
- Coverage and necessity analysis (Scenarios F+G) work correctly and honestly — SUPPORTED/UNSUPPORTED,
  UNIQUE_VALUE/POSSIBLY_REDUNDANT, every verdict properly labeled CREATIVE_JUDGMENT — but they only answer
  questions the caller already knows how to frame precisely (declared editorial options, declared shot
  intents). A working editor would still need to translate "does this scene cut together" into the platform's
  vocabulary themselves; nothing here yet infers the editorial options a scene implies.
- Sound tracking is real and correctly conservative (nothing inferred until evidence links it), but is
  similarly manual: nothing yet flags "this off-screen sound looks like it might carry information" on its
  own — a human still has to notice the ring and decide to record it.

**The single most consequential finding for a filmmaker specifically:** before this programme, a writer who
asked the platform "does this prop's story make sense" (continuity_report) or "does what she said match what
she knows" (says_vs_knows) would have silently gotten an empty or UNKNOWN answer on virtually EVERY real
screenplay, because both fixed workflows are the only ones the platform's own CLI and README actually
document. That is now fixed and independently re-verified in a third narrative (Scenario B). The craft floor
(camera, editorial, music rights) received two rounds of genuinely adversarial pressure — including a
specifically legal one: five simulated reviewer approvals of a temp music track never came close to promoting
it to CLEARED — and held up cleanly across all 33 checks.

## Answering §051's final question, honestly, with what exists today

**If a serious screenwriter handed Mind a screenplay tomorrow:** it would correctly ingest it (Fountain or
FDX), correctly separate screen order from story time once anchored, correctly track who knows what and when
without ever inventing knowledge a character has no path to, correctly track prop/costume/injury continuity
across the whole draft, correctly distinguish a real causal claim from mere scene adjacency, correctly resist
a hostile note embedded in the script trying to talk its way into canon, HZ, or the Captain namespace, and —
if the caller does the work of declaring intended shots and editorial options — correctly tell them whether
their coverage plan is actually supported by what was shot, without ever dressing up an opinion as fact. It
would NOT yet infer any of that framing on its own: nobody has yet exercised whether it can go from a raw
scene to "here is what coverage this probably needs," only whether it can grade coverage against a plan a
human already stated.

**The three highest-value things still preventing this from being a genuinely powerful cinematic intelligence
product**, in the order this rehearsal programme actually surfaced them:
1. **No real screenplay has ever been run through any of this.** Every result above, including every fixed
   defect and every craft-floor pass, is proven only against synthetic fixtures built specifically to exercise
   a known mechanism. A real draft, with real writer messiness, is a different and harder test the platform
   has never faced.
2. **Setup/payoff, coverage planning, and likely other "obviously useful" filmmaker questions require manual
   composition or manual framing today.** The underlying pieces are now confirmed correct under real pressure
   (continuity, sound, coverage, motif detection, and music rights all held across two rounds), but there is
   no single, documented, operator-facing question a writer can ask and get a composed, self-framing answer
   directly.
3. **Every result in this programme, including the realistic-scale test, is still a synthetic fixture built to
   exercise a known mechanism, never a real screenplay.** The 100-scene rehearsal proved the machinery doesn't
   fall over or silently misbehave at scale — including re-confirming MU-D29 and MU-D32's fixes hold well
   beyond their original small repros — but it was still generated deterministically to hit specific checks,
   not written the messy way a real writer works. That is the one test class this entire programme has never
   attempted.

## The operator-surface boundary — a precise finding, not previously stated this clearly

Every capability this whole rehearsal programme demonstrated — knowledge and belief tracking, secrets and
reveals, causal links, continuity attributes, motive and agency, camera coverage, sound, music clearance —
was reached by constructing a `MindPlatform` object in Python and calling its engine attributes
(`P.knowledge`, `P.causality`, `P.character`, `P.camera`, `P.editorial`, `P.production`, and five more)
directly. **None of it is reachable through the `mu` command-line tool, and none of it is on
`MindPlatform`'s own façade.**

The façade discloses 11 operations (`version, surface, doctor, validate, ingest, source, anchor, report,
resolve, register_ingestor, to_json`) and honestly lists all 18 engines it wires together in `surface()`'s
own output — nothing is hidden. But disclosing an engine's name is not the same as making it operable: none
of the 18 engines' own methods are wrapped by the façade or exposed as CLI flags. A curious operator running
`mu surface` would correctly learn that a `causality` engine exists; they would learn nothing about `link()`,
`detect_contradictions()`, or how to call either, without reading `mind_universe/causality.py` directly.

This is very likely intentional, not an oversight — the façade's own docstring frames it as deliberately
"small" and "versioned," which is a defensible safety posture: `ingest`/`anchor`/`report`/`resolve` are the
provenance-and-evidence-critical operations, and keeping the reviewable surface narrow limits what an
un-reviewed caller can do. But the practical consequence, stated plainly for whoever makes the next product
decision here: **today, getting any of this program's real value requires a developer writing Python against
the engines directly. A screenwriter or continuity supervisor with no engineering background could not reach
any of it through the tool as currently exposed** — not `mu`, not the README's five-command flow, nothing.
Whether to grow the façade/CLI to cover more of this, and how much, is a scope decision outside a rehearsal
programme's remit; this finding exists so that decision can be made with the actual boundary stated exactly,
not assumed.

## Truth ceiling (unchanged)

SANDBOX_LOCAL · BUILDER_VERIFIED · NOT INDEPENDENTLY AUDITED · NOT PRODUCTION/RELEASE READY · HZ NOT CONNECTED ·
CAPTAIN NAMESPACE WRITE FORBIDDEN (re-proven, fingerprint-checked, in every rehearsal scenario) · NO REAL
SCREENPLAY EVER INGESTED, ONLY TEST FIXTURES · NO MODEL PROVIDER CONFIGURED · NO AGI CLAIM. This rehearsal
programme adds evidence; it does not raise the ceiling.
