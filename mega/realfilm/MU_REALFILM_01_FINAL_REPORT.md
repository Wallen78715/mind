# MU-REALFILM-01 — FINAL REPORT

**Real screenplay ingestion, cinematic intelligence & whole-mind proving ground**

---

## STATUS

**COMPLETE — DIAGNOSTIC ONLY. NO REPAIR PERFORMED.**

| | |
|---|---|
| Programme branch | `mu-realfilm-01` · 4 commits · worktree clean |
| Specimen under test | `2c1acbc0fab6ceec4c081864147f6441fd7ae40f` (MU-FINAL-01, frozen) |
| **Product files modified** | **0** — the specimen was read, never written |
| Directive | `MU-REALFILM-01-DIRECTIVE.txt` · sha256 `4ed7146451a167c6…` |
| Screenplay | `missing_roar_RAW.fountain` · 12,557 bytes · sha256 `54e4c071224ffa83…` |

---

## SCREENPLAY ARTIFACT

*CAPTAIN COMMANDER: MYSTERY AGENCY — The Case of the Missing Roar.* Complete short draft, ~10–12 minutes,
11 scenes, 106 dialogue units.

**Rights:** Founder-authorized original, created for Lion Brand Studios / Ebrahim for this experiment.
**Visibility:** local project, internal team, this evidence package only.

**Scope limitation, preserved deliberately:** this is real authored material rather than a builder fixture —
a genuine step up from MU-FINAL-01's synthetic corpus — **but it was authored inside this conversation.** It
is not independent third-party evidence and cannot show that MIND generalises to screenplays written without
knowledge of MIND.

**§8 input transform, declared:** the screenplay arrived as conversation text, not a file. Transcription to
disk is therefore a transform. Structure, `(CONT'D)`, `(V.O.)`, em- and en-dashes preserved; **typographic
apostrophes may have become ASCII**, and this cannot be byte-verified because no original file exists to
compare against.

---

## INGESTION

**Succeeded completely.** 11/11 scene headings, 106 dialogue units, 16 entities, **0 errors, 0.258 s** through
the product path a filmmaker actually uses. Parse coverage included two `CONTINUOUS` headings, a duplicate
heading pair, 11 `(CONT'D)`, 1 `(V.O.)` and a 6-line title block — several of which the baseline census had
marked *never tested*.

---

## THE CENTRAL DIAGNOSIS

**MIND's cinematic reasoning was strongest wherever inputs were correctly represented.**

**The primary failure was representational, not inferential:** characterhood is defined as *dialogue-cue
presence*. One assumption, and it was wrong for this film — whose entire premise is a protagonist who has
lost his voice.

That single definition:

* **deleted the silent protagonist** — "Captain Commander" appears 39 times in action and 0 times as a cue, so
  he has no entity at all;
* **admitted signage as a character** — the clubhouse sign became a speaker with 2 lines;
* **polluted knowledge, secrets, irony and the briefing** — half the dramatic irony is reported against a sign,
  a table and a phantom, and the secret *"who took the roar"* lists furniture as being in the dark while
  omitting the victim entirely;
* **made the central proposition unexpressible** — *"Nova took Captain Commander's roar"* had to be reframed
  object-centrically, which says something subtly different from the film;
* **caused speaker-change blindness** — moving the confession *"I borrowed it"* from Nova to Milo produced
  byte-identical output.

Every downstream engine behaved impeccably. They reasoned about the wrong cast.

---

## THE POSITIVE REAL-MATERIAL EVIDENCE

These held on real authored material and should not be discounted:

* **Ingestion succeeded** — no crash, no swallowed failure, 17/17 workstation surfaces returned 200.
* **Unknowns stayed honest** — coverage `UNKNOWN` for 11 scenes; truth ceiling `UNKNOWN`; every empty stage
  reported empty rather than inventing content.
* **Setup/payoff worked** — the silver feather `PAID_OFF`; the moonberry pie `POSSIBLY_UNRESOLVED`.
* **The sequel hook was not falsely called an error** — MIND said *possibly* unresolved, which is exactly right
  for a deliberate cliffhanger.
* **Heading/anchor contradiction was caught** — MIND detected that my sequential anchors conflicted with two
  `CONTINUOUS` headings and refused both to accept my anchors and to rewrite the headings. **It caught the
  builder.**
