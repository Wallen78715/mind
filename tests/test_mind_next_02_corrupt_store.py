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
