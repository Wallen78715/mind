"""MU-REALFILM-REPAIR-02 §010/§012/§017 — direct tests of the three repaired ingest properties.

The Last Beach run (AI-written Captain Commander material, NOT independent evidence — see
mega/realfilm/input/last_beach_RAW.PROVENANCE.txt) reproducibly exposed three parser assumptions
that were wrong:

  A. DISPLAY TEXT: "text is signage only if introduced by one of N nouns paired with one of M verbs."
     Wrong: writers introduce displayed text with any phrasing; the structural signal is the colon.
     Multi-line blocks were the dangerous shape — a single all-caps line followed by a blank line
     already fell safely to `unparsed`, but a second all-caps line read as the first line's dialogue.
  B. INTRODUCTIONS: "a name-word is bare capital letters" (so MRS. VALE could not be a name) and
     "an appositive lead-in is always separated from the name by a comma" (so -- MAYOR FINCH, was not).
  C. IDENTITY: "a character's cue string and its introduction string are unrelated strings."
     Wrong: MARA QUINN (introduction) and MARA (every cue) are one person; the parser made two, and
     — worse than an ambiguity — raised nothing.

Every property is tested on minimal synthetic Fountain FIRST (§010: "do not test only THE LAST BEACH
literals"), in both the failing direction and its negative control (§012: "attack both directions"),
and only then on the unchanged real artefact (§013).
"""
import hashlib
import os
import tempfile
import unittest

from mind_universe import ingest
from mind_universe.platform import MindPlatform

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAST_BEACH = os.path.join(REPO, "mega", "realfilm", "input", "last_beach_RAW.fountain")
LAST_BEACH_SHA256 = "ee756e7951eb0ab6a64a26e6a2d0f7da02356faadcacdaca3f9735332607786c"


def cast(text, name="t.fountain"):
    """(sorted CHARACTER display names, platform, ingest report) for a screenplay text."""
    P = MindPlatform(tempfile.mkdtemp(prefix="repair02-"), "rep%d" % (abs(hash(text)) % 99999))
    rep = P.ingest(text, name=name)
    names = sorted(e["display_name"] for e in P.universe._load("entities").values()
                   if e["kind"] == "CHARACTER" and not e["retired"])
    return names, P, rep


def parsed(text):
    return ingest.parse_fountain(text)


