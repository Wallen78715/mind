# MU-DRAFT-01 — SCOPING (what it would actually need)

**This is the §070-mandated deliverable ("document precisely what future MU-DRAFT-01 would need"), NOT a start
of the programme.** No product code was written. Everything below was derived by running the current system,
not by reading the fact pack — which turns out to describe this area inaccurately.

Derived at candidate `d476c22`.

---

## Finding 1 — MU-DRAFT-01 is NOT greenfield. Much of it already works.

The register lists MU-DRAFT-01 as wholly future work. That is **wrong for Fountain**. Verified by live test:

Re-ingesting a *changed* Fountain draft of the same document succeeds and produces a real supersession:

```
draft 1: 3 scenes, version ed1131e41d84
draft 2: 3 scenes, version e7d465f9cb4c
SUPERSESSION RECORD: PRESENT  (from ed1131e41d84 -> e7d465f9cb4c, 3 scenes retired)
draft history: current_version e7d465f9cb4c, 1 prior entry
```

And `FountainIngestor.draft_diff()` already produces a **conservative, non-guessing** scene diff:

```
added:     ['INT. DOCK - DAWN']
removed:   ['INT. GARAGE - NIGHT']
changed:   ['INT. STUDY - NIGHT']      # dialogue differs
unchanged: 1                            # truth: OBSERVATION
```

Already present: `drafts.json` store · `draft_history(source_id)` · `draft_diff(old, new)` · scene retirement ·
version transitions · and the deliberate **MU-D17** design decision that document *identity* is the declared
name while *version* is the content hash ("identity must not be the hash, or a new draft looks like an entirely
different document").

## Finding 2 — the FDX gap is real, and honestly disclosed

```
FDX draft 2 REFUSED: FinalDraftIngestError
"a changed version of finaldraft:letter-fdx is already live; Final Draft draft supersession
 is NOT BUILT (known limitation)"
```

This is the right behaviour today (refuse loudly rather than silently overwrite analysis), but it means the
format most professionals actually use has **no** draft support.

## Finding 3 — the REAL problem is scene identity, not diffing

This is the crux, and it is not what the register implies. Measured: layer real analysis onto draft 1, then
supersede with draft 2.

| | before new draft | after |
|---|---|---|
| anchored scenes (analyst work) | 1 | **0** |
| knowledge acquisitions | 1 | 1 |
| setup/payoff marks | 1 | 1 |

Anchors are **lost** because they are keyed to scenes that got retired. Acquisitions and marks *survive* — but
they still reference retired scene refs, so they are now **orphaned rather than correctly carried forward**.

> **A new draft currently costs the filmmaker their analysis.** That, not diffing, is what MU-DRAFT-01 must
> solve.

---

## What MU-DRAFT-01 would actually need

1. **Stable cross-draft scene identity.** Today `scene_ref` is per-draft. Carrying anything forward requires a
   scene to be recognisable across revisions. `draft_diff` already matches by exact heading; that is a sound
   conservative floor but breaks on renamed headings (`INT. STUDY - NIGHT` → `INT. STUDY - LATE NIGHT`).
   Needs an explicit identity model with evidence, not fuzzy matching.
2. **Carry-forward with epistemic honesty.** For each piece of analysis attached to a matched scene, decide:
   carried / invalidated / needs-review. An UNCHANGED scene can plausibly carry its anchor; a CHANGED scene
   must **not** silently keep knowledge conclusions drawn from dialogue that no longer exists.
3. **Delta reporting across the existing surfaces** — what changed in knowledge, continuity, setup/payoff,
   audience state between drafts. This is genuinely new intelligence, and the highest-value part.
4. **FDX parity** — supersession for Final Draft, matching Fountain.
5. **Draft-aware provenance** — every carried conclusion must record which draft it was drawn from, so a
   filmmaker can see "this was concluded from draft 2 and has not been re-checked against draft 4".

## Epistemic hazards (where this programme could damage MIND)

- **Auto-carrying analysis across a CHANGED scene is MIND guessing.** It would convert a conclusion drawn from
  deleted text into an apparently-current fact. That breaks the discipline the entire system rests on. Carried
  analysis must be labelled, and anything resting on changed text must degrade to *needs-review*, not stay
  green.
- **Heading-match is not scene identity.** Treating a renamed heading as a new scene silently orphans work;
  treating two different scenes with the same heading as one silently merges them. Both must be evidenced
  decisions, never heuristics presented as fact.
- **Draft comparison must not mutate canon.** The existing what-if isolation is the right precedent.

## Recommended shape (if authorised)

Smallest first, in this order — each independently freezable:
1. **Carry-forward for UNCHANGED scenes only** (the safe subset): anchors survive a draft where the scene is
   byte-identical. Immediately removes the "a new draft costs me my work" pain for most of a typical revision.
2. **Explicit needs-review marking** for CHANGED/REMOVED scenes — honest degradation, no guessing.
3. **Draft delta report** over the existing surfaces.
4. **FDX supersession** to reach parity.

Steps 1–2 are modest and high-value. Steps 3–4 are the larger programme.

## Correction owed to the register

`NEXT_GAPS.md` describes MU-DRAFT-01 as entirely future. It should read: **Fountain draft supersession and
conservative diffing already exist and work; what is missing is cross-draft carry-forward of analysis, delta
reporting, and FDX parity.** Corrected in this pass.
