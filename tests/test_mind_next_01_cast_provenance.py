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


# ---------------------------------------------------------------------------------------------------
# Slice 2 — the evidence reaches the operator: workstation character page and CLI (§019)
# ---------------------------------------------------------------------------------------------------
import io
import json
import re
import shutil
import subprocess
import sys

from mind_workstation.app import create_app
from mind_workstation import queries as q

SCRIPT = (b"INT. CLUBHOUSE - DAY\n\nCAPTAIN COMMANDER, the lion, watches the door.\n\n"
          b"MARA QUINN, 40s, aka \"THE QUEEN\", waits.\n\nTHE QUEEN\nQuiet.\n\nCHILD\nCaptain!\n")


class WhyCharacterSurfaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-next01-ws-")
        self.app = create_app(workstation_home=self.tmp)
        self.c = self.app.test_client()
        r = self.c.post("/projects/new", data={"name": "p", "screenplay": (io.BytesIO(SCRIPT), "p.fountain")},
                        content_type="multipart/form-data")
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]
        page = self.c.get("/projects/%s/characters" % self.pid).data.decode()
        self.ids = {name: cid for cid, name in re.findall(r'/characters/(ent_[a-f0-9]+)">([^<]+)<', page)}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _platform(self):
        # the repository's own idiom (tests/test_mu_workstation_app.py): registry record -> MindPlatform
        from mind_universe.platform import MindPlatform
        from mind_workstation.projects import ProjectRegistry
        rec = ProjectRegistry().get(self.pid)
        return MindPlatform(rec["runtime_root"], rec["project_id"])

    def _card(self, name):
        d = self.c.get("/projects/%s/characters/%s" % (self.pid, self.ids[name])).data.decode()
        m = re.search(r'id="why-character">(.*?)</div>', d, re.S)
        self.assertIsNotNone(m, "the page has no why-character card")
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1))).replace("&#39;", "'").replace("&#34;", '"')

    def test_a_silent_character_page_says_introduced_and_never_cue(self):
        card = self._card("CAPTAIN COMMANDER")
        self.assertIn("introduced in S1 at line 3 (INTRO_LINE_INITIAL", card)
        self.assertNotIn("cue", card)
        self.assertIn("nothing inferred on this page", card)

    def test_a_nicknamed_character_page_lists_the_alias_with_kind_and_evidence(self):
        card = self._card("MARA QUINN")
        self.assertIn("Also answers to:", card)
        # TEST DEFECT found by the SHA-bound campaign (§016/§025): the evidence clause also appears in the derivation
        # paragraph above the list, so asserting it anywhere in the card did not observe the alias LIST's evidence
        # and mn1_why_query_drops_alias_evidence survived everything but the anchor test. Assert on the list segment.
        alias_list = card.split("Also answers to:", 1)[1]
        self.assertIn("THE QUEEN NICKNAME", alias_list)
        self.assertIn("'THE QUEEN' resolved to 'MARA QUINN' as NICKNAME of the introduction in S1 at line 5", alias_list)
        self.assertNotIn("no evidence recorded for this alias", alias_list)

    def test_a_cue_only_character_page_has_no_alias_section_and_no_invented_introduction(self):
        card = self._card("CHILD")
        self.assertIn("character cue in S1 at line 10", card)
        self.assertNotIn("introduced", card)
        self.assertNotIn("Also answers to", card)

    def test_the_card_reads_the_persisted_entity_not_the_ingest_report(self):
        # the query is a pure read of the Universe; the transient report is long gone by page time
        P = self._platform()
        why = q.why_character(P, self.ids["MARA QUINN"])
        self.assertEqual(why["truth"], "OBSERVATION")
        self.assertEqual(why["derivation"], P.universe.entity(self.ids["MARA QUINN"])["provenance"]["derivation"])
        self.assertEqual(why["aliases"][0]["kind"], "NICKNAME")
        self.assertEqual(why["aliases"][0]["evidence"], P.universe.entity(self.ids["MARA QUINN"])["alias_evidence"]["THE QUEEN"])
        self.assertEqual(why["source"]["source_type"], "SCREENPLAY")

    def test_an_entity_without_recorded_evidence_says_unrecorded_rather_than_inventing(self):
        P = self._platform()
        ents = P.universe._load("entities")
        cid = self.ids["CHILD"]
        ents[cid]["provenance"].pop("derivation", None)           # simulate an entity persisted before this programme
        ents[cid]["aliases"] = ["KID"]                              # an alias with no kind and no evidence recorded
        P.universe._save("entities", ents)
        why = q.why_character(P, cid)
        self.assertEqual(why["derivation"], "UNRECORDED")
        self.assertEqual(why["aliases"], [{"alias": "KID", "kind": "UNRECORDED", "evidence": None}])
        card = self._card("CHILD")
        self.assertIn("UNRECORDED", card)
        self.assertIn("no evidence recorded for this alias", card)