def read_last_beach():
    with open(LAST_BEACH, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------------------------------------------
# A. DISPLAY TEXT ≠ CHARACTER — §007 / §008
# ---------------------------------------------------------------------------------------------------
class DisplayTextTests(unittest.TestCase):
    def test_colon_led_multiline_sign_with_unlisted_verb_is_display_text(self):
        """'points toward' is in no vocabulary list; the colon is the evidence."""
        p = parsed("INT. ROOM - DAY\n\nA painted sign points toward the door:\n\nWELCOME HOME\nEVERYONE IS LATE\n\nMara enters.\n")
        self.assertEqual(p["characters"], {}, "a two-line sign became a speaking character")
        self.assertEqual([d["text"] for d in p["display_text"]], ["WELCOME HOME\nEVERYONE IS LATE"])

    def test_plural_banners_is_display_text(self):
        """'banner' was listed, 'banners' was not: a plural inconsistency, now closed for every noun."""
        p = parsed("INT. HALL - DAY\n\nBanners read:\n\nGRAND OPENING\nEST 1990\n\nMara enters.\n")
        self.assertEqual(p["characters"], {})
        self.assertEqual(len(p["display_text"]), 1)

    def test_plural_noun_without_a_colon_is_display_text_by_vocabulary_alone(self):
        """No trailing colon, so the structural rule cannot fire: this is the vocabulary path on its
        own, and the plural must be enough. (Direct killer for the pluralization mutant.)"""
        p = parsed("INT. HALL - DAY\n\nThe posters say\n\nGRAND OPENING\nEST 1990\n\nMara enters.\n")
        self.assertEqual(p["characters"], {}, "plural 'posters' was not accepted as display vocabulary")
        self.assertEqual(len(p["display_text"]), 1)

    def test_three_line_ledger_entry_stays_one_display_block(self):
        """The multi-line shape (RF2-F2's real lesson) generalised past sound effects to any text block."""
        p = parsed("INT. ARCHIVE - NIGHT\n\nA final handwritten entry:\n\nGATE JAMMED\nBYPASS OPENED\nREPAIR DEFERRED\n\nNia reads it.\n")
        self.assertEqual(p["characters"], {}, "a ledger entry became a character with two lines of 'dialogue'")
        self.assertEqual(p["display_text"][0]["text"], "GATE JAMMED\nBYPASS OPENED\nREPAIR DEFERRED")

    def test_right_noun_wrong_verb_is_still_display_text(self):
        """'card' was listed but 'added' is not a display verb; vocabulary alone would still miss this."""
        p = parsed("INT. OFFICE - DAY\n\nSomeone has added a new card beneath it:\n\nCASE 02\nPENDING\n\nHe stares.\n")
        self.assertEqual(p["characters"], {})

    def test_sign_containing_a_human_name_is_not_a_character(self):
        """§017: a sign containing a human name."""
        p = parsed("EXT. PARK - DAY\n\nA brass plaque by the gate:\n\nJOHN SMITH MEMORIAL PARK\nOPENED 1962\n\nBen reads it.\n")
        self.assertEqual(p["characters"], {}, "a name on a plaque became a person")

    def test_banner_containing_dialogue_like_text_is_not_a_character(self):
        """§017: a banner containing dialogue-like text."""
        p = parsed("INT. GYM - DAY\n\nThe banner over the door:\n\nGO TEAM\nWE BELIEVE IN YOU\n\nThe crowd cheers.\n")
        self.assertEqual(p["characters"], {})

    # -- negative controls: the fix must not cost real dialogue recognition (§012) --------------------
    def test_a_cue_after_an_ordinary_action_line_is_still_a_character(self):
        p = parsed("INT. ROOM - DAY\n\nMara steps forward.\n\nMARA\nBack from the edge.\n")
        self.assertEqual(list(p["characters"]), ["MARA"])
        self.assertEqual(p["display_text"], [])

    def test_a_cue_directly_after_a_transition_is_still_a_character(self):
        """CUT TO: ends in a colon too. TRANSITION_RE must win, or every post-transition cue is lost."""
        p = parsed("INT. ROOM - DAY\n\nMara waits.\n\nCUT TO:\n\nMARA\nStill here.\n")
        self.assertEqual(list(p["characters"]), ["MARA"], "a transition's colon suppressed the next real cue")
        self.assertEqual(p["transitions"][0]["text"], "CUT TO:")

    def test_single_line_sound_effect_still_falls_to_unparsed_not_display_not_character(self):
        """The safe pre-existing path is unchanged: one all-caps line, blank after, no lead-in colon."""
        p = parsed("INT. ROOM - DAY\n\nThe floor shudders.\n\nWHUMMMP.\n\nEveryone freezes.\n")
        self.assertEqual(p["characters"], {})
        self.assertEqual(p["display_text"], [])
        self.assertEqual([u["text"] for u in p["unparsed"]], ["WHUMMMP."])

    def test_title_card_literal_still_display_text(self):
        """Two-line block under TITLE CARD: is DISPLAY_TEXT (unchanged REPAIR-01 behaviour)."""
        p = parsed("INT. ROOM - DAY\n\nTITLE CARD:\n\nTHREE YEARS LATER\nSAME BEACH\n\nMara enters.\n")
        self.assertEqual(p["characters"], {})
        self.assertEqual(p["display_text"][0]["text"], "THREE YEARS LATER\nSAME BEACH")

    def test_single_line_display_text_was_a_pinned_residual_and_is_now_display_text(self):
        """Was `…falls_to_unparsed_RESIDUAL`: a ONE-line display block, blank line after it, never reached the cue
        branch where display context is checked, so it landed in `unparsed` — safe, visible, imprecise. Pinned by
        REPAIR-02 so that closing it would be a deliberate act. MIND-NEXT-02 (census item 4) closed it under §010:
        reproduced, narrow repair in the no-dialogue fallback, controls kept (no lead-in -> still unparsed; after a
        transition -> still unparsed), mutated. This pin is retired by that programme and now asserts the closure."""
        p = parsed("INT. ROOM - DAY\n\nTITLE CARD:\n\nTHREE YEARS LATER\n\nMara enters.\n")
        self.assertEqual(p["characters"], {})
        self.assertEqual([d["text"] for d in p["display_text"]], ["THREE YEARS LATER"])
        self.assertEqual([u["text"] for u in p["unparsed"]], [])

    def test_generic_speaker_cue_child_remains_a_character(self):
        """§010/§017: CHILD, VOICE, RADIO VOICE, BACKGROUND CHILD are real (unnamed) speakers."""
        p = parsed("EXT. BEACH - DAY\n\nA child runs up.\n\nCHILD\nI found this!\n\nA radio crackles.\n\nRADIO VOICE\nAll units.\n\nBACKGROUND CHILD\nMum!\n")
        self.assertEqual(sorted(p["characters"]), ["BACKGROUND CHILD", "CHILD", "RADIO VOICE"])


# ---------------------------------------------------------------------------------------------------
# B. INTRODUCTION FORMS — §005 / §009
# ---------------------------------------------------------------------------------------------------
def intro_names(text):
    return [(i["name"], i["form"]) for i in parsed(text)["introductions"]]


class IntroductionFormTests(unittest.TestCase):
    def test_honorific_with_period_is_an_introduction(self):
        self.assertEqual(intro_names("INT. ARCHIVE - DAY\n\nMRS. VALE, 60s, the archivist, looks up from her desk.\n"),
                         [("MRS. VALE", "INTRO_LINE_INITIAL")])

    def test_other_honorifics(self):
        for line, name in (("DR. VALE, the physician, checks the wound quickly.", "DR. VALE"),
                           ("MR. O'NEIL, the caretaker, locks the gate.", "MR. O'NEIL"),
                           ("PROF. AMARA OKONKWO, 50s, a coastal historian, unrolls a map.", "PROF. AMARA OKONKWO")):
            self.assertEqual(intro_names("INT. ROOM - DAY\n\n%s\n" % line), [(name, "INTRO_LINE_INITIAL")], line)

    def test_honorific_introduction_and_honorific_cue_are_one_entity(self):
        """The introduction string and the cue string are identical, so no alias logic is even needed."""
        names, P, rep = cast("INT. ARCHIVE - DAY\n\nMRS. VALE, 60s, the archivist, looks up.\n\nMRS. VALE\nCan I help you?\n")
        self.assertEqual(names, ["MRS. VALE"])
        self.assertEqual(rep["characters_created"], ["MRS. VALE"])

    def test_dash_before_name_comma_after_is_an_introduction(self):
        self.assertEqual(intro_names("INT. HALL - DAY\n\nAn older man pushes through the crowd -- MAYOR FINCH, immaculate even on sand.\n"),
                         [("MAYOR FINCH", "INTRO_APPOSITIVE_DASH")])

    def test_unicode_em_dash_and_en_dash_variants(self):
        for dash in ("\u2014", "\u2013"):
            self.assertEqual(intro_names("INT. HALL - DAY\n\nA tall woman steps off the boat %s CAPTAIN REYES, wind-burned and calm.\n" % dash),
                             [("CAPTAIN REYES", "INTRO_APPOSITIVE_DASH")], repr(dash))

    def test_existing_forms_unchanged(self):
        """Regression: the two REPAIR-01 forms, including hyphens inside the lead-in."""
        self.assertEqual(intro_names("INT. ROOM - DAY\n\nNIA, 11, sharp-eyed and patient, follows his gaze.\n"), [("NIA", "INTRO_LINE_INITIAL")])
        self.assertEqual(intro_names("INT. ROOM - DAY\n\nA LOCAL FISHERMAN, ODD JAN, mutters to anyone who will listen.\n"), [("ODD JAN", "INTRO_APPOSITIVE")])
        self.assertEqual(intro_names("INT. ROOM - DAY\n\nA well-known captain enters, JOHN SMITH, tired.\n"), [("JOHN SMITH", "INTRO_APPOSITIVE")])

    def test_dash_both_sides_no_comma_was_a_pinned_residual_and_is_now_matched(self):
        """Was `..._RESIDUAL`: characterisation of a KNOWN, UNCLAIMED gap (RF2-F3) — dash on both sides,
        no comma to anchor the name against — recorded by REPAIR-02 so that closing it would be a
        deliberate act, not an accident. MU-REALFILM-REPAIR-03 §008 closed it deliberately
        (INTRO_LINE_INITIAL_DASH, description-anchored like every other form); this pin is retired by
        that programme and now asserts the closure. Retirement recorded in the REPAIR-03 commit."""
        self.assertEqual(intro_names("INT. ROOM - DAY\n\nHALE -- a weathered detective -- lights a cigarette.\n"), [("HALE", "INTRO_LINE_INITIAL_DASH")])

    def test_all_caps_action_is_still_not_an_introduction(self):
        """§012: no repair by 'arbitrary capitals = character'."""
        self.assertEqual(intro_names("INT. ROOM - DAY\n\nTHE WHOLE ROOM GOES SILENT.\n\nSHE SCREAMS, LOUD AND LONG, INTO THE NIGHT.\n"), [])


# ---------------------------------------------------------------------------------------------------
# C. CHARACTER IDENTITY — §004 / §009
# ---------------------------------------------------------------------------------------------------
INTRO_FIRST = ("INT. DOCK - DAY\n\nMARA QUINN, 40s, the harbor manager, checks a clipboard.\n\n"
               "MARA\nBack from the edge.\n\nMARA\nNobody steps inside the line.\n")
CUE_FIRST = ("INT. DOCK - DAY\n\nMARA\nBack from the edge.\n\n"
             "MARA QUINN, 40s, the harbor manager, checks a clipboard.\n\nMARA\nStill here.\n")


class IdentityTests(unittest.TestCase):
    def test_full_name_introduction_then_first_name_cues_is_one_person(self):
        names, P, rep = cast(INTRO_FIRST)
        self.assertEqual(names, ["MARA QUINN"], "the introduction and the cue became two people")
        # MIND-NEXT-01 slice 1 added kind+evidence to this record; the REPAIR-02 invariant is the projection below.
        self.assertEqual([{k: a[k] for k in ("short", "full", "scene")} for a in rep["name_aliases_applied"]],
                         [{"short": "MARA", "full": "MARA QUINN", "scene": "S1"}])

    def test_first_name_cue_before_the_introduction_is_the_same_one_person(self):
        """§009 DIALOGUE CUE BEFORE FORMAL INTRODUCTION: order in screen time must not change identity."""
        names, P, rep = cast(CUE_FIRST)
        self.assertEqual(names, ["MARA QUINN"])
        self.assertEqual(rep["characters_created"], ["MARA QUINN"])

    def test_the_short_name_is_a_recorded_alias_that_resolves(self):
        names, P, rep = cast(INTRO_FIRST)
        full = P.universe.resolve_name("MARA QUINN"); short = P.universe.resolve_name("MARA")
        self.assertEqual((full["resolution"], short["resolution"]), ("UNIQUE", "UNIQUE"))
        self.assertEqual(full["candidates"], short["candidates"], "MARA and MARA QUINN resolve to different ids")
        ent = P.universe.entity(short["candidates"][0])
        self.assertIn("MARA", ent["aliases"])
        self.assertEqual(ent.get("alias_kinds", {}).get("MARA"), "NAME_VARIANT")

    def test_dialogue_spoken_under_the_short_cue_belongs_to_the_full_entity(self):
        names, P, rep = cast(INTRO_FIRST)
        eid = P.universe.resolve_name("MARA QUINN")["candidates"][0]
        spoken = sorted(l["text"] for l in P.character._load("dialogue").values() if l["character"] == eid)
        self.assertEqual(spoken, ["Back from the edge.", "Nobody steps inside the line."])
        self.assertEqual(rep["lines"], 2)

    def test_two_people_sharing_a_first_name_stay_distinct_and_bare_first_name_is_not_merged(self):
        """§004/§017 the control this repair was built against: MARY must not silently pick one."""
        names, P, rep = cast("INT. PARTY - DAY\n\nMARY CHEN, 30s, an engineer, waves.\n\nMARY OSEI, 40s, a doctor, waves back.\n\nMARY\nHi!\n")
        self.assertEqual(names, ["MARY", "MARY CHEN", "MARY OSEI"], "an ambiguous short name was merged into someone")
        self.assertEqual(rep["name_aliases_applied"], [])

    def test_john_smith_and_john_jones_plus_bare_john(self):
        names, P, rep = cast("INT. BAR - NIGHT\n\nJOHN SMITH, 50s, a bartender, polishes a glass.\n\nJOHN JONES, 20s, a regular, sits.\n\nJOHN\nThe usual.\n")
        self.assertEqual(names, ["JOHN", "JOHN JONES", "JOHN SMITH"])

    def test_a_role_word_is_never_treated_as_a_first_name(self):
        """§017 'CAPTAIN as another distinct role': CAPTAIN COMMANDER is the only introduced CAPTAIN,
        yet a bare CAPTAIN cue is a ship's captain, not him. Title ≠ first name."""
        names, P, rep = cast("EXT. DECK - DAY\n\nCAPTAIN COMMANDER, a majestic lion in a lifeguard hat, scans the horizon.\n\n"
                             "A grizzled sailor takes the wheel.\n\nCAPTAIN\nHold her steady.\n\nCAPTAIN COMMANDER\nAgreed.\n")
        self.assertEqual(names, ["CAPTAIN", "CAPTAIN COMMANDER"], "the ship's captain was merged into Captain Commander")
        self.assertEqual(rep["name_aliases_applied"], [])

    def test_similar_but_different_first_words_do_not_merge(self):
        """§009 SIMILAR NAMES: MARA is not a prefix of MARIA; whole-word only, never substring."""
        names, P, rep = cast("INT. ROOM - DAY\n\nMARIA QUINN, 40s, a harbor manager, waits.\n\nMARA\nHello?\n")
        self.assertEqual(names, ["MARA", "MARIA QUINN"])

    def test_single_word_introductions_are_untouched(self):
        names, P, rep = cast("INT. ROOM - DAY\n\nNIA, 11, sharp-eyed and patient, follows his gaze.\n\nNIA\nThree.\n")
        self.assertEqual(names, ["NIA"])
        self.assertEqual(rep["name_aliases_applied"], [])

    def test_alias_map_is_computed_from_introductions_only(self):
        """Unit view of the rule: exactly-one owner, whole word, not a role word. MU-REALFILM-REPAIR-03 §010
        extended the rule from first words to first-OR-last words with uniqueness over the union; the
        REPAIR-02 behaviour is unchanged (MARA/ELIAS resolve; MARY shared -> excluded; CAPTAIN a role ->
        excluded) and surnames now resolve too (CHEN/OSEI are each unique as last words; COMMANDER is a rank)."""
        intros = [{"name": "MARA QUINN"}, {"name": "ELIAS REED"}, {"name": "MARY CHEN"}, {"name": "MARY OSEI"},
                  {"name": "CAPTAIN COMMANDER"}, {"name": "NIA"}]
        self.assertEqual(ingest._short_name_aliases(intros),
                         {"MARA": "MARA QUINN", "QUINN": "MARA QUINN", "ELIAS": "ELIAS REED", "REED": "ELIAS REED",
                          "CHEN": "MARY CHEN", "OSEI": "MARY OSEI"})

    def test_a_second_ingest_of_a_new_draft_still_resolves_the_alias(self):
        """The alias is persisted on the entity, so a later draft's MARA cue resolves, not re-creates."""
        names, P, rep = cast(INTRO_FIRST, name="dock.fountain")
        rep2 = P.ingest(INTRO_FIRST + "\nMARA\nOne more thing.\n", name="dock.fountain")
        self.assertEqual(rep2["characters_created"], [])
        self.assertEqual(rep2["characters_resolved"], ["MARA QUINN"])


# ---------------------------------------------------------------------------------------------------
# D. THE REAL ARTEFACT, UNCHANGED — §013 (NOT independent evidence; see PROVENANCE file)
# ---------------------------------------------------------------------------------------------------
@unittest.skipUnless(os.path.exists(LAST_BEACH), "last_beach_RAW.fountain not present")
class LastBeachRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(LAST_BEACH, "rb") as f:
            raw = f.read()
        if hashlib.sha256(raw).hexdigest() != LAST_BEACH_SHA256:
            raise unittest.SkipTest("last_beach_RAW.fountain has been modified; §003 forbids editing the artefact")
        cls.names, cls.P, cls.rep = cast(raw.decode("utf-8"), name="last_beach_RAW.fountain")

    def test_no_display_text_became_a_character(self):
        for phantom in ("THE LAST BEACH", "THE LAST BEACH FESTIVAL", "CULVERT 3 - WEST GATE JAMMED.", "CASE 02"):
            self.assertNotIn(phantom, self.names, phantom)

    def test_the_two_split_identities_are_one_person_each(self):
        self.assertNotIn("MARA", self.names); self.assertIn("MARA QUINN", self.names)
        self.assertNotIn("ELIAS", self.names); self.assertIn("ELIAS REED", self.names)
        self.assertEqual(sorted((a["short"], a["full"]) for a in self.rep["name_aliases_applied"]),
                         [("ELIAS", "ELIAS REED"), ("MARA", "MARA QUINN")])

    def test_the_real_cast_derived_from_structure_is_exactly_present(self):
        """§013: expected entities derived from the screenplay's own cues and introductions, not from a
        target count. Ten people speak or are introduced; ten and only ten are represented."""
        self.assertEqual(self.names, ["BEN", "CAPTAIN COMMANDER", "CHILD", "ELIAS REED", "MARA QUINN",
                                      "MAYOR FINCH", "MRS. VALE", "NIA", "ODD JAN", "SAM"])

    def test_the_two_previously_missed_introductions_are_now_evidenced(self):
        forms = {i["name"]: i["form"] for i in ingest.parse_fountain(read_last_beach())["introductions"]}
        self.assertEqual(forms.get("MRS. VALE"), "INTRO_LINE_INITIAL")
        self.assertEqual(forms.get("MAYOR FINCH"), "INTRO_APPOSITIVE_DASH")

    def test_signage_is_visible_as_display_text_not_dropped(self):
        p = ingest.parse_fountain(read_last_beach())
        firsts = [d["text"].splitlines()[0] for d in p["display_text"]]
        for expected in ("THE LAST BEACH", "THE LAST BEACH FESTIVAL", "CULVERT 3 - WEST GATE JAMMED.", "CASE 02"):
            self.assertIn(expected, firsts, "%s is neither a character nor visible display text" % expected)

    def test_no_ambiguity_was_swallowed(self):
        self.assertEqual(self.rep["ambiguous_names"], [])


if __name__ == "__main__":
    unittest.main()
