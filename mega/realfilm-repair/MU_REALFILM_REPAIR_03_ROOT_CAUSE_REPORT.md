# MU-REALFILM-REPAIR-03 — ROOT-CAUSE REPORT (§014) · FINDING RECONCILIATION · RESIDUAL CATALOGUE

Branch `mu-realfilm-repair-03`, opened from the accepted REPAIR-02 checkpoint `80094c2` in its own worktree.
Directive sha256 `9b66d0c08ef047a52b3d98e5e3819ce0b738648fff39a05ad659ac3267b63cff`.
Governance ruling sha256 `691df6745a9a8d9c9e23231dfff933bd2e780e2d6eceaeb4d23cd287e2f93d3b` (preserved, bound).
Writer: Claude Sonnet, SOLE_WRITER from before the first product byte (the directive addresses OPUS/Fabel; the
ownership artefact records the actual model). Repair commit `4487f42`. Product delta for the whole programme:
`mind_universe/ingest.py` only, +123/−12.

**Firewall (§024), first:** nothing here is MU-REALFILM-02 generalisation evidence. Every fixture is synthetic
(§017) and Last Beach remains `INDEPENDENCE: NONE` (§018). §4 is still open and still needs a genuinely
independent screenplay. Ten more introduction forms and a demotion rule do not change that.

## Three families, five root causes (§014: one assumption = one cause)

| # | Family | Wrong assumption | Status (§023) |
|---|---|---|---|
| A | RF2-F2 | "A cue-shaped line followed by a non-blank line is dialogue." Line shape alone cannot tell `THUD THUD`/`THUD.` from `MARA`/`NO.`; the parser had document-wide evidence and never consulted it. | **REPAIRED**, one ACCEPTED LIMITATION pinned |
| B1 | RF2-F3 | "A description follows a name only after a comma." Dash and parenthetical descriptions are the same evidence in different punctuation. | **NARROWED** 6→10 of 15 forms |
| B2 | RF2-F3 | "A description after an appositive name starts with a letter." A digit (an age) was refused in the appositive forms but accepted in the line-initial form. | **CLOSED** (B15) |
| C1 | Identity | "Only the first word of a full name can abbreviate it." The last word is the same evidence, and is the only evidence when the first word is a title (`DETECTIVE HALE` → `HALE`). | **REPAIRED** |
| C2 | Identity | "Uniqueness of a short token is a property of first words." `MARA QUINN` + `QUINN MARA` let a bare `MARA` merge. Uniqueness is over first-and-last words now — the protected REPAIR-02 rule made stricter. | **REPAIRED** (found while probing) |
| C3 | Identity | "Explicit alias notation in an introduction is prose." `aka "THE QUEEN"` is positive screenplay notation (§011). | **REPAIRED** |

Not repaired, by evidence, pinned: name-with-no-description (`MARIA enters.`), names inside prose, mixed-case
groups, later-identified generic roles (`the woman` ↔ `WOMAN`), non-extension cue parentheticals. See the residual
catalogue.

---

## FINDING A — bare multi-line ALL-CAPS block becomes a speaker (RF2-F2)

**OBSERVED FAILURE.** `THUD THUD` / `THUD.` with no introducing line became a CHARACTER with one dialogue line.
Also `WHOOSH`/`CRACK.` and a two-line sign with no lead-in.

**MINIMAL REPRODUCTION.** `INT. ROOM - DAY / / Silence. / / THUD THUD / THUD. / / She freezes.` → before:
`characters == ['THUD THUD']`; after: `characters == []`, `unparsed` carries the block with a reason.

