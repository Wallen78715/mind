"""MU-REALFILM-REPAIR-01 §13 — direct tests of the repaired characterhood definition.

MU-REALFILM-01 met a real screenplay and found MIND's weakest point was not reasoning but a DEFINITION:
a character was anything that produced a dialogue cue. A silent protagonist therefore vanished, and a
clubhouse signboard joined the cast and spoke its own motto.

The repair widens characterhood to include conventional screenplay INTRODUCTIONS, and suppresses text that
display context marks as signage. It deliberately does NOT implement "all-caps in action = character": that
naive rule was measured on an 11-scene short to admit 19 phantoms (SQUEAK. / ROOOAAAR! / ACHOO. /
MOON TALENT SHOW. / TITLE CARD: / END. and the signboard itself). The discriminator is the DESCRIPTION that
follows the name, never the capitals.

Every test observes the property directly (§13), never via accidental downstream failure.
"""
import tempfile
import unittest

from mind_universe import ingest
from mind_universe.platform import MindPlatform


def cast(text, name="t.fountain"):
    P = MindPlatform(tempfile.mkdtemp(prefix="repair-"), "rep%d" % (abs(hash(text)) % 99999))
    P.ingest(text, name=name)
    return sorted(e["display_name"] for e in P.universe._load("entities").values()
                  if e["kind"] == "CHARACTER" and not e["retired"]), P


SILENT = ("INT. ROOM - DAY\n\n"
          "CAPTAIN COMMANDER, a majestic AI lion with kind eyes, stands beside the table.\n\n"
          "He opens his mouth. Nothing comes out.\n\n"
          "MILO\nCaptain! You lost your roar!\n")


class SilentCharacterTests(unittest.TestCase):
    def test_a_silent_character_introduced_in_action_becomes_a_character(self):
        """The headline repair: zero dialogue cues, still a character."""
        names, _ = cast(SILENT)
        self.assertIn("CAPTAIN COMMANDER", names,
                      "a character introduced in action with a description is still missing")

    def test_the_silent_character_has_no_dialogue_but_is_not_absent(self):
        names, P = cast(SILENT)
        lines = P.character._load("dialogue")
        speakers = {P.universe.entity(l["character"])["display_name"] for l in lines.values()}
        self.assertNotIn("CAPTAIN COMMANDER", speakers, "the silent character was given dialogue")
        self.assertIn("CAPTAIN COMMANDER", names, "silence was represented as absence")

    def test_a_dialogue_cue_still_creates_a_character(self):
        names, _ = cast(SILENT)
        self.assertIn("MILO", names)

    def test_a_silent_character_persists_across_scenes(self):
        text = (SILENT + "\nINT. HALL - DAY\n\nCaptain Commander points at the door.\n\n"
                "MILO\nThis way!\n")
        names, P = cast(text)
        self.assertIn("CAPTAIN COMMANDER", names)


class IntroductionFormTests(unittest.TestCase):
    def test_line_initial_introduction_is_recognised(self):
        p = ingest.parse_fountain("INT. A - DAY\n\nMILO, 7, fast and curious, runs in with a notebook.\n")
        forms = {(i["name"], i["form"]) for i in p["introductions"]}
        self.assertIn(("MILO", "INTRO_LINE_INITIAL"), forms)

    def test_appositive_introduction_is_recognised(self):
        """The form an earlier draft of this repair would have missed entirely."""
        p = ingest.parse_fountain(
            "INT. A - DAY\n\nAn elderly owl-librarian, PROFESSOR HOO, sleeps behind a desk.\n")
        forms = {(i["name"], i["form"]) for i in p["introductions"]}
        self.assertIn(("PROFESSOR HOO", "INTRO_APPOSITIVE"), forms)

    def test_both_forms_are_supported_together(self):
        p = ingest.parse_fountain(
            "INT. A - DAY\n\nCAPTAIN COMMANDER, a majestic AI lion, waits.\n\n"
            "A small silver fox kit, NOVA, crouches behind a stack of books.\n")
        names = {i["name"] for i in p["introductions"]}
        self.assertEqual(names, {"CAPTAIN COMMANDER", "NOVA"})

    def test_every_introduction_carries_its_evidence_form(self):
        """§4: evidence classes must be typed, never collapsed into one undifferentiated 'character'."""
        p = ingest.parse_fountain(
            "INT. A - DAY\n\nMILO, 7, fast and curious, runs in.\n\n"
            "An elderly owl-librarian, PROFESSOR HOO, sleeps.\n")
        for i in p["introductions"]:
            self.assertIn(i["form"], ("INTRO_LINE_INITIAL", "INTRO_APPOSITIVE"))
            self.assertTrue(i["description"], "an introduction was recorded without its evidencing description")


