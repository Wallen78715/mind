# MU-REALFILM-REPAIR-02 — ROOT-CAUSE REPORT (§018) and RF2 RECONCILIATION (§006)

Branch `mu-realfilm-repair-02`, opened from `mu-realfilm-02` @ `de3bf6b`.
Directive sha256 `73ed2a698e073eae17a76802b7c73ff1543bfc2b53290a08bedcbb632b211ec8`.
Frozen specimen `2c1acbc0…` untouched. Repair-01 candidate `47f41a4` untouched. Protected refs unmoved.

**Firewall (§014), stated first:** nothing in this report is MU-REALFILM-02 generalisation evidence.
The Last Beach artefact (`mega/realfilm/input/last_beach_RAW.fountain`, sha256 `ee756e79…`) is
AI-written Captain Commander material produced with knowledge of this programme; its provenance
file classifies it `INDEPENDENCE: NONE`. It is held solely as the regression artefact for the parser
defects it reproducibly exposed. MU-REALFILM-02 §4 remains open and still requires a genuinely
independent screenplay.

**Authorship note:** `tests/test_realfilm_repair_02.py`, `mega/realfilm/input/last_beach_RAW.*`
and the `REALFILM_REPAIR_02_MUTATIONS` block in `scripts/mu_mutation.py` appeared in the working tree
between this builder's sessions, unsigned. They were not authored in this session. They were treated
as untrusted input and verified end-to-end (38/38 tests green; 9/9 mutants killed, each by its named
killer) before being incorporated. Product-code changes in `mind_universe/ingest.py` and the one
updated anchor (`ing_ambiguous_name_resolved_silently`) are this session's.

---

## Three root causes, not seven findings

§006 asked which Last Beach observations are instances, extensions, or genuinely new. Measured
answer: **three wrong parser assumptions**, one of which (A) accounts for all four phantoms *and*
RF2-F1; one (B) is RF2-F3 narrowed by two forms; one (C) is new.

| Root cause | Wrong assumption | Last Beach instances | RF2 relation |
|---|---|---|---|
| **A** Display text | "Displayed text is recognisable only via a closed noun+verb vocabulary." | 4 phantoms | RF2-F1 = same cause, now closed. RF2-F2 = adjacent, **still open** (see below). |
| **B** Introduction grammar | B1 "a name-word is bare capitals"; B2 "an appositive lead-in is comma-separated." | MRS. VALE; MAYOR FINCH | Two new forms added to RF2-F3's catalogue; ~4 forms **still open**. |
| **C** Identity | "A cue string and an introduction string are unrelated strings." | MARA/MARA QUINN; ELIAS/ELIAS REED | **Genuinely new.** Not RF2-F1/F2/F3. |

---

## FINDING A — DISPLAY TEXT PROMOTED TO SPEAKER

**FINDING ID:** RF2-F1 (existing) + LB-A1..A4 (four Last Beach instances of the same cause).