class WhyCharacterCLITests(unittest.TestCase):
    def test_characters_report_carries_derivation_and_alias_evidence(self):
        root = tempfile.mkdtemp(prefix="mu-next01-cli-")
        cli = lambda *a: subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "..", "scripts", "mu_cli.py"), *a],
                                        capture_output=True, text=True, check=True).stdout
        cli("init", "--root", root, "--universe", "u")
        path = os.path.join(root, "s.fountain")
        with open(path, "w") as f:
            f.write("INT. ROOM - DAY\n\nCAPTAIN COMMANDER, the lion, watches.\n\nQUINN\nQuiet.\n\nMARA QUINN, 40s, waits.\n")
        cli("ingest", "--root", root, "--universe", "u", "--file", path)
        out = json.loads(cli("report", "--root", root, "--universe", "u", "--kind", "characters"))
        by = {c["display_name"]: c for c in out["characters"]}
        self.assertEqual(out["truth"], "OBSERVATION")
        self.assertIn("introduced in S1 at line 3", by["CAPTAIN COMMANDER"]["derivation"])
        self.assertNotIn("cue", by["CAPTAIN COMMANDER"]["derivation"])
        self.assertEqual(by["MARA QUINN"]["alias_kinds"], {"QUINN": "NAME_VARIANT"})
        self.assertIn("as NAME_VARIANT of the introduction in S1 at line 8", by["MARA QUINN"]["alias_evidence"]["QUINN"])
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------------------------------
# Slice 3 — what ingest saw but did not make canon reaches the operator (demoted blocks, display text)
# ---------------------------------------------------------------------------------------------------
OBS_SCRIPT = (b"INT. ROOM - DAY\n\nA painted sign points toward the door:\n\nWELCOME HOME\nEVERYONE IS LATE\n\n"
              b"Silence.\n\nTHUD THUD\nTHUD.\n\nGUARD\nHALT.\n\nWHUMMMP.\n\nNIA\nWe should go.\n")


class IngestObservationsSurfaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-next01-obs-")
        self.app = create_app(workstation_home=self.tmp)
        self.c = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _import(self, content, name="p"):
        r = self.c.post("/projects/new", data={"name": name, "screenplay": (io.BytesIO(content), "p.fountain")},
                        content_type="multipart/form-data")
        return r.headers["Location"].rsplit("/", 1)[-1]

    def _card(self, pid):
        d = self.c.get("/projects/%s" % pid).data.decode()
        m = re.search(r'id="ingest-observations">(.*?)</div>', d, re.S)
        self.assertIsNotNone(m)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1))).replace("&mdash;", "-")

    def test_the_report_now_carries_display_text(self):
        _, rep, _ = cast(OBS_SCRIPT.decode())
        self.assertEqual([d["text"] for d in rep["display_text"]], ["WELCOME HOME\nEVERYONE IS LATE"])
        self.assertEqual(rep["display_text"][0]["line"], 5)

    def test_demoted_blocks_are_shown_with_the_parsers_own_reason(self):
        card = self._card(self._import(OBS_SCRIPT))
        self.assertIn("3 not treated as speakers", card)
        self.assertIn("line 10: THUD THUD / THUD. - all-caps block with only all-caps lines after it", card)
        self.assertIn("line 13: GUARD / HALT.", card)                      # REPAIR-03's accepted limitation, now visible
        self.assertIn("line 16: WHUMMMP. - all-caps line with no dialogue after it", card)
        self.assertIn("nothing here is canon and nothing was inferred", card)

    def test_display_text_is_shown_as_signage_never_a_speaker(self):
        card = self._card(self._import(OBS_SCRIPT))
        self.assertIn("1 display text", card)
        self.assertIn("line 5: WELCOME HOME / EVERYONE IS LATE", card)

    def test_observations_are_in_line_order(self):
        card = self._card(self._import(OBS_SCRIPT))
        self.assertLess(card.index("line 10:"), card.index("line 13:"))
        self.assertLess(card.index("line 13:"), card.index("line 16:"))

    def test_observations_persist_in_the_registry_not_the_report(self):
        from mind_workstation.projects import ProjectRegistry
        pid = self._import(OBS_SCRIPT)
        rec = ProjectRegistry().get(pid)
        obs = rec["ingest_observations"]
        self.assertEqual(obs["truth"], "OBSERVATION")
        self.assertEqual(len(obs["unparsed"]), 3)
        self.assertEqual(len(obs["display_text"]), 1)
        self.assertEqual(len(obs["source_version"]), 64)

    def test_a_clean_screenplay_records_zero_observations_not_nothing(self):
        card = self._card(self._import(b"INT. ROOM - DAY\n\nNIA\nWe should go.\n"))
        self.assertIn("0 not treated as speakers", card)
        self.assertIn("0 display text", card)

    def test_a_project_imported_before_this_programme_says_so(self):
        from mind_workstation.projects import ProjectRegistry
        pid = self._import(OBS_SCRIPT)
        reg = ProjectRegistry(); data = reg._load(); data[pid].pop("ingest_observations"); reg._save(data)
        card = self._card(pid)
        self.assertIn("No ingest observations on record", card)

    def test_a_new_draft_replaces_the_observations_for_the_new_source_version(self):
        from mind_workstation.projects import ProjectRegistry
        pid = self._import(OBS_SCRIPT)
        v1 = ProjectRegistry().get(pid)["ingest_observations"]["source_version"]
        r = self.c.post("/projects/%s/draft" % pid, data={"screenplay": (io.BytesIO(b"INT. ROOM - DAY\n\nNIA\nWe should go.\n"), "p2.fountain")},
                        content_type="multipart/form-data", headers={"Host": "127.0.0.1", "Origin": "http://127.0.0.1"})
        self.assertIn(r.status_code, (200, 302), r.data[:200])
        obs = ProjectRegistry().get(pid)["ingest_observations"]
        self.assertNotEqual(obs["source_version"], v1)
        self.assertEqual(obs["unparsed"], [])
