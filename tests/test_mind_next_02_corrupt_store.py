"""MIND-NEXT-02 census items 1, 2 and 10 — a corrupt governed store must produce the INTENDED refusal (§015):
'this store is unreadable', not a generic server error, not 'not found', not a raw id shown as if the entity were
merely unknown, not 'scene not registered', not 'unknown story time'. Positive-failure tests: every case corrupts a real
store file and requires the specific refusal. Synthetic fixtures."""
import glob
import io
import os
import re
import shutil
import tempfile
import unittest

from mind_universe import ownership
from mind_universe.film_mind import FilmMindError
from mind_universe.platform import MindPlatform
from mind_universe.universe import UnknownEntity
from mind_workstation import queries as q
from mind_workstation.app import create_app
from mind_workstation.projects import ProjectRegistry

SCRIPT = b"INT. ROOM - DAY\n\nNIA\nWe should go.\n\nBEN\nNo.\n"


def corrupt(root, store_basename):
    files = [f for f in glob.glob(os.path.join(root, "**", "*.json"), recursive=True) if os.path.basename(f) == store_basename]
    assert files, store_basename
    with open(files[0], "w") as f:
        f.write("{ this is not json")
    return files[0]


class StoreLayerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-n02-store-")
        self.P = MindPlatform(os.path.join(self.tmp, "rt"), "f")
        self.P.ingest(SCRIPT.decode(), fmt="fountain", name="t.fountain")
        self.eid = next(e["entity_id"] for e in self.P.universe._load("entities").values() if e["kind"] == "CHARACTER")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_a_corrupt_store_raises_CorruptStore_naming_the_store_and_the_cause(self):
        path = corrupt(self.tmp, "entities.json")
        with self.assertRaises(ownership.CorruptStore) as cm:
            self.P.universe.entity(self.eid)
        self.assertEqual(cm.exception.path, path)
        self.assertIn("unreadable", str(cm.exception))
        self.assertIn("JSONDecodeError", str(cm.exception))

    def test_a_missing_store_still_returns_the_default_not_an_error(self):
        # the pre-existing contract: absent file -> default. Only a PRESENT-but-unreadable file is corrupt.
        self.assertIsNone(self.P.universe.store.read_json("nothing-here.json"))
        self.assertEqual(self.P.universe.store.read_json("nothing-here.json", {}), {})

    def test_entity_name_helper_falls_back_only_for_an_unknown_id(self):
        self.assertEqual(q._entity_name(self.P, "ent_000000000000"), "ent_000000000000")   # unknown: the documented fallback
        corrupt(self.tmp, "entities.json")
        with self.assertRaises(ownership.CorruptStore):
            q._entity_name(self.P, self.eid)                                                 # corrupt: never masked as 'unknown'

    def test_shotlist_scene_check_does_not_call_corruption_unregistered(self):
        # the real path: a shot-list row referencing a scene; a MISSING scene is reported 'not registered' (kept),
        # a CORRUPT scene store must propagate — not be recorded as 'scene not registered'.
        from mind_universe import ingest_shotlist as igs
        ing = igs.ShotlistIngestor(self.P.universe, self.P.film, self.P.camera, self.P.audit, evidence_registry=self.P.evidence)
        mapping = {k: k for k in igs.REQUIRED_FIELDS}
        header = ",".join(igs.REQUIRED_FIELDS)
        rep = ing.ingest(header + "\nS999," + ",".join("X" for _ in igs.REQUIRED_FIELDS[1:]) + "\n", name="sl.csv", mapping=mapping)
        self.assertTrue(any("not registered" in u["reason"] for u in rep["unparsed"]))   # missing scene: the documented reason
        corrupt(self.tmp, "scenes.json")
        with self.assertRaises(ownership.CorruptStore):
            ing.ingest(header + "\nS1," + ",".join("X" for _ in igs.REQUIRED_FIELDS[1:]) + "\n", name="sl.csv", mapping=mapping)

    def test_production_story_time_does_not_read_corruption_as_unknown_time(self):
        # continuity_report reads each observed scene's story time; a MISSING scene reads as unknown time (the
        # MU-PRODUCTION-01 contract, kept), a CORRUPT scene store must propagate — not read as 'unknown time'.
        from mind_universe.epistemic import make_provenance
        prov = make_provenance("script:v1", "SCRIPT", self.P.universe.universe_id, "v1", "read")   # the M6 tests' own idiom
        self.P.production.observe_attribute(self.eid, "S1", "COSTUME", "blue coat", "cont:1", prov)
        self.P.production.continuity_report()                      # healthy: no error
        corrupt(self.tmp, "scenes.json")
        with self.assertRaises(ownership.CorruptStore):
            self.P.production.continuity_report()

    def test_production_story_time_does_not_read_a_malformed_scene_record_as_unknown_time(self):
        # TEST GAP found by the SHA-bound campaign (§040): a corrupt scenes STORE propagates from a later un-guarded read
        # as well, so widening this except back to Exception was invisible to the corrupt-store test — vacuous for that
        # property. The property the narrowed except actually governs is a scene RECORD that exists but is malformed:
        # under the old catch-all its KeyError read as 'unknown story time'; it must propagate.
        import json as _json
        from mind_universe.epistemic import make_provenance
        prov = make_provenance("script:v1", "SCRIPT", self.P.universe.universe_id, "v1", "read")
        self.P.production.observe_attribute(self.eid, "S1", "COSTUME", "blue coat", "cont:1", prov)
        path = [f for f in glob.glob(os.path.join(self.tmp, "**", "scenes.json"), recursive=True)][0]
        d = _json.load(open(path)); k = next(iter(d)); d[k].pop("story_time"); _json.dump(d, open(path, "w"))
        with self.assertRaises(KeyError):
            self.P.production.continuity_report()


class OperatorRefusalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-n02-ws-")
        self.app = create_app(workstation_home=self.tmp)
        self.app.logger.disabled = True
        self.c = self.app.test_client()
        r = self.c.post("/projects/new", data={"name": "p", "screenplay": (io.BytesIO(SCRIPT), "p.fountain")}, content_type="multipart/form-data")
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]
        self.root = ProjectRegistry().get(self.pid)["runtime_root"]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _refused(self, route):
        url = "/projects/%s" % self.pid + ("/" + route if route else "")   # no trailing slash on the home route
        resp = self.c.get(url)
        body = resp.data.decode()
        return resp.status_code, ("store is unreadable" in body), len(set(re.findall(r"ent_[0-9a-f]{12}", body)))

    def test_every_entity_reading_page_refuses_with_the_intended_reason(self):
        corrupt(self.root, "entities.json")
        for route in ("scenes/S1", "characters", "production", "search?q=NIA", "secrets"):
            status, refused, raw_ids = self._refused(route)
            self.assertEqual((status, refused, raw_ids), (500, True, 0), route)

    def test_a_corrupt_scene_store_is_not_reported_as_not_found(self):
        corrupt(self.root, "scenes.json")
        status, refused, _ = self._refused("")           # project home
        self.assertEqual((status, refused), (500, True))
        status, refused, _ = self._refused("scenes/S1")
        self.assertEqual((status, refused), (500, True))  # was abort(404) before: 'no such scene' for a corrupt store

    def test_a_genuinely_missing_scene_is_still_404(self):
        resp = self.c.get("/projects/%s/scenes/S999" % self.pid)
        self.assertEqual(resp.status_code, 404)

    def test_the_refusal_says_what_not_to_trust(self):
        corrupt(self.root, "entities.json")
        body = self.c.get("/projects/%s/characters" % self.pid).data.decode()
        # TEST GAP found by the SHA-bound campaign (§040): the mutant that rewords the refusal's TITLE was killed only
        # by an unrelated inherited guard, because this test checked the detail text alone. The title IS the refusal.
        self.assertIn("This project&#39;s store is unreadable", body)
        self.assertIn("Nothing on this page can be trusted until the store is restored", body)
        self.assertIn("entities.json", body)

    def test_a_healthy_project_is_unaffected(self):
        for route in ("", "scenes/S1", "characters", "production", "briefing"):
            self.assertEqual(self._refused(route)[0], 200, route)


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------------------------
# census item 3 (§006): the characters LIST must not collapse evidence kinds into identical rows
# ---------------------------------------------------------------------------------------------------
class CharacterListEvidenceKindTests(unittest.TestCase):
    SCRIPT = ("INT. ROOM - DAY\n\nCAPTAIN COMMANDER, the lion, watches.\n\nNIA, 11, sharp-eyed, follows.\n\nNIA\nHe's here.\n\n"
              "QUINN\nQuiet.\n\nMARA QUINN, 40s, waits.\n\nCHILD\nCaptain!\n\nMARY CHEN, 30s, waves.\n\nMARY OSEI, 40s, waves.\n\nMARY\nHi.\n")

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-n02-list-")
        self.P = MindPlatform(os.path.join(self.tmp, "rt"), "f")
        self.P.ingest(self.SCRIPT, fmt="fountain", name="t.fountain")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_kinds_are_read_from_persisted_derivations_not_inferred(self):
        kinds = {c["name"]: c["evidence_kind"] for c in q.character_catalogue(self.P)}
        self.assertEqual(kinds["CAPTAIN COMMANDER"], "INTRODUCED")          # silent introduced character
        self.assertEqual(kinds["CHILD"], "CUE")                             # bit part, never introduced
        self.assertEqual(kinds["NIA"], "INTRODUCED+CUE")
        self.assertEqual(kinds["MARA QUINN"], "INTRODUCED+CUE+ALIAS")       # resolved through QUINN
        self.assertEqual(kinds["MARY"], "CUE")                              # ambiguity orphan: its own visible entity, no alias
        self.assertEqual(kinds["MARY CHEN"], "INTRODUCED")

    def test_a_pre_programme_entity_is_unrecorded_not_guessed(self):
        mk = lambda d, a=(): {"provenance": {"derivation": d}, "aliases": list(a)}
        self.assertEqual(q.evidence_kind(mk("character cue in S1")), "UNRECORDED")      # the old constant written for everyone
        self.assertEqual(q.evidence_kind(mk("")), "UNRECORDED")
        self.assertEqual(q.evidence_kind({"provenance": {}}), "UNRECORDED")
        self.assertEqual(q.evidence_kind(mk("character cue in S1 at line 5")), "CUE")   # a truthful cue-only derivation

    def test_the_list_page_shows_the_kind_per_row(self):
        app = create_app(workstation_home=self.tmp + "-ws"); app.logger.disabled = True; c = app.test_client()
        r = c.post("/projects/new", data={"name": "p", "screenplay": (io.BytesIO(self.SCRIPT.encode()), "p.fountain")}, content_type="multipart/form-data")
        pid = r.headers["Location"].rsplit("/", 1)[-1]
        body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c.get("/projects/%s/characters" % pid).data.decode()))
        self.assertIn("CAPTAIN COMMANDER INTRODUCED", body)
        self.assertIn("CHILD CUE", body)
        self.assertIn("MARA QUINN INTRODUCED+CUE+ALIAS also QUINN", body)
        self.assertNotIn("CAPTAIN COMMANDER CUE", body)
        shutil.rmtree(self.tmp + "-ws", ignore_errors=True)


