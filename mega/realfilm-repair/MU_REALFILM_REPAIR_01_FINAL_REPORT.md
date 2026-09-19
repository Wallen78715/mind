# MU-REALFILM-REPAIR-01 — FINAL REPORT

**Silent character representation + character introduction repair**

**Status: COMPLETE.** §20 stop condition reached — repair done, evidence package ready.

| | |
|---|---|
| Branch | `mu-realfilm-repair-01` · clean |
| Frozen specimen | `2c1acbc0fab6…` — **not modified by this programme** |
| Protected refs | `0358d58` · `332f096` · `21d4ba1` — unmoved |
| Directive | sha256 `eff826caf45d93cc…` |
| Screenplay | sha256 `54e4c071224ffa83…` (referenced by hash; content stays local) |

---

## 1. What exact definition changed?

**Before:** a character is anything that produces a dialogue cue.

**After:** a character is anything evidenced by **a dialogue cue**, **a line-initial introduction**
(`NAME, description`), or **an appositive introduction** (`description, NAME, action`) — with the evidencing
form recorded on each. Separately, text introduced by **display context** (*a sign / banner / poster / label /
title card reads…*) is classified `DISPLAY_TEXT` and can never be a speaker.

## 2. Which evidence classes now create characterhood?

`DIALOGUE_CUE` · `INTRO_LINE_INITIAL` · `INTRO_APPOSITIVE`

## 3. Which are excluded?

Display text, signage, banners, title cards, button labels — and, deliberately, **bare all-caps in action**.
That naive rule was measured on this 11-scene short to admit **19 phantoms** (`SQUEAK.`, `ROOOAAAR!`,
`ACHOO.`, `MOON TALENT SHOW.`, `TITLE CARD:`, `END.`, and the signboard itself). The discriminator is the
description that follows the name, never the capitals.

## 4. Did Captain Commander return as a character?

**Yes** — with zero dialogue cues, via `INTRO_LINE_INITIAL`, from
`CAPTAIN COMMANDER, a majestic AI lion with kind eyes and a calm royal presence`.

His silence is now represented as *silent/nonverbal*, not as absence: he is in the cast and speaks no lines.

## 5. Did the signboard stop impersonating him?

**Yes.** Both signboard blocks are `DISPLAY_TEXT`. A direct test covers RFM-10's exact attack — a sign reading
precisely `CAPTAIN COMMANDER` produces no speaker of that name.

## 6. Are appositive introductions supported?

**Yes** — `PROFESSOR HOO` and `NOVA` are both recovered from `description, NAME, action`. This mattered: an
earlier draft of this repair detected only the line-initial form and would have missed both. The blind spot
was caught before it shipped and is pinned by its own test.

## 7. Did the repair create phantoms?

**No.** The cast went from 8 wrong entities to 8 correct ones. Six phantom-prevention tests cover signs,
banners, title cards, sound effects, button labels and the signboard/protagonist collision.

## 8. Did unparsed material become visible?

**Partially — and less work was needed than expected.** Suppressed display text is now recorded with a reason
and kept in the scene. But a test of mine revealed that MU-FINAL-01 **already** routed single-line ambiguous
all-caps to the unparsed register with an explicit reason: *"cue or shouted action? not guessed."*

Still unchanged: corrupted headings and malformed cues are absorbed as action silently.

## 9. Which findings were fixed?

**FIXED (5):** RF-F1 signage as character · RF-F2 silent protagonist absent · RF-F6 victim absent from the
secret · RF-F7 central proposition unexpressible · RFM-10 signboard impersonation.

**PARTIALLY_FIXED (3):** RF-F3 and RF-F5 — `COMMAND TABLE` and `LIBRARY SIGN` remain characters because they
*genuinely speak*; this repair separates display text from speech, not persons from speaking devices. RF-F10
unparsed visibility, as above.

**OUT_OF_SCOPE (1):** RF-F8 causal spine — unchanged, 0 events, as §17 anticipated.

**DELEGATED (1):** RFM-04 speaker change — belongs to draft-diff machinery, untouched per §12.

## 10. Were reasoning engines touched?

**No.** Three files changed: the parser, its tests, and the mutation registry. Knowledge, causality, irony,
setup/payoff and the briefing are byte-identical.

## 11. Were frozen specimens untouched?

**Yes.** MU-FINAL-01's tag and product tree are unmodified; all three protected refs unmoved.

## 12. How many tests and mutations prove the repair?

**18 direct tests · 6 mutants, all KILLED, 0 survived.** Battery **1343 → 1361, OK**.

The mutants attack the repair itself: remove the introduction detector · remove the appositive detector ·
ignore display context · admit bare all-caps · hide suppressed text · fail to register introductions.

## 13. Regression against MU-REALFILM-01

**Improvements:** Captain Commander in the cast · signboard out · central proposition records as
`CAPTAIN COMMANDER ROAR_TAKEN_BY NOVA` with no object-centric distortion · the victim appears in the secret
about his own roar · irony noise **3-of-6 → 2-of-11**.

**Non-regressions:** 11 scenes · setup/payoff correct · sequel hook still not called an error · coverage still
honest `UNKNOWN` · all surfaces 200 · **no invention**. Dialogue 106 → 104, because the two signboard lines
were never dialogue.

---

## 14. What scope can now be truthfully claimed?

> MIND recognises characterhood from the two tested screenplay introduction forms, no longer requires dialogue
> cues for tested silent characters, distinguishes tested display/signage contexts from character cues, and
> records suppressed display text visibly with a reason.

**What may NOT be claimed:** that MIND understands all real screenplays · that character ontology is solved ·
that this generalises to independently authored scripts · that speaker-change detection, causality or sound
analysis are repaired · that any of this has independent assurance.

## 15. Remaining frontier

* persons versus speaking devices (RF-F3/RF-F5 residual)
* the causal spine — no event input path
* the sound spine — no cue input path
* speaker-change detection — delegated to draft-diff
* corrupted headings still absorbed silently
* **generalisation** — still one screenplay, authored inside the conversation that built the repair

---

**The honest shape of this result:** one definition was wrong, it was repaired in one file, and eleven
reasoning engines that were never broken were left alone. That the fix was small is the finding, not a
disappointment — the diagnosis earned it.