class PhantomPreventionTests(unittest.TestCase):
    """§6: the repair must not trade one missing character for nineteen ghosts."""

    def test_sign_text_does_not_become_a_character(self):
        names, _ = cast("INT. A - DAY\n\nA sign reads:\n\n"
                        "CAPTAIN COMMANDER MYSTERY AGENCY\nWE SOLVE WITH COURAGE, KINDNESS, AND CLUES.\n\n"
                        "MILO\nLook at that.\n")
        self.assertNotIn("CAPTAIN COMMANDER MYSTERY AGENCY", names)

    def test_banner_text_does_not_become_a_character(self):
        names, _ = cast("EXT. STAGE - DAY\n\nA banner reads:\n\nMOON TALENT SHOW.\n\nMILO\nIt's starting!\n")
        self.assertNotIn("MOON TALENT SHOW.", names)
        self.assertNotIn("MOON TALENT SHOW", names)

    def test_a_title_card_does_not_become_a_character(self):
        names, _ = cast("INT. A - DAY\n\nMILO\nEnd of case.\n\nTITLE CARD:\n\nCASE TWO: THE PIEPRINT PROBLEM\n")
        self.assertNotIn("CASE TWO: THE PIEPRINT PROBLEM", names)

    def test_a_sound_effect_does_not_become_a_character(self):
        names, _ = cast("INT. A - DAY\n\nHe tries again.\n\nSQUEAK.\n\nMILO\nWas that you?\n")
        for ghost in ("SQUEAK", "SQUEAK."):
            self.assertNotIn(ghost, names)

    def test_a_button_label_does_not_become_a_character(self):
        names, _ = cast("INT. A - DAY\n\nOn the wall, a big button labeled:\n\nTHINK BEFORE YOU ROAR.\n\n"
                        "MILO\nGood advice.\n")
        self.assertNotIn("THINK BEFORE YOU ROAR.", names)

    def test_the_signboard_does_not_impersonate_the_protagonist(self):
        """RFM-10, the smoking gun: shortening the sign to the character's exact name must NOT produce him."""
        names, P = cast("INT. A - DAY\n\nA sign reads:\n\nCAPTAIN COMMANDER\nWE SOLVE WITH COURAGE.\n\n"
                        "MILO\nThat's the agency.\n")
        speakers = {P.universe.entity(l["character"])["display_name"]
                    for l in P.character._load("dialogue").values()}
        self.assertNotIn("CAPTAIN COMMANDER", speakers,
                         "signage was accepted as the protagonist speaking")

    def test_the_real_lion_and_the_sign_are_not_confused(self):
        """Both present: the sign must stay display text and the introduced lion must be the character."""
        names, P = cast("INT. A - DAY\n\nA sign reads:\n\nCAPTAIN COMMANDER MYSTERY AGENCY\nWE SOLVE.\n\n"
                        "CAPTAIN COMMANDER, a majestic AI lion, waits by the door.\n\n"
                        "MILO\nCaptain!\n")
        self.assertIn("CAPTAIN COMMANDER", names)
        self.assertNotIn("CAPTAIN COMMANDER MYSTERY AGENCY", names)


class DisplayTextVisibilityTests(unittest.TestCase):
    """§11: suppressed material must remain VISIBLE, never silently dropped."""

    # NOTE ON THESE FIXTURES. A SINGLE-line sign is followed by a blank line, so it never reaches the cue
    # branch at all and simply remains ACTION — visible, and never a character. Only a MULTI-line display
    # block has the shape of "cue + dialogue", which is exactly the real screenplay's case:
    #     A sign reads:
    #     CAPTAIN COMMANDER MYSTERY AGENCY
    #     WE SOLVE WITH COURAGE, KINDNESS, AND CLUES.
    # An earlier draft of these tests used single-line signs and failed for that reason — the fixtures were
    # wrong, not the repair.

    def test_suppressed_display_text_is_reported_not_discarded(self):
        p = ingest.parse_fountain("INT. A - DAY\n\nA sign reads:\n\n"
                                  "MOON TALENT SHOW\nSTARTS AT SEVEN.\n\nMILO\nHi.\n")
        self.assertTrue(p["display_text"], "display text was dropped without a record")
        rec = p["display_text"][0]
        self.assertIn("MOON TALENT SHOW", rec["text"])
        self.assertIn("not a character cue", rec["reason"])
        self.assertTrue(rec["line"])

    def test_display_text_is_kept_in_the_scene_as_its_own_element(self):
        p = ingest.parse_fountain("INT. A - DAY\n\nA sign reads:\n\n"
                                  "MOON TALENT SHOW\nSTARTS AT SEVEN.\n\nMILO\nHi.\n")
        kinds = [e["kind"] for e in p["scenes"][0]["elements"]]
        self.assertIn("DISPLAY_TEXT", kinds, "the sign vanished from the scene entirely")

    def test_single_line_display_text_is_visible_as_display_text(self):
        """§11 — the property this test protects is VISIBILITY: a one-line all-caps sign must never vanish with no
        record. Originally it was recorded in the unparsed register with an explicit reason (MU-FINAL-01 behaviour,
        pinned here so the repair could not erode it). MIND-NEXT-02 census item 4 made the record more precise: with
        a display lead-in ('A sign reads:') the line is now display_text, not 'cue or shouted action? not guessed'.
        The visibility property is unchanged and still asserted; only the register it lands in is more truthful."""
        p = ingest.parse_fountain("INT. A - DAY\n\nA sign reads:\n\nMOON TALENT SHOW.\n\nMILO\nHi.\n")
        self.assertIn("MOON TALENT SHOW", " ".join(d["text"] for d in p["display_text"]), "a one-line sign vanished with no record at all")
        self.assertNotIn("MOON TALENT SHOW", " ".join(u["text"] for u in p["unparsed"]))
        self.assertNotIn("MOON TALENT SHOW", p["characters"])