# ---------------------------------------------------------------------------------------------------
# census item 4 (§010 residual repair): a one-line display block with a lead-in is display text
# ---------------------------------------------------------------------------------------------------
from mind_universe import ingest as ig


class SingleLineDisplayTextTests(unittest.TestCase):
    H = "INT. ROOM - DAY\n\n"

    def test_one_line_block_after_a_display_lead_in_is_display_text(self):
        for lead in ("TITLE CARD:", "A painted sign points toward the door:", "Banners read:", "A sign reads:", "SUPER:"):
            p = ig.parse_fountain(self.H + lead + "\n\nTHREE YEARS LATER\n\nMara enters.\n")
            self.assertEqual([d["text"] for d in p["display_text"]], ["THREE YEARS LATER"], lead)
            self.assertEqual(p["unparsed"], [], lead)
            self.assertEqual(p["characters"], {}, lead)

    def test_the_element_is_recorded_in_the_scene_like_the_multi_line_case(self):
        p = ig.parse_fountain(self.H + "A sign reads:\n\nWELCOME HOME\n\nMara enters.\n")
        kinds = [(e["kind"], e["text"]) for e in p["scenes"][0]["elements"] if e["kind"] == "DISPLAY_TEXT"]
        self.assertEqual(kinds, [("DISPLAY_TEXT", "WELCOME HOME")])

    def test_controls_no_lead_in_and_after_a_transition_still_fall_to_unparsed(self):
        p = ig.parse_fountain(self.H + "Silence.\n\nWHUMMMP.\n\nThe crowd screams.\n")
        self.assertEqual([u["text"] for u in p["unparsed"]], ["WHUMMMP."]); self.assertEqual(p["display_text"], [])
        p = ig.parse_fountain(self.H + "Rain.\n\nCUT TO:\n\nSILENCE.\n\nShe waits.\n")
        self.assertEqual([u["text"] for u in p["unparsed"]], ["SILENCE."]); self.assertEqual(p["display_text"], [])

    def test_it_reaches_the_operator_as_display_text_not_as_not_guessed(self):
        _, rep, _ = (lambda text: (None, MindPlatform(os.path.join(tempfile.mkdtemp(prefix="mu-n02-d-"), "rt"), "f").ingest(text, fmt="fountain", name="t.fountain"), None))(
            self.H + "TITLE CARD:\n\nTHREE YEARS LATER\n\nMara enters.\n")
        self.assertEqual([d["text"] for d in rep["display_text"]], ["THREE YEARS LATER"])
        self.assertEqual(rep["unparsed"], [])


