"""Plug-and-play rehearsal: the README's operator flow, executed through the console entry point exactly as
documented, from a runtime root outside any git checkout. Verifies the documentation, not the theory."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from mind_universe.platform import PLATFORM_API_VERSION

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = """Title: REHEARSAL

INT. HARBOUR OFFICE - NIGHT

ALEX
Where is it?

SAM (O.S.)
Where you left it.

EXT. HARBOUR - CONTINUOUS

MIRA
You two done?
"""
SHOTLIST = "Scene,Shot,Size,Move\nS1,1A,CU,STATIC\nS1,1B,MS,DOLLY\nS2,2A,WS,STATIC\n"


def mu(*args):
    p = subprocess.run([sys.executable, "-m", "mind_universe.cli_entry"] + list(args), capture_output=True, text=True, cwd=REPO)
    try:
        return p.returncode, json.loads(p.stdout)
    except json.JSONDecodeError:
        raise AssertionError("non-JSON output for %s: %r %r" % (args, p.stdout[:300], p.stderr[:300]))


class PlugAndPlayRehearsal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-rehearsal-")          # outside any git checkout, as the README requires
        self.root = os.path.join(self.tmp, "runtime")
        self.script = os.path.join(self.tmp, "script.fountain")
        self.csv = os.path.join(self.tmp, "shots.csv")
        with open(self.script, "w") as f:
            f.write(SCRIPT)
        with open(self.csv, "w") as f:
            f.write(SHOTLIST)
        self.base = ["--root", self.root, "--universe", "film1"]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_readme_five_commands_as_documented(self):
        rc, v = mu("version")
        self.assertEqual((rc, v["PLATFORM_API_VERSION"]), (0, PLATFORM_API_VERSION))
        rc, d = mu(*self.base, "doctor")
        self.assertEqual(rc, 0)
        self.assertEqual(d["captain"]["write"], "FORBIDDEN"); self.assertEqual(d["hollywood_zero"]["status"], "NOT CONNECTED")
        self.assertEqual(d["model_provider"]["state"], "NOT_CONFIGURED"); self.assertTrue(all(s == "OFF" for s in d["layer_iii"]["states"].values()))
        rc, r = mu(*self.base, "ingest", "--file", self.script)
        self.assertEqual(rc, 0); self.assertEqual((r["scenes"], r["lines"], r["promoted"]), (2, 3, []))
        rc, r = mu(*self.base, "report", "--kind", "scenes")
        self.assertEqual([s["story_time"] for s in r["scenes"]], [None, None])                   # story time UNKNOWN after ingest
        rc, r = mu(*self.base, "anchor", "--scene", "S1", "--time", "10", "--evidence", "dir:timeline-1")
        self.assertNotEqual(rc, 0)                                                                # evidence must resolve first
        rc, r = mu(*self.base, "source", "--id", "dir:", "--kind", "NOTES", "--version", "1", "--by", "director", "--family")
        self.assertEqual(rc, 0)
        rc, r = mu(*self.base, "anchor", "--scene", "S1", "--time", "10", "--evidence", "dir:timeline-1")
        self.assertEqual((rc, r["story_time"]), (0, 10.0))
        rc, r = mu(*self.base, "anchor", "--scene", "S2", "--time", "9", "--evidence", "dir:timeline-1")
        for kind in ("clock", "scenes", "continuity", "evidence-audit", "epistemic-audit", "scorecard"):
            rc, r = mu(*self.base, "report", "--kind", kind)
            self.assertEqual(rc, 0, kind); self.assertIn("truth", json.dumps(r), kind)
        rc, r = mu(*self.base, "report", "--kind", "clock")
        self.assertEqual([x["status"] for x in r["checked"]], ["CONTRADICTION"])                 # CONTINUOUS scene anchored earlier
        rc, r = mu(*self.base, "report", "--kind", "evidence-audit")
        self.assertEqual(r["count"], 0)
        rc, r = mu(*self.base, "report", "--kind", "scorecard")
        self.assertNotIn("score", r); self.assertIsNone(r.get("single_score"))

    def test_shotlist_csv_ingest_through_console(self):
        mu(*self.base, "ingest", "--file", self.script)
        rc, r = mu(*self.base, "ingest", "--file", self.csv, "--format", "shotlist-csv")
        self.assertNotEqual(rc, 0)                                                                # no mapping: refused, never guessed
        rc, r = mu(*self.base, "ingest", "--file", self.csv, "--format", "shotlist-csv", "--map", "scene", "--map", "label=Shot")
        self.assertEqual(rc, 2)                                                                   # malformed mapping refused
        rc, r = mu(*self.base, "ingest", "--file", self.csv, "--format", "shotlist-csv", "--map", "scene=Scene", "--map", "label=Shot", "--map", "size=Size", "--map", "movement=Move")
        self.assertEqual(rc, 0, r)
        self.assertEqual(r.get("truth"), "OBSERVATION"); self.assertEqual(r.get("promoted"), [])
        self.assertGreaterEqual(r.get("shots", 0), 3)
        rc, r = mu(*self.base, "ingest", "--file", self.csv, "--format", "spreadsheet")
        self.assertNotEqual(rc, 0)                                                                # unknown format refused, not guessed

    def test_runtime_root_inside_a_checkout_is_refused(self):
        inside = os.path.join(REPO, "var", "rehearsal-runtime")
        rc, r = mu("--root", inside, "--universe", "film1", "doctor")
        self.assertNotEqual(rc, 0)
        self.assertFalse(os.path.exists(inside))

    def test_install_block_finaldraft_and_validate_as_documented(self):
        """The two lines the install block added for FDX + bridge validation, rehearsed exactly as written."""
        fdx = os.path.join(self.tmp, "script.fdx")
        with open(fdx, "w") as f:
            f.write('<FinalDraft><Content><Paragraph Type="Scene Heading"><Text>INT. X - DAY</Text></Paragraph>'
                    '<Paragraph Type="Character"><Text>ALEX</Text></Paragraph>'
                    '<Paragraph Type="Dialogue"><Text>Hello.</Text></Paragraph></Content></FinalDraft>')
        rc, r = mu(*self.base, "ingest", "--file", fdx, "--format", "finaldraft")
        self.assertEqual((rc, r["scenes"], r["lines"]), (0, 1, 1))
        req = os.path.join(self.tmp, "req.json")
        with open(req, "w") as f:
            json.dump({"request_id": "r1", "platform_api_version": PLATFORM_API_VERSION, "domain": "WORLD", "purpose": "p", "minimum_data": [], "epistemic_class_required": "OBSERVATION",
                      "evidence_ids": [], "provenance": {}, "authority": "NONE", "expiry": 1}, f)
        rc, r = mu("validate", "--kind", "bridge-request", "--file", req)                        # stateless: no --root/--universe
        self.assertEqual((rc, r["valid"], r["violations"]), (0, True, []))


if __name__ == "__main__":
    unittest.main()
