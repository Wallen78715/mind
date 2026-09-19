"""MU-REALFILM-REPAIR-03 — direct tests.

Family A (RF2-F2): a bare multi-line ALL-CAPS block with no introducing line takes the cue+dialogue
shape and, before this programme, became a phantom character. The repair demotes such a block to the
existing `unparsed` class only when three things hold together: every line after the cue is itself a
cue-shaped all-caps line (containing a word), the speaker is never introduced in action text anywhere
in the document, and the speaker never speaks a non-cue-shaped line anywhere in the document.

Every fixture here is synthetic (§017) and says so by existing in this file; nothing here is
independent screenplay evidence and MU-REALFILM-02 §4 is not touched by any of it.
"""
import os
import tempfile
import unittest

from mind_universe import ingest as ig
from mind_universe.platform import MindPlatform

H = "INT. ROOM - DAY\n\n"


def parsed(text):
    return ig.parse_fountain(text)


def characters(text):
    return sorted(parsed(text)["characters"])


def demoted(text):
    return [u["text"] for u in parsed(text)["unparsed"] if "no other evidence of this speaker" in u["reason"]]


def entities(text):
    tmp = tempfile.mkdtemp(prefix="mu-r03-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "f")
    P.ingest(text, fmt="fountain", name="t.fountain")
    return sorted(e["display_name"] for e in P.universe._load("entities").values()
                  if e["kind"] == "CHARACTER" and not e["retired"])


class RF2F2ReproductionTests(unittest.TestCase):
    """The defect, minimal, and the repair observed on the exact shapes REPAIR-02 measured open."""

    def test_precondition_the_shape_really_is_cue_shaped(self):
        # §016: the attack must verify its own premise — these lines match the parser's cue pattern.
        for line in ("THUD THUD", "THUD.", "BANG BANG BANG.", "WELCOME TO DRIFT BAY"):
            self.assertTrue(ig.CUE_RE.match(line), line)

    def test_bare_multiline_sound_effect_is_not_a_character(self):
        text = H + "Silence.\n\nTHUD THUD\nTHUD.\n\nShe freezes.\n"
        self.assertEqual(characters(text), [])
        self.assertEqual(demoted(text), ["THUD THUD\nTHUD."])
        self.assertEqual(entities(text), [])

    def test_the_demoted_block_is_visible_not_dropped(self):
        p = parsed(H + "He fires.\n\nBANG\nBANG BANG BANG.\n\nSmoke.\n")
        rec = [u for u in p["unparsed"] if u["text"].startswith("BANG")]
        self.assertEqual(len(rec), 1)
        self.assertEqual(rec[0]["line"], 5)
        self.assertIn("not guessed", rec[0]["reason"])   # same epistemic class as the single-line case (§007)

    def test_two_different_sound_effect_lines_are_not_a_character(self):
        self.assertEqual(characters(H + "Wind.\n\nWHOOSH\nCRACK.\n\nThe mast falls.\n"), [])

    def test_bare_two_line_sign_with_no_lead_in_is_not_a_character(self):
        text = H + "They pass the town limit.\n\nWELCOME TO DRIFT BAY\nPOPULATION 400\n\nBen waves.\n"
        self.assertEqual(characters(text), [])
        self.assertEqual(demoted(text), ["WELCOME TO DRIFT BAY\nPOPULATION 400"])

    def test_single_line_sound_effect_path_is_unchanged(self):
        p = parsed(H + "Silence.\n\nWHUMMMP.\n\nThe crowd screams.\n")
        self.assertEqual(sorted(p["characters"]), [])
        self.assertEqual([u["text"] for u in p["unparsed"]], ["WHUMMMP."])
        self.assertEqual(demoted(H + "Silence.\n\nWHUMMMP.\n\nThe crowd screams.\n"), [])  # not this rule's doing


class RF2F2NegativeControlTests(unittest.TestCase):
    """§007: legitimate speakers remain speakers — each of the listed attack cases, plus the
    §013 firewall that display text and dialogue stay distinct."""

    def test_introduced_speaker_keeps_a_terse_all_caps_line(self):
        text = H + "MARA QUINN, 40s, the harbor manager, waits.\n\nMARA\nBack from the edge, please.\n\nA beat.\n\nMARA\nNO.\n"
        self.assertEqual(entities(text), ["MARA QUINN"])
        self.assertEqual(demoted(text), [])

    def test_introduction_alone_is_enough_evidence(self):
        # MAYOR FINCH is introduced (dash form) and speaks only one all-caps word: stays a character.
        text = H + "An older man pushes through -- MAYOR FINCH, immaculate even on sand.\n\nMAYOR FINCH\nNO.\n"
        self.assertEqual(characters(text), ["MAYOR FINCH"])
        self.assertEqual(demoted(text), [])

    def test_mixed_case_speech_elsewhere_alone_is_enough_evidence(self):
        # GUARD is never introduced but speaks a real sentence once; the later shout stays his line.
        text = H + "Footsteps.\n\nGUARD\nHalt there, both of you.\n\nThey run.\n\nGUARD\nHALT.\n"
        self.assertEqual(characters(text), ["GUARD"])
        self.assertEqual(demoted(text), [])
        p = parsed(text)
        self.assertEqual(sum(1 for sc in p["scenes"] for e in sc["elements"] if e["kind"] == "CUE"), 2)

    def test_generic_and_role_cues_with_real_dialogue_remain_characters(self):
        for cue, line in (("CHILD", "Captain! I found this."), ("CAPTAIN", "Hold the line."),
                          ("DOCTOR", "Hold still."), ("MOTHER", "Come here."), ("MRS. VALE", "Again.")):
            text = H + "A beat.\n\n%s\n%s\n" % (cue, line)
            self.assertEqual(characters(text), [cue], cue)
            self.assertEqual(demoted(text), [], cue)

    def test_shouted_dialogue_with_punctuation_is_not_cue_shaped(self):
        # "!" and "?" are outside CUE_RE, so these are ordinary dialogue lines by the parser's own rule.
        for line in ("STOP THE TRUCK!", "WHAT?! NO -- WAIT."):
            text = H + "Captain races in.\n\nCAPTAIN COMMANDER\n%s\n" % line
            self.assertEqual(characters(text), ["CAPTAIN COMMANDER"], line)

    def test_dialogue_after_ordinary_action_and_after_a_transition(self):
        text = H + "Rain.\n\nNIA\nWe should go.\n\nCUT TO:\n\nEXT. PIER - NIGHT\n\nNIA\nOVER HERE.\n\nBen turns.\n"
        self.assertEqual(characters(text), ["NIA"])
        self.assertEqual(demoted(text), [])

    def test_letterless_and_single_letter_lines_are_not_all_caps_evidence(self):
        # Boundary found by the inherited fixtures ("1.", "A."): a line with no all-caps WORD is not
        # evidence of a sound effect or visual text, so these speakers are untouched by this rule.
        for line in ("1.", "A.", "B.", "2026"):
            text = H + "A beat.\n\nALEX\n%s\n" % line
            self.assertEqual(characters(text), ["ALEX"], line)

    def test_display_text_with_a_lead_in_is_still_display_text_not_unparsed(self):
        # §013 firewall: the REPAIR-02 display-context rule is untouched and takes precedence.
        p = parsed(H + "A painted sign points toward the door:\n\nWELCOME HOME\nEVERYONE IS LATE\n\nMara enters.\n")
        self.assertEqual([d["text"] for d in p["display_text"]], ["WELCOME HOME\nEVERYONE IS LATE"])
        self.assertEqual([u for u in p["unparsed"] if "no other evidence" in u["reason"]], [])

    def test_a_real_speaker_is_not_demoted_because_someone_else_is(self):
        text = H + "Silence.\n\nTHUD THUD\nTHUD.\n\nSAM\nWhat was that?\n"
        self.assertEqual(characters(text), ["SAM"])
        self.assertEqual(demoted(text), ["THUD THUD\nTHUD."])


class RF2F2AcceptedLimitationTests(unittest.TestCase):
    """The one identified cost, pinned so it cannot drift or be mis-claimed (§023: ACCEPTED LIMITATION).
    A speaker who is never introduced and whose every line in the whole screenplay is a cue-shaped
    all-caps word is recorded as unparsed with the rule's reason — visible, never a confident false
    character, never silently dropped. §007 asks for exactly this failure mode."""

    def test_never_introduced_all_caps_only_speaker_is_unparsed_ACCEPTED_LIMITATION(self):
        text = H + "Footsteps.\n\nGUARD\nHALT.\n\nThey stop.\n"
        self.assertEqual(characters(text), [])
        self.assertEqual(demoted(text), ["GUARD\nHALT."])

    def test_the_limitation_is_visible_in_the_ingest_report(self):
        tmp = tempfile.mkdtemp(prefix="mu-r03-")
        P = MindPlatform(os.path.join(tmp, "runtime"), "f")
        rep = P.ingest(H + "Footsteps.\n\nGUARD\nHALT.\n\nThey stop.\n", fmt="fountain", name="t.fountain")
        self.assertEqual(rep["characters_created"], [])
        self.assertTrue(any("no other evidence of this speaker" in u["reason"] for u in rep["unparsed"]))


class RF2F2OrderIndependenceTests(unittest.TestCase):
    """§012: evidence is gathered over the whole document before any demotion, so screen order
    cannot change identity."""

    def test_all_caps_block_before_the_introduction_is_still_the_character(self):
        text = H + "MARA\nNO.\n\nLater.\n\nMARA QUINN, 40s, the harbor manager, waits.\n"
        self.assertEqual(entities(text), ["MARA QUINN"])
        self.assertEqual(demoted(text), [])

    def test_all_caps_block_before_the_mixed_case_speech_is_still_the_character(self):
        early = H + "GUARD\nHALT.\n\nThey run.\n\nGUARD\nHalt there, both of you.\n"
        late = H + "GUARD\nHalt there, both of you.\n\nThey run.\n\nGUARD\nHALT.\n"
        self.assertEqual(characters(early), characters(late))
        self.assertEqual(demoted(early), demoted(late))
        self.assertEqual(characters(early), ["GUARD"])

    def test_a_phantom_is_demoted_wherever_it_appears(self):
        first = H + "THUD THUD\nTHUD.\n\nSAM\nWhat was that?\n"
        last = H + "SAM\nWhat was that?\n\nTHUD THUD\nTHUD.\n"
        self.assertEqual(characters(first), characters(last))
        self.assertEqual(demoted(first), demoted(last))


class LastBeachRegressionTests(unittest.TestCase):
    """Last Beach stays a regression artefact for defects already exposed (§018). INDEPENDENCE: NONE."""

    PATH = os.path.join(os.path.dirname(__file__), "..", "mega", "realfilm", "input", "last_beach_RAW.fountain")

    def test_repair_03_does_not_change_the_last_beach_cast(self):
        with open(self.PATH, encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(entities(text), ["BEN", "CAPTAIN COMMANDER", "CHILD", "ELIAS REED", "MARA QUINN", "MAYOR FINCH",
                                          "MRS. VALE", "NIA", "ODD JAN", "SAM"])
        self.assertEqual(demoted(text), [])   # every Last Beach speaker has evidence; the rule fires nowhere here


# ---------------------------------------------------------------------------------------------------
# Family B — RF2-F3, residual introduction forms (§008/§009)
# ---------------------------------------------------------------------------------------------------

def intro_forms(text):
    return [(i["name"], i["form"]) for i in parsed(text)["introductions"]]


# §009: the catalogue, machine-readable, asserted against the real parser below so it cannot drift.
# Classification vocabulary is the directive's own. Every example is synthetic (§017).
#   SUPPORTED     — parses to exactly the listed names, by the listed form.
#   UNSUPPORTED   — does not parse; no conservative structural evidence exists (stated why).
#   AMBIGUOUS     — does not parse; evidence exists but cannot be separated from a false-positive class.
#   OUT_OF_SCOPE  — does not parse; not a screenplay character-introduction convention at all.
INTRODUCTION_FORM_CATALOGUE = [
    ("B01", "NAME, description",              "HALE, a weathered detective, waits.",                       "SUPPORTED",    [("HALE", "INTRO_LINE_INITIAL")], "REPAIR-01"),
    ("B02", "NAME, age, description",         "MARA QUINN, 40s, the harbor manager, waits.",               "SUPPORTED",    [("MARA QUINN", "INTRO_LINE_INITIAL")], "REPAIR-01"),
    ("B03", "description, NAME, action",      "A LOCAL FISHERMAN, ODD JAN, mutters.",                      "SUPPORTED",    [("ODD JAN", "INTRO_APPOSITIVE")], "REPAIR-01"),
    ("B04", "HONORIFIC. NAME, description",   "MRS. VALE, 60s, the archivist, looks up.",                  "SUPPORTED",    [("MRS. VALE", "INTRO_LINE_INITIAL")], "REPAIR-02"),
    ("B05", "description -- NAME, description", "An older man pushes through -- MAYOR FINCH, immaculate.", "SUPPORTED",    [("MAYOR FINCH", "INTRO_APPOSITIVE_DASH")], "REPAIR-02"),
    ("B06", "NAME -- description -- action",  "HALE -- a weathered detective -- waits by the rail.",       "SUPPORTED",    [("HALE", "INTRO_LINE_INITIAL_DASH")], "REPAIR-03"),
    ("B07", "NAME -- description.",           "HALE -- forty, tired, and soaked to the skin.",             "SUPPORTED",    [("HALE", "INTRO_LINE_INITIAL_DASH")], "REPAIR-03"),
    ("B08", "NAME (age) action",              "HALE (40s) leans on the rail, unimpressed.",                "SUPPORTED",    [("HALE", "INTRO_LINE_INITIAL_PAREN")], "REPAIR-03"),
    ("B09", "HONORIFIC. NAME (description) action", "MRS. VALE (60s, the archivist) looks up from her desk.", "SUPPORTED", [("MRS. VALE", "INTRO_LINE_INITIAL_PAREN")], "REPAIR-03"),
    ("B15", "description, NAME, age, action",  "The woman, MARA QUINN, 40s, lowers her hood.",              "SUPPORTED",    [("MARA QUINN", "INTRO_APPOSITIVE")], "REPAIR-03: found while probing identity residuals; the appositive lookahead had refused a digit"),
    ("B10", "NAME verb. (no description)",    "MARIA enters.",                                             "UNSUPPORTED",  [], "no description; capitals alone are not evidence (SILENCE falls. / RAIN hammers the roof.)"),
    ("B11", "NAME inside prose",              "The door opens and DETECTIVE HALE steps in, soaked.",       "AMBIGUOUS",    [], "indistinguishable from emphasis/sound capitals mid-sentence (a loud BANG, she SLAMS the door)"),
    ("B12", "NAME inside prose, comma-description", "The door opens and DETECTIVE HALE, a weathered man, steps in.", "AMBIGUOUS", [], "description exists but 'She SLAMS the door, furious.' has the same shape; deferred, not built"),
    ("B13", "Mixed-Case Group",               "The Harbor Crew gathers at the pier.",                      "OUT_OF_SCOPE", [], "not a character-introduction convention; a proper-noun group, not a person"),
    ("B14", "all-caps action sentence",       "THE WHOLE ROOM GOES SILENT.",                               "OUT_OF_SCOPE", [], "shouted action, no name, no description"),
]


class IntroductionFormCatalogueTests(unittest.TestCase):
    """§009: the catalogue is asserted, not described. A SUPPORTED row that stops parsing, or an
    UNSUPPORTED/AMBIGUOUS/OUT_OF_SCOPE row that starts parsing, fails here — so any change to coverage
    has to be a deliberate catalogue edit with a stated reason."""

    def test_every_catalogue_row_matches_the_parser(self):
        for form_id, shape, example, status, expected, note in INTRODUCTION_FORM_CATALOGUE:
            got = intro_forms(H + example + "\n")
            if status == "SUPPORTED":
                self.assertEqual(got, expected, "%s %s: %s" % (form_id, shape, note))
            else:
                self.assertEqual(got, [], "%s %s should NOT parse (%s): %s" % (form_id, shape, status, note))

    def test_catalogue_coverage_is_ten_of_fifteen_and_says_so(self):
        supported = [r for r in INTRODUCTION_FORM_CATALOGUE if r[3] == "SUPPORTED"]
        self.assertEqual(len(supported), 10)
        self.assertEqual(len(INTRODUCTION_FORM_CATALOGUE), 15)
        self.assertEqual(sorted({r[3] for r in INTRODUCTION_FORM_CATALOGUE}), ["AMBIGUOUS", "OUT_OF_SCOPE", "SUPPORTED", "UNSUPPORTED"])


class RF2F3NewFormTests(unittest.TestCase):
    def test_dash_form_accepts_unicode_dashes(self):
        for d in ("--", "\u2014", "\u2013"):
            self.assertEqual(intro_forms(H + "HALE %s a weathered detective %s waits.\n" % (d, d)), [("HALE", "INTRO_LINE_INITIAL_DASH")], d)

    def test_paren_form_with_a_two_word_name(self):
        self.assertEqual(intro_forms(H + "MARA QUINN (40s) commands the volunteers.\n"), [("MARA QUINN", "INTRO_LINE_INITIAL_PAREN")])

    def test_paren_form_requires_an_action_after_the_parenthetical(self):
        # "(cont'd)"-style trailing parentheticals are not introductions.
        self.assertEqual(intro_forms(H + "HALE (40s)\n"), [])

    def test_the_new_forms_still_need_a_lowercase_description(self):
        # capitals alone, on either side of the dash, are not evidence (§008 forbids capitals = character)
        self.assertEqual(intro_forms(H + "HALE -- DETECTIVE -- waits.\n"), [])

    def test_a_cue_after_a_new_form_introduction_is_the_same_entity(self):
        self.assertEqual(entities(H + "HALE (40s) leans on the rail.\n\nHALE\nWell.\n"), ["HALE"])
        self.assertEqual(entities(H + "HALE -- a weathered detective -- waits.\n\nHALE\nWell.\n"), ["HALE"])

    def test_order_independence_with_the_first_word_alias_rule(self):
        # §012: a paren introduction with a full name and a first-name cue, in either order, is one person.
        a = H + "MARA QUINN (40s) commands the volunteers.\n\nMARA\nBack from the edge.\n"
        b = H + "MARA\nBack from the edge.\n\nMARA QUINN (40s) commands the volunteers.\n"
        self.assertEqual(entities(a), ["MARA QUINN"])
        self.assertEqual(entities(b), ["MARA QUINN"])

    def test_not_a_person_exclusion_still_applies_to_the_new_forms(self):
        for line in ("SUPER -- the year is 1943.", "INT (cont) the room.", "CUT -- to black."):
            self.assertEqual(intro_forms(H + line + "\n"), [], line)


class IntroductionFalsePositiveClassTests(unittest.TestCase):
    """§008 asks what false-positive class a repair creates. Measured answer: none new. A line-initial
    ALL-CAPS non-person followed by a description-shaped tail has parsed as an introduction since
    REPAIR-01's comma form; the dash and parenthetical forms inherit that exact exposure. Pinned as a
    characterised class (KNOWN, UNCLAIMED), so it is neither hidden nor accidentally 'fixed' by a
    capitals-based rule that would break real introductions."""

    def test_the_exposure_predates_repair_03_in_the_comma_form_CHARACTERISED(self):
        self.assertEqual(intro_forms(H + "DRIFT BAY, a town of four hundred, sleeps.\n"), [("DRIFT BAY", "INTRO_LINE_INITIAL")])
        self.assertEqual(intro_forms(H + "THUD, the door slams shut and rattles.\n"), [("THUD", "INTRO_LINE_INITIAL")])

    def test_the_new_forms_share_the_same_class_and_add_no_other_CHARACTERISED(self):
        self.assertEqual(intro_forms(H + "DRIFT BAY -- a town of four hundred -- sleeps.\n"), [("DRIFT BAY", "INTRO_LINE_INITIAL_DASH")])
        self.assertEqual(intro_forms(H + "THUD (off) rattles the frame.\n"), [("THUD", "INTRO_LINE_INITIAL_PAREN")])
        # and the classes the new forms do NOT open: mid-prose emphasis, all-caps action, super
        for line in ("She SLAMS the door, furious.", "THE WHOLE ROOM GOES SILENT.", "SUPER -- the year is 1943."):
            self.assertEqual(intro_forms(H + line + "\n"), [], line)


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------------------------
# Family C — character mention / identity residuals (§010/§011/§012)
# ---------------------------------------------------------------------------------------------------

def aliased(text):
    tmp = tempfile.mkdtemp(prefix="mu-r03-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "f")
    rep = P.ingest(text, fmt="fountain", name="t.fountain")
    ents = [e for e in P.universe._load("entities").values() if e["kind"] == "CHARACTER" and not e["retired"]]
    return sorted((e["display_name"], sorted(e["aliases"])) for e in ents), rep


class IdentityEvidenceTests(unittest.TestCase):
    """Positive evidence only (§011): a unique introduction relationship (first OR last word of exactly
    one introduced full name, not a role word) or explicit alias notation inside the introduction."""

    def test_surname_only_cue_is_the_introduced_person(self):
        ents, _ = aliased(H + "MARA QUINN, 40s, the harbor manager, waits.\n\nQUINN\nBack from the edge.\n")
        self.assertEqual(ents, [("MARA QUINN", ["QUINN"])])

    def test_title_surname_introduction_addressed_by_surname(self):
        # the first word is a role (excluded); the surname is the evidence — the common real-world case
        ents, _ = aliased(H + "DETECTIVE HALE, 40s, weathered, waits.\n\nHALE\nWell.\n")
        self.assertEqual(ents, [("DETECTIVE HALE", ["HALE"])])

    def test_explicit_aka_notation_is_a_nickname_alias(self):
        ents, _ = aliased(H + 'MARA QUINN, 40s, the harbor manager, aka "THE QUEEN", waits.\n\nTHE QUEEN\nBack from the edge.\n')
        self.assertEqual(ents, [("MARA QUINN", ["THE QUEEN"])])

    def test_known_as_and_called_inside_an_introduction(self):
        ents, _ = aliased(H + "ODD JAN, a fisherman known as JANNY to the crew, mutters.\n\nJANNY\nHm.\n")
        self.assertEqual(ents, [("ODD JAN", ["JANNY"])])
        ents, _ = aliased(H + "ELIAS REED, 50s, the foreman everyone called REEDY, nods.\n\nREEDY\nHm.\n")
        self.assertEqual(ents, [("ELIAS REED", ["REEDY"])])

    def test_alias_kind_records_why_it_resolves(self):
        _, rep = aliased(H + 'MARA QUINN, 40s, aka "THE QUEEN", waits.\n\nQUINN\nOne.\n\nTHE QUEEN\nTwo.\n')
        self.assertEqual(sorted(a["short"] for a in rep["name_aliases_applied"]), ["QUINN", "THE QUEEN"])


class IdentityNegativeControlTests(unittest.TestCase):
    """§011: never merge on token sharing, similarity, prefix, or absence — ambiguity stays ambiguity."""

    def test_two_people_sharing_a_surname_leave_the_bare_surname_distinct(self):
        ents, _ = aliased(H + "MARY CHEN, 30s, an engineer, waves.\n\nALEX CHEN, 40s, her brother, waves back.\n\nCHEN\nHi.\n")
        self.assertEqual(ents, [("ALEX CHEN", []), ("CHEN", []), ("MARY CHEN", [])])

    def test_a_token_that_is_first_word_of_one_name_and_last_word_of_another_is_ambiguous(self):
        # STRICTER than REPAIR-02, which checked first words only and merged MARA here.
        ents, _ = aliased(H + "MARA QUINN, 40s, a manager, waits.\n\nQUINN MARA, 50s, a stranger, watches.\n\nMARA\nHello.\n")
        self.assertEqual(ents, [("MARA", []), ("MARA QUINN", []), ("QUINN MARA", [])])

    def test_a_role_word_as_surname_is_not_an_alias(self):
        ents, _ = aliased(H + "JOHN CAPTAIN, 30s, a sailor, waves.\n\nCAPTAIN\nHalt.\n")
        self.assertEqual(ents, [("CAPTAIN", []), ("JOHN CAPTAIN", [])])
        ents, _ = aliased(H + "CAPTAIN COMMANDER, the lion, watches.\n\nCOMMANDER\nLook again.\n")
        self.assertEqual(ents, [("CAPTAIN COMMANDER", []), ("COMMANDER", [])])

    def test_an_alias_claimed_by_two_introductions_binds_to_neither(self):
        ents, _ = aliased(H + 'MARA QUINN, 40s, aka "BOSS", waits.\n\nELIAS REED, 50s, also known as BOSS, nods.\n\nBOSS\nHm.\n')
        self.assertEqual(ents, [("BOSS", []), ("ELIAS REED", []), ("MARA QUINN", [])])

    def test_alias_markers_in_ordinary_prose_are_not_aliases(self):
        # "called" as a verb, outside any introduction line, binds nothing
        ents, _ = aliased(H + "MARA QUINN, 40s, waits.\n\nShe called out to BEN across the sand.\n\nBEN\nWhat?\n")
        self.assertEqual(ents, [("BEN", []), ("MARA QUINN", [])])

    def test_a_middle_word_is_not_evidence(self):
        ents, _ = aliased(H + "MARA QUINN SMITH, 40s, a manager, waits.\n\nQUINN\nHello.\n")
        self.assertEqual(ents, [("MARA QUINN SMITH", []), ("QUINN", [])])

    def test_similar_surnames_do_not_merge(self):
        ents, _ = aliased(H + "MARA QUINN, 40s, a manager, waits.\n\nQUINNE\nHello.\n")
        self.assertEqual(ents, [("MARA QUINN", []), ("QUINNE", [])])


class IdentityOrderIndependenceTests(unittest.TestCase):
    """§012: the evidence is document-wide, so order cannot change identity."""

    def test_surname_cue_before_the_introduction(self):
        a, _ = aliased(H + "QUINN\nBack.\n\nMARA QUINN, 40s, the harbor manager, waits.\n")
        b, _ = aliased(H + "MARA QUINN, 40s, the harbor manager, waits.\n\nQUINN\nBack.\n")
        self.assertEqual(a, b)
        self.assertEqual(a, [("MARA QUINN", ["QUINN"])])

    def test_nickname_cue_before_the_introduction(self):
        a, _ = aliased(H + 'THE QUEEN\nOne.\n\nMARA QUINN, 40s, aka "THE QUEEN", waits.\n')
        b, _ = aliased(H + 'MARA QUINN, 40s, aka "THE QUEEN", waits.\n\nTHE QUEEN\nOne.\n')
        self.assertEqual(a, b)
        self.assertEqual(a, [("MARA QUINN", ["THE QUEEN"])])


class IdentityResidualTests(unittest.TestCase):
    """Pinned as residual (§023): the link needs semantics the parser does not have."""

    def test_later_identified_generic_role_is_not_linked_RESIDUAL(self):
        # "the woman" <-> "WOMAN" is a semantic equation, not structural evidence. BLOCKED BY INSUFFICIENT EVIDENCE.
        ents, _ = aliased(H + "A WOMAN in a raincoat watches.\n\nWOMAN\nNot yet.\n\nThe woman, MARA QUINN, 40s, lowers her hood.\n")
        self.assertEqual(ents, [("MARA QUINN", []), ("WOMAN", [])])

    def test_parenthetical_cue_alias_is_not_a_convention_RESIDUAL(self):
        # a non-extension parenthetical on a cue has no standard meaning; it is not treated as an alias
        ents, _ = aliased(H + "MARA QUINN, 40s, waits.\n\nTHE STRANGER (MARA)\nNot yet.\n")
        self.assertNotIn(("MARA QUINN", ["THE STRANGER"]), ents)