# ---------------------------------------------------------------------------------------------------
# census item 6 (§015): a shot list the CSV reader cannot parse is refused with that reason
# ---------------------------------------------------------------------------------------------------
class ShotlistMalformedCsvTests(unittest.TestCase):
    LOCAL = {"Host": "127.0.0.1", "Origin": "http://127.0.0.1"}

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-n02-csv-")
        self.app = create_app(workstation_home=self.tmp); self.app.logger.disabled = True
        self.c = self.app.test_client()
        r = self.c.post("/projects/new", data={"name": "p", "screenplay": (io.BytesIO(b"INT. ROOM - DAY\n\nNIA\nGo.\n"), "p.fountain")}, content_type="multipart/form-data")
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _upload(self, payload):
        resp = self.c.post("/projects/%s/shotlist" % self.pid, data={"shotlist": (io.BytesIO(payload), "sl.csv"), "col_scene": "scene", "col_label": "label"},
                           content_type="multipart/form-data", headers=self.LOCAL)
        return resp.status_code, re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", resp.data.decode()))

    def test_a_file_the_csv_reader_cannot_parse_is_refused_with_that_reason(self):
        # NOT REPRODUCED with a NUL byte on this Python (3.12 reads it as a character and the 'Declared column not
        # found' page then truthfully lists the odd column). The reachable csv.Error is an oversized field.
        status, body = self._upload(b"scene," + b"x" * 200000 + b"\nS1,wide\n")
        self.assertEqual(status, 400)
        self.assertIn("Shot list could not be read as CSV", body)
        self.assertIn("Nothing was imported", body)
        self.assertNotIn("Declared column not found", body)              # the old, wrong reason

    def test_a_missing_declared_column_still_gets_its_own_reason(self):
        status, body = self._upload(b"scene,size\nS1,wide\n")
        self.assertEqual(status, 400)
        self.assertIn("Declared column not found", body)

    def test_a_healthy_shot_list_imports(self):
        status, body = self._upload(b"scene,label\nS1,wide\n")
        self.assertIn(status, (200, 302), body[:200])