**ROOT CAUSE / WRONG ASSUMPTION.** Cue detection is structural and must stay so (a cue is exactly "all-caps line,
blank before, non-blank after"). The wrong assumption was that this shape is *sufficient*. Measured on a §006 probe
over four phantom shapes and eleven §007 controls: every feature computable from the two lines alone (cue shape,
following-line shape, punctuation, repetition) was identical for `THUD THUD`/`THUD.` and `MARA`/`NO.`. The only
separating property was evidence elsewhere in the document — an introduction of the speaker, or a mixed-case line
spoken by the speaker — which the parser already collected and never consulted at this decision.

**AFFECTED PROPERTY.** SOUND EFFECT ≠ CHARACTER; VISIBLE TEXT ≠ CHARACTER (§013). Downstream: cast, dialogue ledger.

**BLAST RADIUS.** Any screenplay with a multi-line sound effect or an un-introduced visual block. Single-line blocks
were already safe (they fell to `unparsed`). REPAIR-02's colon rule covered led-in blocks; this covers un-led ones.

**REPAIR.** `_demote_evidenceless_allcaps_blocks(out)`: a document-wide post-pass (evidence gathered over the whole
script first, then demotion — order independence by construction, §012). A cue block is demoted only when all three
hold: every line after the cue is a cue-shaped all-caps line containing a word of ≥2 letters; the speaker is never
introduced in action text anywhere (directly, or via the same conservative alias rule identity uses — nothing
looser); the speaker never speaks a non-cue-shaped line anywhere. Demotion goes to the existing `unparsed` class
with the existing reason style — no new epistemic class (§007). Visible, never dropped, never a speaker.

**BOUNDARY FOUND BY THE INHERITED BATTERY (§016/§019).** The first cut demoted the repository's own placeholder
fixtures (`VERA`/`1.`, `ALEX`/`A.`) — 17 inherited failures. A letterless or lone-letter line is not an all-caps
*word* and is no evidence of a sound effect; requiring one ≥2-letter word excludes only that degenerate case. Every
phantom and every realistic terse shout (`NO.`, `HALT.`, `THUD.`) carries one. No inherited test was modified.

**DIRECT TEST.** `RF2F2ReproductionTests` (6). **NEGATIVE CONTROL.** `RF2F2NegativeControlTests` (9): introduced
speaker keeps `NO.`; introduction alone is evidence (`MAYOR FINCH`/`NO.`); mixed-case speech elsewhere alone is
evidence; CHILD/CAPTAIN/DOCTOR/MOTHER/MRS. VALE with real dialogue; `!`/`?` lines are not cue-shaped; dialogue after
action and after `CUT TO:`; single-line SFX unchanged; REPAIR-02's display rule takes precedence (§013); a phantom
beside a real speaker demotes only the phantom. **ORDER (§012).** `RF2F2OrderIndependenceTests` (3).

**MUTATION.** `rf3_demotion_disabled`, `rf3_intro_evidence_ignored`, `rf3_mixed_speech_evidence_ignored`,
`rf3_word_requirement_dropped`, `rf3_demoted_block_dropped_silently` — all KILLED at `4487f42`, named killers
verified (two directly, see "Evidence" below).

**REGRESSION.** Inherited 1399/1399 after the change; 1447/1447 with all REPAIR-03 tests. Last Beach cast unchanged
(10 people); the rule fires nowhere in it.

**RESIDUAL LIMITATION (ACCEPTED, pinned).** A speaker never introduced whose *every* line in the whole screenplay is
a cue-shaped all-caps word (`GUARD`/`HALT.`) is recorded as unparsed with this rule's reason, not as a character.
§007 asks for exactly this failure mode over a confident false character. Test: `…_ACCEPTED_LIMITATION`.

---

## FINDING B — residual introduction forms (RF2-F3)

**OBSERVED FAILURE.** `HALE -- a weathered detective -- waits.`, `HALE (40s) leans on the rail.` and (found in C)
`The woman, MARA QUINN, 40s, lowers her hood.` were not introductions.

**ROOT CAUSE / WRONG ASSUMPTIONS.** B1: REPAIR-01's grammar keyed a description on a *comma*; a dash or a
parenthetical carries the same description. B2: the appositive forms' post-name lookahead was `[a-z]` while the
line-initial form's was `[a-z0-9]` — an inconsistency, not a decision; an age was refused in one place and accepted
in another.

**REPAIR.** `INTRO_LINE_INITIAL_DASH_RE` (any dash; second dash optional) and `INTRO_LINE_INITIAL_PAREN_RE`, both
requiring a lowercase description — capitals are never the evidence alone. Both appositive lookaheads → `[a-z0-9]`.

**THE CATALOGUE IS A TEST (§009).** `INTRODUCTION_FORM_CATALOGUE`: 15 forms, each row asserted against the real
parser — a SUPPORTED row that stops parsing or a non-SUPPORTED row that starts parsing fails the build, so coverage
cannot drift without a stated catalogue edit. **10 SUPPORTED** (B01–B09, B15); **1 UNSUPPORTED** (`MARIA enters.` —
no description; `SILENCE falls.` has the same shape); **2 AMBIGUOUS** (name inside prose with/without a trailing
comma-description — `She SLAMS the door, furious.` has the same shape; deferred, not built); **2 OUT_OF_SCOPE**
(mixed-case group; all-caps action sentence).

**FALSE-POSITIVE CLASS (§008), MEASURED.** A line-initial ALL-CAPS non-person with a description-shaped tail
(`THUD -- the door slams shut.`, `DRIFT BAY -- a town of four hundred -- sleeps.`) parses as an introduction. The
comma form has had the identical exposure since REPAIR-01 (`DRIFT BAY, a town of four hundred, sleeps.` matched
before this programme — verified). No new class is opened. It is pinned as CHARACTERISED and deliberately not "fixed"
with a capitals-based rule, which would break real introductions and could reintroduce the MU-REALFILM-01 defect
(an introduction-only entity that never speaks is exactly the silent protagonist).

**PIN RETIRED, ON PURPOSE.** REPAIR-02's `test_dash_both_sides_no_comma_is_still_not_matched_RESIDUAL` existed so
that closing this gap would be a recorded act. It fired, as designed; the test now asserts the closure under a name
that keeps its history. One assertion-shape error in this session's own edit was caught by the step-7 battery before
commit and fixed — a TEST DEFECT, product not blamed (§016).

**MUTATION.** `rf3_dash_intro_form_dropped`, `rf3_paren_intro_form_dropped`, `rf3_appositive_age_lookahead_reverted`
— KILLED at `4487f42`, named killers present.

**STATUS.** RF2-F3: **NARROWED**, 6 → 10 of 15. Not closed; closure would require a defined property for the four
pinned forms and evidence that no capitals-based rule is needed — none was found.

---

## FINDING C — identity residuals (§010/§011)

**OBSERVED FAILURES.** `MARA QUINN` introduced, `QUINN` cue → two entities. `DETECTIVE HALE` introduced, `HALE` cue →
two entities (first word a title, so REPAIR-02's rule could not help). `aka "THE QUEEN"` in an introduction, `THE
QUEEN` cue → two entities. And, found while probing: with `MARA QUINN` and `QUINN MARA` both introduced, a bare
`MARA` *did* merge into `MARA QUINN` — REPAIR-02 checked uniqueness over first words only.

**ROOT CAUSE / WRONG ASSUMPTIONS.** C1: only the first word can abbreviate a full name. C2: uniqueness is a property
of first words. C3: explicit alias notation is prose.

**REPAIR.** `_short_name_aliases` now takes first *and* last word of every introduced multi-word name and every
explicit alias (`aka`/`a.k.a.`/`also known as`/`known as`/`called`/`nicknamed` + an ALL-CAPS alias, on an
introduction line only), and maps a token only when *exactly one* introduced full name owns it across the union and
the token is not a role word. `COMMANDER` added to the closed rank class. Alias kind recorded: `NAME_VARIANT` for a
word of the full name, `NICKNAME` for explicit notation. The REPAIR-02 unit test's expectation is extended; every
behaviour it protected (MARY shared → excluded; CAPTAIN a role → excluded) is unchanged.

**NEGATIVE CONTROLS (§011).** Shared surname → bare `CHEN` distinct; `MARA QUINN`+`QUINN MARA` → bare `MARA`
distinct (stricter than before); role word as surname (`JOHN CAPTAIN`/`CAPTAIN`, `CAPTAIN COMMANDER`/`COMMANDER`) →
not aliased; alias claimed by two introductions → binds to neither; `called` as a verb in prose → nothing; middle
word → not evidence; `QUINNE` ≠ `QUINN`. **ORDER (§012).** Surname and nickname cues before/after the introduction.

**MUTATION.** `rf3_last_word_resolution_dropped`, `rf3_explicit_alias_notation_ignored`; the re-anchored
`rf2_alias_merges_when_ambiguous`, `rf2_alias_role_words_unguarded`, `rf2_alias_not_persisted` — all KILLED.

**RESIDUAL (pinned).** `A WOMAN … WOMAN … The woman, MARA QUINN, 40s…` — linking `WOMAN` to `MARA QUINN` equates a
generic role with a definite description: semantic, **BLOCKED BY INSUFFICIENT EVIDENCE**. A non-extension
parenthetical on a cue (`THE STRANGER (MARA)`) has no standard meaning — not an alias.

---

## Evidence

- `evidence/MU-REALFILM-REPAIR-03-DELTA-CAMPAIGN-4487f42.json` — delta campaign bound to the repair commit: every
  mutant whose target changed since `80094c2` — 22 inherited, REPAIR-01's 6, REPAIR-02's 9, REPAIR-03's 10.
  Baseline GREEN 1447/1447. **47/47 KILLED**, 0 survived, 0 malformed, 0 timeouts. All 47 changed reachable,
  compilable bytes (no-op mutants: none).
- Named killers: 8 of the 10 `rf3_` killers appear in the recorded failing lists. The other two
  (`rf3_word_requirement_dropped`, `rf3_demoted_block_dropped_silently`) fall off the harness's **5-entry cap on
  `battery.failing`** (`scripts/mu_mutation.py:1723`); both were verified directly against `4487f42` by applying the
  mutation in a scratch copy and running the named test alone — both fire (`[] != ['ALEX']`, `0 != 1`). The cap is a
  limitation of the evidence format, out of this programme's scope, stated here.
- **Evidence-generation anomaly, classified (§027).** Between two builder sessions, four verdicts were appended to
  the builder's *scratch* resume file by a process not observed in any call, and a process was alive at the start of
  the next session. The repository worktree was clean throughout; no writer-line write occurred. The file was
  preserved as-is (`incident-r03/r03_delta_resume.PRESERVED.jsonl`, sha256 `4413ac07…`), the four unobserved verdicts
  were discarded, the four mutants were re-run under observation (all KILLED, matching), and every later batch ran
  under `timeout -s KILL`. A "harness traps SIGTERM" hypothesis was tested and **falsified** (no handler exists);
  the cause is **not determined**. Classification: scratch-evidence anomaly, repository untouched, no verdict in the
  committed evidence was produced outside an observed run.

## What this programme claims, and does not

Claims: RF2-F2 repaired with one pinned accepted limitation; RF2-F3 narrowed 6→10/15 with the four remaining forms
pinned with reasons; three identity-evidence kinds added and the protected first-word rule made stricter; inherited
mutation strength preserved (47/47); product delta one file; writer provenance clean.
Does not claim: MU-REALFILM-02 §4 (still open); real-world generalisation (all fixtures synthetic); independent
assurance; closure of RF2-F3 or of the identity family.
