"""Shot-list ingestion + bridge/HZ contract validators battery."""
from mind_universe.platform import PLATFORM_API_VERSION
import os
import shutil
import tempfile
import unittest

from mind_universe import contracts as ct
from mind_universe import ingest_shotlist as igs
from mind_universe.platform import MindPlatform

SCRIPT = "INT. OFFICE - NIGHT\n\nALEX\nHi.\n\nEXT. HARBOUR - DAY\n\nSAM\nHo.\n"
CSV = "Sc,Shot,Size,Move,Lens,Frame,Who,Notes\n1,1A,CU,static,50mm,over shoulder,ALEX,quiet\n1,1B,huge,dolly,,,ALEX/SAM,\n2,2A,WS,crane,abc,,NOBODY,\n,3A,MS,,,,,\n2,2B,MCU,handheld,-5,,ALEX,\n"


class ShotlistTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-shl-")
        self.P = MindPlatform(os.path.join(self.tmp, "runtime"), "film1")
        self.P.ingest(SCRIPT, name="s.fountain")
        self.mapping = {"scene": "Sc", "label": "Shot", "size": "Size", "movement": "Move", "lens_mm": "Lens", "framing": "Frame", "subjects": "Who"}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_mapping_required_columns_never_guessed(self):
        with self.assertRaises(igs.ShotlistIngestError):
            self.P.ingest(CSV, fmt="shotlist-csv", name="list.csv")
        with self.assertRaises(igs.ShotlistIngestError):
            self.P.ingest(CSV, fmt="shotlist-csv", name="list.csv", mapping={"scene": "Sc"})
        self.assertEqual(self.P.camera.shots_of("S1"), [])

    def test_rows_become_planned_shots_with_row_evidence_and_honest_unknowns(self):
        rep = self.P.ingest(CSV, fmt="shotlist-csv", name="list.csv", mapping=self.mapping)
        self.assertEqual((rep["rows"], rep["shots"], rep["promoted"], rep["truth"]), (5, 4, [], "OBSERVATION"))
        self.assertEqual([u["row"] for u in rep["unparsed"]], [4])                      # missing scene
        self.assertEqual(rep["unmapped_columns"], ["Notes"])
        self.assertEqual(rep["unknown_enums"], 1)                                          # 'huge' is not a size; empty cells are absent, not wrong
        self.assertEqual([u["name"] for u in rep["unknown_subjects"]], ["NOBODY"])
        shots = {sh["label"]: sh for sh in self.P.camera.shots_of("S1") + self.P.camera.shots_of("S2")}
        self.assertEqual(shots["1A"]["lens_mm"], 50.0); self.assertEqual(shots["1A"]["material"], "PLANNED")
        self.assertEqual(shots["1B"]["size"], "UNKNOWN"); self.assertEqual(len(shots["1B"]["subjects"]), 2)
        self.assertIsNone(shots["2A"]["lens_mm"]); self.assertIsNone(shots["2B"]["lens_mm"])                # 'abc' and -5 are not lenses
        self.assertTrue(shots["1A"]["evidence_ids"][0].startswith("shotlist:list-csv@"))
        self.assertEqual(self.P.resolve_evidence(shots["1A"]["evidence_ids"][0])["status"], "RESOLVED")
        self.assertEqual(self.P.report("evidence-audit")["count"], 0)
        self.assertEqual(self.P.report("epistemic-audit")["count"], 0)
        self.assertIn("shotlist-csv", self.P.doctor()["ingestors"])

    def test_bridge_and_hz_contracts_validate_and_grant_nothing(self):
        req = {"request_id": "r1", "platform_api_version": PLATFORM_API_VERSION, "domain": "CHARACTER", "purpose": "knowledge state", "minimum_data": ["character_id"], "epistemic_class_required": "OBSERVATION",
               "evidence_ids": [], "provenance": {}, "authority": "NONE", "expiry": 10}
        self.assertEqual(ct.validate_bridge_request(req), [])
        self.assertIn("cannot write", ct.validate_bridge_request(dict(req, write=True))[0])
        self.assertTrue(ct.validate_bridge_request(dict(req, domain="PRODUCTION")))
        resp = {"request_id": "r1", "platform_api_version": PLATFORM_API_VERSION, "payload": {}, "epistemic_class": "OBSERVATION", "evidence_ids": [], "provenance": {}, "limitations": [], "authority": "NONE"}
        self.assertEqual(ct.validate_bridge_response(resp), [])
        self.assertTrue(ct.validate_bridge_response(dict(resp, epistemic_class="CANON")))
        self.assertTrue(ct.validate_bridge_response(dict(resp, authority="FOUNDER")))
        out = {"kind": "continuity_finding", "what_it_is": "analysis", "what_it_is_not": "a production decision", "epistemic_class": "INFERENCE",
               "evidence_ids": ["x"], "limitations": ["fixture"], "authority": "NONE"}
        self.assertEqual(ct.validate_hz_output(out), [])
        self.assertTrue(ct.validate_hz_output(dict(out, connected=True)))
        self.assertTrue(ct.validate_hz_output(dict(out, kind="release_decision")))
        self.assertEqual(self.P.hz.status()["status"], "NOT CONNECTED")
        # the same validators are exposed on the platform façade itself (the plug surface)
        r = self.P.validate_bridge_request(req); self.assertEqual((r["valid"], r["violations"], r["truth"]), (True, [], "OBSERVATION"))
        self.assertFalse(self.P.validate_bridge_request(dict(req, write=True))["valid"])
        self.assertTrue(self.P.validate_bridge_response(resp)["valid"])
        self.assertTrue(self.P.validate_hz_output(out)["valid"])
        self.assertIn("bridge_request", self.P.doctor()["contracts"]["available"])
        self.assertIn("hz_output", self.P.doctor()["contracts"]["available"])


if __name__ == "__main__":
    unittest.main()
