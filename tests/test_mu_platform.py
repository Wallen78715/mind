"""Platform façade battery — the plug surface keeps every law; contracts validate real outputs; nothing connects."""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

from mind_universe import contracts as ct
from mind_universe import frontier_lab as lab
from mind_universe import ownership as own
from mind_universe.platform import MindPlatform, ModelNotConfigured, PLATFORM_API_VERSION, PlatformError, SourceFormatNotRegistered

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = "Title: THE HARBOUR KEY\n\nINT. HARBOUR OFFICE - NIGHT\n\nALEX\nWhere is it?\n\nSAM\nWhere you left it.\n\nEXT. HARBOUR - CONTINUOUS\n\nMIRA\nDone?\n"
# 1.3.0 added reveal_secret — an ADDITIVE public operation, declared here deliberately rather than
# allowed to drift. The frozen list exists so a surface change is a decision, not an accident.
FROZEN_OPERATIONS = ["anchor", "doctor", "ingest", "register_ingestor", "register_source", "report", "resolve_evidence",
                     "reveal_secret", "to_json",
                     "validate_bridge_request", "validate_bridge_response", "validate_hz_output"]


class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-plat-")
        self.P = MindPlatform(os.path.join(self.tmp, "runtime"), "film1", project_id="harbour")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_surface_is_versioned_and_frozen(self):
        s = MindPlatform.surface()
        self.assertEqual(s["PLATFORM_API_VERSION"], PLATFORM_API_VERSION)
        self.assertEqual(s["operations"], FROZEN_OPERATIONS)          # any change to the public surface must be deliberate
        self.assertIn("HOLLYWOOD ZERO NOT CONNECTED", s["laws"])

    def test_doctor_tells_connection_truth_and_validates_contract(self):
        d = self.P.doctor()
        self.assertEqual(ct.validate("doctor", d), [])
        self.assertEqual(d["hollywood_zero"]["status"], "NOT CONNECTED")
        self.assertEqual(d["model_provider"]["state"], "NOT_CONFIGURED")
        self.assertEqual(d["captain"]["write"], "FORBIDDEN"); self.assertEqual(d["captain"]["bridge"], "NONE")
        self.assertEqual(d["layer_iii"]["active"], []); self.assertEqual(set(d["layer_iii"]["states"].values()), {"OFF"})
        self.assertEqual(d["orphans"], []); self.assertTrue(d["audit_chain_ok"])
        self.assertEqual(len(d["layer_iii"]["states"]), len(lab.ENGINES))
        self.assertEqual(set(d["contracts"]["available"]), set(ct.CONTRACTS) | {"bridge_request", "bridge_response", "hz_output"})

    def test_bridge_and_hz_validators_are_pure_and_never_connect(self):
        req = {"request_id": "r1", "platform_api_version": PLATFORM_API_VERSION, "domain": "WORLD", "purpose": "p", "minimum_data": [], "epistemic_class_required": "OBSERVATION",
               "evidence_ids": [], "provenance": {}, "authority": "NONE", "expiry": 1}
        r = MindPlatform.validate_bridge_request(req)
        self.assertEqual((r["valid"], r["violations"], r["truth"]), (True, [], "OBSERVATION"))
        bad = MindPlatform.validate_bridge_request(dict(req, write=True))
        self.assertFalse(bad["valid"]); self.assertIn("cannot write", bad["violations"][0])
        resp = {"request_id": "r1", "platform_api_version": PLATFORM_API_VERSION, "payload": {}, "epistemic_class": "OBSERVATION", "evidence_ids": [], "provenance": {}, "limitations": [], "authority": "NONE"}
        self.assertTrue(MindPlatform.validate_bridge_response(resp)["valid"])
        self.assertFalse(MindPlatform.validate_bridge_response(dict(resp, epistemic_class="CANON"))["valid"])
        out = {"kind": "scene_analysis", "what_it_is": "x", "what_it_is_not": "y", "epistemic_class": "INFERENCE", "evidence_ids": [], "limitations": [], "authority": "NONE"}
        self.assertTrue(MindPlatform.validate_hz_output(out)["valid"])
        self.assertFalse(MindPlatform.validate_hz_output(dict(out, connected=True))["valid"])
        # called on the class itself above: no runtime root or universe instance needed to validate a message

    def test_model_seam_never_manufactures_output(self):
        with self.assertRaises(ModelNotConfigured):
            self.P.model.complete("write a scene")
        class Fake:
            def complete(self, prompt): return "x"
        P2 = MindPlatform(os.path.join(self.tmp, "r2"), "film2", model_provider=Fake())
        self.assertEqual(P2.doctor()["model_provider"]["state"], "CONFIGURED")
        self.assertEqual(P2.model.complete("p"), "x")

    def test_ingest_anchor_report_pipeline_with_contracts(self):
        rep = self.P.ingest(SAMPLE, name="harbour.fountain")
        self.assertEqual(ct.validate("ingest_report", rep), []); self.assertEqual(rep["promoted"], [])
        scenes = self.P.report("scenes")["scenes"]
        self.assertEqual([ct.validate("scene", s) for s in scenes], [[], []])
        self.assertEqual([s["story_time"] for s in scenes], [None, None])
        r = self.P.anchor("S1", 10.0, "dir:timeline")
        self.assertIn("refused", r)
        self.P.register_source("dir:", "NOTES", "1", "director", family_prefix=True)
        self.assertEqual(self.P.anchor("S1", 10.0, "dir:timeline")["story_time"], 10.0)
        self.assertEqual(ct.validate("evidence_resolution", self.P.resolve_evidence("dir:timeline")), [])
        self.assertEqual(self.P.resolve_evidence("sched:9")["status"], "DANGLING")
        clock = self.P.report("clock"); self.assertEqual(ct.validate("clock_consistency", clock), [])
        alex = self.P.universe.resolve_name("ALEX")["candidates"][0]
        lead = self.P.report("audience-lead", character_id=alex, scene_ref="S1"); self.assertEqual(ct.validate("audience_lead", lead), [])
        self.assertEqual(ct.validate("continuity_report", self.P.report("continuity", character_ids=[alex])), [])
        self.assertEqual(self.P.report("evidence-audit")["count"], 0)
        self.assertEqual(self.P.report("epistemic-audit")["count"], 0)
        self.assertIsNone(self.P.report("scorecard")["single_score"])
        with self.assertRaises(PlatformError):
            self.P.report("box-office")
        json.loads(self.P.to_json(lead))                                     # every result is JSON-serialisable

    def test_unknown_source_format_is_refused_and_ingestors_are_pluggable(self):
        with self.assertRaises(SourceFormatNotRegistered):
            self.P.ingest("x", fmt="celtx")
        with self.assertRaises(PlatformError):
            self.P.register_ingestor("", None)
        class Stub:
            def ingest(self, text, name=None): return {"source": {"source_id": "stub"}, "scenes": 0, "lines": 0, "promoted": [], "truth": "OBSERVATION", "name": name}
        self.P.register_ingestor("STUB", lambda: Stub())
        self.assertIn("stub", self.P.doctor()["ingestors"])
        self.assertEqual(ct.validate("ingest_report", self.P.ingest("x", fmt="stub")), [])

    def test_platform_never_writes_captain_or_canon_facts(self):
        cap = os.path.join(self.P.root.path, "captain")
        fp = own.fingerprint([cap])
        self.P.ingest(SAMPLE); self.P.register_source("dir:", "NOTES", "1", "d", family_prefix=True); self.P.anchor("S1", 1.0, "dir:1")
        self.P.report("continuity"); self.P.report("scorecard"); self.P.doctor()
        own.assert_unchanged(fp, own.fingerprint([cap]), "captain namespace")
        facts = os.path.join(self.P.root.path, "universe", "film1", "facts.json")
        self.assertTrue(not os.path.exists(facts) or json.load(open(facts)) == {})

    def test_contract_checker_rejects_derived_outputs_claiming_canon(self):
        self.assertEqual(ct.validate("audience_lead", {"scene_ref": "S1", "character": "x", "truth": "CANON"}), ["derived output claims CANON"])
        self.assertIn("unknown truth label", ct.validate("audience_lead", {"scene_ref": "S1", "character": "x", "truth": "VERIFIED"})[0])
        self.assertEqual(ct.validate("nope", {}), ["unknown contract 'nope'"])
        with self.assertRaises(ct.ContractViolation):
            ct.require("evidence_resolution", {"evidence_id": "e", "status": "MAYBE"})

    def test_console_entry_point_in_process(self):
        spec = importlib.util.spec_from_file_location("mind_universe.cli_entry", os.path.join(REPO, "mind_universe", "cli_entry.py"))
        mod = importlib.util.module_from_spec(spec); sys.modules["mind_universe.cli_entry"] = mod; spec.loader.exec_module(mod)
        def run(*args):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = mod.main(list(args))
            return rc, json.loads(buf.getvalue())
        self.assertEqual(run("version")[1]["PLATFORM_API_VERSION"], PLATFORM_API_VERSION)
        rc, out = run("doctor"); self.assertEqual(rc, 2)                       # root/universe required
        root = os.path.join(self.tmp, "cli-root")
        rc, out = run("--root", root, "--universe", "u1", "doctor"); self.assertEqual((rc, out["hollywood_zero"]["status"]), (0, "NOT CONNECTED"))
        f = os.path.join(self.tmp, "s.fountain")
        with open(f, "w") as fh:
            fh.write(SAMPLE)
        rc, out = run("--root", root, "--universe", "u1", "ingest", "--file", f); self.assertEqual((rc, out["scenes"]), (0, 2))
        rc, out = run("--root", root, "--universe", "u1", "anchor", "--scene", "S1", "--time", "5", "--evidence", "x:1"); self.assertEqual(rc, 2)
        rc, out = run("--root", root, "--universe", "u1", "ingest", "--file", f, "--format", "celtx"); self.assertEqual((rc, out["refused"]), (3, "SourceFormatNotRegistered"))
        good = os.path.join(self.tmp, "req.json"); bad_json = os.path.join(self.tmp, "bad.json")
        with open(good, "w") as fh:
            json.dump({"request_id": "r1", "platform_api_version": PLATFORM_API_VERSION, "domain": "WORLD", "purpose": "p", "minimum_data": [], "epistemic_class_required": "OBSERVATION",
                      "evidence_ids": [], "provenance": {}, "authority": "NONE", "expiry": 1}, fh)
        with open(bad_json, "w") as fh:
            fh.write("{not json")
        rc, out = run("validate", "--kind", "bridge-request", "--file", good); self.assertEqual((rc, out["valid"]), (0, True))    # stateless: no --root/--universe
        rc, out = run("validate", "--kind", "bridge-request", "--file", bad_json); self.assertEqual((rc, out["refused"]), (2, "JSONDecodeError"))
        rc, out = run("validate", "--kind", "bridge-request", "--file", os.path.join(self.tmp, "missing.json")); self.assertEqual((rc, out["refused"]), (2, "FileNotFoundError"))


if __name__ == "__main__":
    unittest.main()