* **Draft carry-forward detected a deleted setup correctly** — `10 CARRIED / 1 NEEDS_REVIEW`, element flagged
  untrustworthy, delta naming it exactly: `RESTS_ON_CHANGED_SCENE, S3, "the silver feather (setup)"`.
* **No invention occurred anywhere** — the property held without exception across every stage and every
  mutation.

---

## CAPABILITIES EXERCISED / NOT EXERCISED

**Correct (9):** ingestion · scene extraction · chronology/clock · audience knowledge · setup/payoff ·
camera coverage (honest UNKNOWN) · self-knowledge · workstation surfaces · draft carry-forward.

**Polluted by upstream ingestion error (5):** character extraction · character knowledge · secrets ·
dramatic irony · executive briefing.

**Honestly empty (4):** continuity · editorial/rhythm · sound/music · counterfactuals.

**Not reached (2):** causality · staging/geography.

Notably, the screenplay **states its causal chain aloud** — *no roar → no Lantern Birds → no school bells →
no breakfast song* — and none of it reached the causal engine (0 events, 0 links). The film is likewise built
on sound (`SQUEAK`, `ROAR`, `ACHOO`, `CLINK`) and 0 cues were reachable.

---

## FINDINGS BY CLASS

12 findings. `REPRESENTATION_GAP` 3 · `PARSER_LIMITATION` 1 · `SOURCE_AMBIGUITY` 1 · `REASONING_DEFECT` 1 ·
`UNSUPPORTED_CAPABILITY` 1 · `SUCCESS` 2 · `NOT_A_DEFECT` 1 · residual workflow/visibility 2.

**None repaired.** RF-F1 … RF-F12 recorded, reproduced and classified.

---

## MUTATION CAMPAIGN

10 cinematic mutations: **4 DETECTED_CORRECTLY · 3 AMBIGUOUS · 1 MISSED · 1 DETECTED_WRONGLY · 1 harness
defect not re-run.**

**Two were my own harness defects, declared rather than hidden.** RFM-02 was neutralised by my adaptive
anchoring. RFM-03 bypassed carry-forward by building fresh projects — re-run correctly, **MIND passed
precisely**.

`AMBIGUOUS` in every case means the same thing: MIND handled the malformation without crashing or inventing,
but absorbed it **silently**. A corrupted heading lost a scene; a malformed cue lost a dialogue line; a
contradictory heading created an empty scene. No unparsed-span report exists, so a filmmaker is never told.

---

## CLAIM MATRIX SUMMARY

**6 proven for this artifact · 5 refuted · 1 not reached.**

Refuted: correct cast · trustworthy irony · can express the film's central proposition · notices a speaker
change · makes unparsed material visible.

---

## WHAT MAY NOW BE TRUTHFULLY CLAIMED

> MIND successfully ingested one authorized, Founder-authored Fountain screenplay without error, preserved
> every honest UNKNOWN, produced correct setup/payoff analysis including refusing to call a deliberate sequel
> hook an error, caught a real conflict between scene headings and operator anchors, and correctly detected via
> draft carry-forward that a revision had undermined recorded analysis.

**What may NOT be claimed:** that MIND understands real films · that it extracts a correct cast · that its
dramatic irony is trustworthy · that it generalises beyond this artifact · anything about screenplays authored
independently of this conversation.

---

## RECOMMENDATIONS — none started automatically

1. **`MU-REALFILM-REPAIR-01`** — *recommended, and narrow.* The evidence points at one thing: widen
   characterhood beyond dialogue-cue presence, and make unparsed material visible. Most of the 12 findings
   collapse into those two changes. Resist the temptation to repair the downstream engines; they were not at
   fault.
2. **`MU-REALFILM-02`** — *recommended,* with a screenplay authored **without** knowledge of MIND. That is the
   only way to escape the scope limitation on this run.
3. Causal and sound input paths remain unbuilt. Both were visible in the text and unreachable by the product.

---

## FINAL TRUTH STATEMENT

The frozen specimen met reality and did not break, did not lie, and did not invent. It parsed a real
screenplay flawlessly and then reasoned, faultlessly, about a cast that was missing its lead and included a
signboard.

That is a better outcome than a crash and a worse one than it appears: the machinery is sound, and one
definition near the bottom of the stack was wrong enough to compromise everything above it.

**A truthful failure is success. This is a truthful failure.**
