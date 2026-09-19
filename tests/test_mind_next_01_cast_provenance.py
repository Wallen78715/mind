"""MIND-NEXT-01 — slice 1: CAST PROVENANCE.

Invariant: an entity's provenance derivation names every kind of evidence that made the name a character in
that scene (cue line(s); introduction form and line), names how an alias resolved and through what, and
NEVER names evidence that does not exist. Before this slice every CHARACTER entity — including a silent,
introduced-only one — was persisted as 'character cue in S1'.

All fixtures synthetic (§017 of REPAIR-03 carried forward). Nothing here touches MU-REALFILM-02 §4.
"""
import os
import tempfile
import unittest

from mind_universe.platform import MindPlatform

H = "INT. ROOM - DAY\n\n"


def cast(text):
    tmp = tempfile.mkdtemp(prefix="mu-next01-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "f")
    rep = P.ingest(text, fmt="fountain", name="t.fountain")
    ents = {e["display_name"]: e for e in P.universe._load("entities").values() if e["kind"] == "CHARACTER" and not e["retired"]}
    return ents, rep, P


class CastProvenanceTests(unittest.TestCase):

    def test_precondition_the_old_derivation_was_the_same_for_everyone(self):
        # §016-style self-check: the invariant is meaningful only if derivations now differ by evidence.
        ents, _, _ = cast(H + "CAPTAIN COMMANDER, the lion, watches.\n\nNIA, 11, sharp-eyed, follows.\n\nNIA\nHe's here.\n")
        self.assertNotEqual(ents["CAPTAIN COMMANDER"]["provenance"]["derivation"], ents["NIA"]["provenance"]["derivation"])

    def test_a_silent_introduced_character_is_not_said_to_have_a_cue(self):
        ents, _, _ = cast(H + "CAPTAIN COMMANDER, the lion, watches the door.\n\nNIA\nHe's here.\n")
        d = ents["CAPTAIN COMMANDER"]["provenance"]["derivation"]
        self.assertIn("introduced in S1 at line 3 (INTRO_LINE_INITIAL", d)
        self.assertIn("the lion, watches the door.", d)
        self.assertNotIn("cue", d)

    def test_a_cue_only_character_is_not_said_to_be_introduced(self):
        ents, _, _ = cast(H + "A beat.\n\nNIA\nHe's here.\n")
        d = ents["NIA"]["provenance"]["derivation"]
        self.assertIn("character cue in S1 at line 5", d)
        self.assertNotIn("introduced", d)

    def test_both_kinds_of_evidence_are_both_named(self):
        ents, _, _ = cast(H + "NIA, 11, sharp-eyed, follows his gaze.\n\nNIA\nHe's here.\n")
        d = ents["NIA"]["provenance"]["derivation"]
        self.assertIn("character cue in S1 at line 5", d)
        self.assertIn("introduced in S1 at line 3 (INTRO_LINE_INITIAL", d)

    def test_an_alias_resolution_names_the_alias_the_kind_and_the_introduction(self):
        ents, rep, _ = cast(H + "QUINN\nQuiet.\n\nMARA QUINN, 40s, the harbor manager, enters.\n")
        e = ents["MARA QUINN"]
        d = e["provenance"]["derivation"]
        self.assertIn("character cue 'QUINN' in S1 at line 3", d)
        self.assertIn("'QUINN' resolved to 'MARA QUINN' as NAME_VARIANT of the introduction in S1 at line 6", d)
        self.assertEqual(e["alias_kinds"], {"QUINN": "NAME_VARIANT"})
        self.assertIn("'QUINN' resolved to 'MARA QUINN' as NAME_VARIANT", e["alias_evidence"]["QUINN"])
        self.assertEqual(rep["name_aliases_applied"][0]["kind"], "NAME_VARIANT")
        self.assertEqual(rep["name_aliases_applied"][0]["evidence"], e["alias_evidence"]["QUINN"])

    def test_a_nickname_alias_carries_its_own_evidence(self):
        ents, _, _ = cast(H + 'MARA QUINN, 40s, aka "THE QUEEN", waits.\n\nTHE QUEEN\nBack.\n')
        e = ents["MARA QUINN"]
        self.assertEqual(e["alias_kinds"], {"THE QUEEN": "NICKNAME"})
        self.assertIn("as NICKNAME of the introduction in S1 at line 3", e["alias_evidence"]["THE QUEEN"])

    def test_the_provenance_envelope_is_unchanged_in_shape(self):
        # §008: the constitution's envelope is not extended — only the derivation text got truthful.
        ents, _, _ = cast(H + "CAPTAIN COMMANDER, the lion, watches.\n")
        self.assertEqual(sorted(ents["CAPTAIN COMMANDER"]["provenance"].keys()),
                         ["authority_level", "created_at", "derivation", "invalidation", "source_family", "source_id",
                          "source_type", "source_version", "universe_id", "valid_at", "write_back_forbidden"])
        self.assertEqual(ents["CAPTAIN COMMANDER"]["provenance"]["authority_level"], "NONE")
        self.assertTrue(ents["CAPTAIN COMMANDER"]["provenance"]["write_back_forbidden"])

    def test_alias_evidence_is_additive_and_absent_when_there_is_no_alias(self):
        ents, _, _ = cast(H + "A beat.\n\nNIA\nHe's here.\n")
        self.assertNotIn("alias_evidence", ents["NIA"])
        self.assertNotIn("alias_kinds", ents["NIA"])

    def test_evidence_in_a_later_scene_is_attributed_to_its_own_scene(self):
        ents, _, _ = cast(H + "NIA\nOne.\n\nEXT. PIER - DAY\n\nBEN, 10, curious, squints.\n\nBEN\nTwo.\n")
        self.assertIn("in S1 at line 3", ents["NIA"]["provenance"]["derivation"])
        # (line numbers counted from the fixture: heading 1, blank, NIA 3, One. 4, blank, EXT 6, blank, BEN intro 8, blank, BEN cue 10)
        self.assertIn("introduced in S2 at line 8", ents["BEN"]["provenance"]["derivation"])
        self.assertIn("character cue in S2 at line 10", ents["BEN"]["provenance"]["derivation"])


class LastBeachCastProvenanceTests(unittest.TestCase):
    """Regression artefact only (INDEPENDENCE: NONE). The ten cast members each carry their real evidence."""

    PATH = os.path.join(os.path.dirname(__file__), "..", "mega", "realfilm", "input", "last_beach_RAW.fountain")

    def test_every_cast_member_has_a_specific_truthful_derivation(self):
        with open(self.PATH, encoding="utf-8") as f:
            ents, rep, _ = cast(f.read())
        self.assertEqual(sorted(ents), ["BEN", "CAPTAIN COMMANDER", "CHILD", "ELIAS REED", "MARA QUINN", "MAYOR FINCH",
                                        "MRS. VALE", "NIA", "ODD JAN", "SAM"])
        ds = {n: e["provenance"]["derivation"] for n, e in ents.items()}
        self.assertEqual(len(set(ds.values())), 10, "every derivation is specific to its own evidence")
        self.assertIn("introduced in S", ds["MRS. VALE"])         # REPAIR-02's honorific form is now visible evidence
        self.assertIn("INTRO_APPOSITIVE_DASH", ds["MAYOR FINCH"])  # and REPAIR-02's dash form
        self.assertNotIn("introduced", ds["CHILD"])               # a bit-part with a cue only: no invented introduction
        self.assertIn("'ELIAS' resolved to 'ELIAS REED' as NAME_VARIANT", ents["ELIAS REED"]["alias_evidence"]["ELIAS"])
        self.assertIn("'MARA' resolved to 'MARA QUINN' as NAME_VARIANT", ents["MARA QUINN"]["alias_evidence"]["MARA"])


if __name__ == "__main__":
    unittest.main()