**OBSERVED FAILURE:** A multi-line ALL-CAPS block introduced by a line the vocabulary regex did not
recognise was parsed as a character cue plus dialogue. Last Beach created four entities this way:
`THE LAST BEACH` ("a painted sign **points toward**…" — verb unlisted), `THE LAST BEACH FESTIVAL`
("**Banners** read:" — only singular "banner" listed), `CULVERT 3 - WEST GATE JAMMED.` ("a final
handwritten **entry**:" — noun unlisted), `CASE 02` ("**added** a new card…" — verb unlisted).
Their second/third lines were recorded as spoken dialogue (6 phantom lines in total).

**MINIMAL REPRODUCTION** (synthetic, §010):
```
INT. HALL - DAY

Banners read:

GRAND OPENING
EST 1990
```
Before: `characters == ['GRAND OPENING']`. After: `display_text == ['GRAND OPENING\nEST 1990']`.

**ROOT CAUSE (semantic, not "the regex"):** Repair-01 modelled display context as *a known object
noun paired with a known display verb*. That is a closed world imposed on an open one: writers
introduce displayed text with any noun and any verb. The parser therefore confused "I don't have
this phrase in my list" with "this is speech." The dangerous shape was specifically multi-line: a
single ALL-CAPS line followed by a blank line already fell safely to `unparsed`; a *second* ALL-CAPS
line was read as the first line's dialogue, which is the exact cue+dialogue shape.

**AFFECTED PROPERTY:** VISIBLE TEXT ≠ CHARACTER (§007). Downstream, every phantom polluted the
cast, the dialogue ledger, and anything that reasons over speakers.

**BLAST RADIUS:** Every screenplay that introduces signage/documents/labels with phrasing outside
the 17-noun × 9-verb list — i.e. most of them. Only the multi-line shape produced a phantom; the
single-line shape was already safe.

**REPAIR:** Two changes in `mind_universe/ingest.py`. (1) `COLON_LEAD_IN_RE` — a line ending in a
colon is now, on its own, sufficient evidence of display context, independent of vocabulary. This
is the structural property all four Last Beach cases, RF2-F1's `a book titled:`, and Repair-01's own
`a sign reads:` share. Guarded: `TRANSITION_RE` lines ("CUT TO:") also end in a colon and are
excluded explicitly. (2) `DISPLAY_INTRO_RE` nouns pluralised uniformly — the list already accepted
`sign|signs` and had simply never applied that to its other nouns; consistency fix, not new scope.
The vocabulary path is kept for colon-less phrasing ("a sign reads WELCOME").

**DIRECT TEST:** `DisplayTextTests` (13 tests) — colon-led unlisted verb; plural noun; three-line
ledger; right-noun-wrong-verb; a sign containing a human name; a banner containing dialogue-like
text; title-card literal unchanged.

**NEGATIVE CONTROL (§012, the other direction):** `test_a_cue_after_an_ordinary_action_line_is_still_a_character`,
`test_a_cue_directly_after_a_transition_is_still_a_character`, `test_generic_speaker_cue_child_remains_a_character`,
`test_single_line_sound_effect_still_falls_to_unparsed_not_display_not_character`. Real dialogue
recognition is unchanged; nothing became display text that wasn't.

**MUTATION:** `rf2_colon_lead_in_ignored` (colon rule → `if False`), `rf2_transition_colon_unguarded`
(guard removed), `rf2_plural_nouns_reverted` (plurals reverted). All KILLED, each by its named test.

**REGRESSION RESULT:** inherited battery 1361/1361 green after the change; 1399/1399 with the new file.

**LAST BEACH RESULT:** 4 phantom entities → 0. 5 display-text blocks now visible (not dropped).
Dialogue lines 206 → 200: the 6 lines removed are exactly the phantoms' "dialogue" (1 + 2 + 2 + 1),
so this is a correction, not lost speech.

**RESIDUAL LIMITATION:** A bare multi-line ALL-CAPS block with **no introducing line at all**
(`THUD THUD` / `THUD.` — RF2-F2's literal shape) still becomes a character: there is no lead-in for
the colon rule to see. Measured, not assumed. **RF2-F2 stays open.** It needs a different signal
(a "dialogue" line that is itself cue-shaped ALL-CAPS is the likely one) and is out of this
programme's scope.

---

## FINDING B — INTRODUCTION FORMS NOT RECOGNISED

**FINDING ID:** RF2-F3 (existing) + LB-B1 (honorific with period), LB-B2 (dash before name).

**OBSERVED FAILURE:** `MRS. VALE, 60s, the archivist, looks up from her desk.` and `An older man
pushes through the crowd -- MAYOR FINCH, immaculate even on sand.` were not recorded as
introductions. Neither character was *lost* (both have dialogue cues) — the introduction
*evidence* was missing, which is what §9/§10 of MU-REALFILM-02 catalogue.

**MINIMAL REPRODUCTION:** the two lines above, alone, after any scene heading. Before:
`introductions == []`. After: `[('MRS. VALE','INTRO_LINE_INITIAL')]`, `[('MAYOR FINCH','INTRO_APPOSITIVE_DASH')]`.

**ROOT CAUSE:** B1 — a name-word was defined as `[A-Z][A-Z'\-]*`, so the period in an honorific
ended the name before it began. Not a decision, an omission: `EXTENSION_RE` in the same file already
hard-codes the closed set V.O./O.S./CONT'D, so a closed honorific set was always in-style. B2 — the
appositive form required a literal comma between lead-in and name; a dash in that position is a
common, equivalent punctuation the grammar had never met.

**AFFECTED PROPERTY:** Character introductions evidenced independently of dialogue (the Repair-01
property that returned the silent protagonist). Silently narrowed for anyone titled or introduced
with a dash.

**BLAST RADIUS:** Every MR./MRS./MS./DR./PROF. introduction; every dash-led appositive. Loss only
becomes cast-loss when the character is also silent — which is precisely the case Repair-01 exists
for.

**REPAIR:** `HONORIFIC_RE` (closed class, 18 abbreviations) as an optional first token of
`NAME_GROUP_RE`, used by both existing forms. A separate `INTRO_APPOSITIVE_DASH_RE` for the
dash-before-name / comma-after shape. Kept separate on purpose: a single shared lead-in class that
accepted both "," and a dash made the lead-in greedily swallow the dash on real input (observed
while building); two narrow patterns proved more correct than one broad one.

**DIRECT TEST:** `IntroductionFormTests` — honorific with period; MR./DR./MS./PROF. variants;
honorific intro and honorific cue are one entity; dash before name; Unicode em-dash and en-dash.

**NEGATIVE CONTROL:** `test_existing_forms_unchanged` (both Repair-01 forms, including a hyphen
inside the lead-in), `test_all_caps_action_is_still_not_an_introduction` (no repair by "arbitrary
capitals = character", §012).

**MUTATION:** `rf2_honorific_dropped`, `rf2_dash_appositive_dropped`. KILLED, named killers.

**REGRESSION RESULT:** green (as above).

**LAST BEACH RESULT:** introductions evidenced 6 → 8 (MRS. VALE, MAYOR FINCH added). No form
previously matched stopped matching.

**RESIDUAL LIMITATION (RF2-F3 stays open, narrowed):** still not recognised, measured:
dash-on-both-sides with no comma (`HALE -- a weathered detective -- waits.`), parenthetical age
(`HALE (40s) leans on the rail.`), name-alone (`MARIA enters.`), names capitalised inside prose,
mixed-case groups. The repaired grammar is now 6 of the ~15 catalogued forms, not 4. Not claimed
beyond that. A characterisation test (`…_RESIDUAL`) pins the dash-both-sides gap so it cannot be
closed by accident and mis-claimed.

---

## FINDING C — ONE PERSON, TWO ENTITIES (new)

**FINDING ID:** LB-C1 (MARA QUINN / MARA), LB-C2 (ELIAS REED / ELIAS). Not an RF2 finding.

**OBSERVED FAILURE:** A character introduced with a full name and thereafter addressed by first
name in every dialogue cue became two entities with different ids. `ambiguous_names` was empty:
the parser was not unsure, it was confidently wrong twice. All of Mara's and Elias's dialogue
attached to the cue-name entity; the introduced entity had a description and no lines.

**MINIMAL REPRODUCTION:**
```
INT. DOCK - DAY

MARA QUINN, 40s, the harbor manager, checks a clipboard.

MARA
Back from the edge.
```
Before: two CHARACTER entities. After: one, display name `MARA QUINN`, alias `MARA`.

**ROOT CAUSE:** Entity identity was keyed on the literal string of whichever mention was seen
first, and `Universe.resolve_name` — correctly — only matches exact display names, aliases and
history. Nothing ever *told* it that the cue string and the introduction string were the same
person, so it had no alias to match against. The wrong assumption was upstream of resolution:
"the parser's two ways of noticing a person produce strings that need no reconciliation."

**AFFECTED PROPERTY:** Character identity across mention forms (§009); dialogue attribution;
every downstream count.

**BLAST RADIUS:** Introduce-with-full-name, address-by-first-name is close to standard practice.
Any screenplay that follows it and also introduces characters in action text is affected.

**REPAIR:** `_short_name_aliases(introductions)`, computed once over the whole screenplay *before*
any entity is created, maps a bare first word to a full introduced name only when (a) exactly one
introduced full name in this screenplay starts with that word and (b) the word is not a role/rank
(`ROLE_TITLE_WORDS`). The cue-resolution loop then resolves under the canonical (full) name and
records the short form via the existing `Universe.add_alias(kind="NAME_VARIANT")`, so it is a
persisted, inspectable fact that `resolve_name` sees in later drafts — not an in-memory trick.
Computed up front, so screen order (cue first or introduction first) cannot change the outcome.
Where the evidence is insufficient the short form is left out of the map and behaves exactly as
before this repair. This is not "first name matches ⇒ merge" (§004): it is "first name matches
exactly one introduced person in this document, everywhere, and is not a title."

**DIRECT TEST:** `IdentityTests` — introduction-first; cue-first; alias persisted and resolves;
dialogue under the short cue belongs to the full entity; a second draft's cue still resolves.

**NEGATIVE CONTROL (the controls this repair was built against):**
`test_two_people_sharing_a_first_name_stay_distinct_and_bare_first_name_is_not_merged` (MARY
CHEN / MARY OSEI / bare MARY — three entities, no guess), `test_john_smith_and_john_jones_plus_bare_john`,
`test_a_role_word_is_never_treated_as_a_first_name` (§017 "CAPTAIN as another distinct role"),
`test_similar_but_different_first_words_do_not_merge` (MARA is not a prefix of MARIA — whole word
only), `test_single_word_introductions_are_untouched`.

**MUTATION:** `rf2_alias_map_disabled`, `rf2_alias_merges_when_ambiguous` (uniqueness guard
removed), `rf2_alias_role_words_unguarded` (title guard removed), `rf2_alias_not_persisted`
(`add_alias` → `pass`). All KILLED, named killers. The existing inherited mutant
`ing_ambiguous_name_resolved_silently` had its anchor updated (`name` → `canonical`) with the
identical corruption; still killed.

**REGRESSION RESULT:** green.

**LAST BEACH RESULT:** 12 entities for 10 people → 10 for 10. `name_aliases_applied` reports both
merges with the scene where the short form was first met. `ambiguous_names` still empty — correctly,
this time.

**RESIDUAL LIMITATION:** Surname-only reference (`QUINN`), parenthetical or quoted aliases
(`"MARA (CAPTAIN)"`, `"the woman later identified as…"`), a renamed character, and a cue that
predates *any* introduction of that name anywhere are not reconciled by this rule. Left explicit
on purpose; each needs its own evidence rule and its own adversarial controls.

---

## Mutation campaign (§011) — measured, bound to the commit

`evidence/MU-REALFILM-REPAIR-02-DELTA-CAMPAIGN-537c5fc.json`, run against HEAD `537c5fc` (the
repair commit), not a worktree. Delta campaign: every mutant whose target file changed on this
line — the 22 inherited `ing_`/`ing2_`/`hostile_`/`hard_` mutants, REPAIR-01's own 6 `rf_`, and
this programme's 9 `rf2_`. Baseline GREEN (1399/1399). **37/37 KILLED**, 0 survived, 0 malformed,
0 timeouts, 0 not-applied. All 37 changed reachable, compilable bytes (§011: a mutant that changes
nothing is not a kill — none did). The inherited `ing_ambiguous_name_resolved_silently`, whose
anchor this repair had to update, is among the 37 killed: the update kept its teeth.

Every `rf2_` mutant's *named* expected killer is among its failing tests — none was killed only
incidentally. Three of them (`rf2_transition_colon_unguarded`, `rf2_plural_nouns_reverted`,
`rf2_alias_not_persisted`) were killed by their named test and nothing else, i.e. those three tests
are individually load-bearing. One artefact stated plainly: `test_all_mu_mutant_anchors_exist_in_source`
co-fails on every mutant because the mutation alters the very text that test looks for in the
disposable copy; it is not the killer and is not counted as one. One error of this session's,
also stated plainly: a first pass of the named-killer check read the wrong field of the evidence
record and reported 0/9; the correct field (`battery.failing`) gives 9/9. The evidence file is
the authority, and it was re-read rather than trusted.

An earlier worktree-bound run of the 9 `rf2_` mutants (also 9/9) was deliberately not committed:
evidence that is not bound to a commit SHA is not evidence in this repository's own terms.

## What this programme does not claim

- MU-REALFILM-02 has not passed, and cannot with this artefact (§014).
- RF2-F2 (bare multi-line sound effect, no lead-in) is **open**. Measured above.
- RF2-F3 is **narrowed to ~6 of ~15 forms**, not closed.
- Finding C covers the first-word case only.
- One AI-written screenplay and synthetic minima do not prove behaviour on real independent
  material; that proof is exactly what MU-REALFILM-02 is still waiting on.
