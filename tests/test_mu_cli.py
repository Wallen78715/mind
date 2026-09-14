"""Operator CLI battery — every command wraps an engine; refusals are reported with non-zero exit; canon untouched."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(REPO, "scripts", "mu_cli.py")
SAMPLE = """Title: THE HARBOUR KEY

INT. HARBOUR OFFICE - NIGHT

ALEX
Where is it?

SAM (O.S.)
Where you left it.

EXT. HARBOUR - CONTINUOUS

MIRA
You two done?

INT. HARBOUR OFFICE - LATER

ALEX
Give it back.

THUNDER
"""


import contextlib
import importlib.util
import io

# The CLI is exercised IN-PROCESS under its real module name so the mutation harness
# can see it was reached (scripts.mu_cli); one subprocess test covers exit codes.
_spec = importlib.util.spec_from_file_location("scripts.mu_cli", CLI)
mu_cli = importlib.util.module_from_spec(_spec)
sys.modules["scripts.mu_cli"] = mu_cli
_spec.loader.exec_module(mu_cli)


def run(*args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = mu_cli.main(list(args))
    try:
        return rc, json.loads(buf.getvalue())
    except json.JSONDecodeError:
        raise AssertionError("non-JSON output: %r" % buf.getvalue())


def run_subprocess(*args):
    p = subprocess.run([sys.executable, CLI] + list(args), capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-cli-")
        self.root = os.path.join(self.tmp, "runtime")
        self.script = os.path.join(self.tmp, "harbour.fountain")
        with open(self.script, "w") as f:
            f.write(SAMPLE)
        self.base = ["--root", self.root, "--universe", "film1"]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_end_to_end_operator_flow(self):
        rc, out = run("init", *self.base, "--project", "harbour")
        self.assertEqual(rc, 0); self.assertEqual(out["universe"]["project_id"], "harbour")
        rc, out = run("ingest", *self.base, "--file", self.script)
        self.assertEqual(rc, 0); self.assertEqual((out["scenes"], out["lines"], out["unparsed_count"], out["promoted"]), (3, 4, 1, []))
        rc, out = run("report", *self.base, "--kind", "scenes")
        self.assertEqual([s["story_time"] for s in out["scenes"]], [None, None, None])
        self.assertTrue(all("HOLLYWOOD ZERO" in s["ownership"] for s in out["scenes"]))
        # anchoring needs a resolvable evidence id: refused before the source exists, accepted after
        rc, out = run("anchor", *self.base, "--scene", "S1", "--time", "10", "--evidence", "dir:timeline-1")
        self.assertEqual(rc, 2); self.assertIn("does not resolve", out["refused"])
        rc, out = run("source", *self.base, "--id", "dir:", "--kind", "NOTES", "--version", "1", "--by", "director", "--family")
        self.assertEqual(rc, 0)
        rc, out = run("anchor", *self.base, "--scene", "S1", "--time", "10", "--evidence", "dir:timeline-1")
        self.assertEqual(rc, 0); self.assertEqual(out["story_time"], 10.0)
        rc, out = run("anchor", *self.base, "--scene", "S1", "--time", "99", "--evidence", "dir:timeline-2")
        self.assertEqual(rc, 3); self.assertEqual(out["refused"], "FilmMindError")           # overwrite refused, reported
        rc, out = run("anchor", *self.base, "--scene", "S2", "--time", "10", "--evidence", "dir:timeline-1")
        rc, out = run("anchor", *self.base, "--scene", "S3", "--time", "8", "--evidence", "dir:timeline-1")
        rc, out = run("report", *self.base, "--kind", "clock")
        self.assertEqual([x["status"] for x in out["checked"]], ["CONSISTENT", "CONTRADICTION"])
        rc, out = run("report", *self.base, "--kind", "audience-lead", "--character", "ALEX", "--scene", "S2")
        self.assertEqual(rc, 0); self.assertEqual(out["truth"], "DERIVED_VIEW")
        rc, out = run("report", *self.base, "--kind", "audience-lead", "--character", "NOBODY", "--scene", "S2")
        self.assertEqual(rc, 2); self.assertEqual(out["truth"], "UNKNOWN")
        rc, out = run("report", *self.base, "--kind", "evidence-audit")
        self.assertEqual(out["count"], 0)                                                   # ingest registered its source
        rc, out = run("report", *self.base, "--kind", "epistemic-audit")
        self.assertEqual(out["count"], 0)
        rc, out = run("resolve", *self.base, "--evidence", "sched:9")
        self.assertEqual(out["status"], "DANGLING")
        rc, out = run("report", *self.base, "--kind", "lines")
        self.assertEqual(out["lines"][0]["character"], "ALEX")
        rc, out = run("report", *self.base, "--kind", "nonsense")
        self.assertEqual(rc, 2)

    def test_subprocess_exit_codes(self):
        rc, out = run_subprocess("init", *self.base)
        self.assertEqual(rc, 0)
        rc, out = run_subprocess("resolve", *self.base, "--evidence", "nope:1")
        self.assertEqual((rc, out["status"]), (0, "DANGLING"))
        rc, out = run_subprocess("anchor", *self.base, "--scene", "S9", "--time", "1", "--evidence", "nope:1")
        self.assertEqual(rc, 2)

    def test_cli_never_touches_captain_namespace_and_canon_facts(self):
        run("init", *self.base); run("ingest", *self.base, "--file", self.script)
        self.assertFalse(os.path.exists(os.path.join(self.root, "captain")))
        facts = os.path.join(self.root, "universe", "film1", "facts.json")
        self.assertTrue(not os.path.exists(facts) or json.load(open(facts)) == {})      # no world fact was ever asserted
        from mind_universe import ownership as own
        self.assertEqual(own.census(self.root)["ORPHAN"], [])


if __name__ == "__main__":
    unittest.main()
