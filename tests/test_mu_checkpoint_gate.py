"""Checkpoint gate: evidence must bind to one candidate, with every property checked."""
import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("ckg", os.path.join(REPO, "scripts", "mu_checkpoint_gate.py"))
ckg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ckg)
_GIT_HERE = os.path.isdir(os.path.join(REPO, ".git")) or os.path.isfile(os.path.join(REPO, ".git"))

SHA = "a" * 40


def _load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def good():
    gate = {"identity": {"head": SHA}, "pass": True,
            "battery": {"all_ok": True, "digests_identical": True, "runs": [{"digest": "d"}] * 3},
            "wrong_tree": {"pass": True}, "refs": {"unchanged": True}, "source": {"unchanged": True},
            "writers": {"no_other_writer": True}}
    camp = {"head": SHA, "baseline": {"green": True, "ran": 10}, "total": 5,
            "summary": {v: (5 if v == "KILLED" else 0) for v in ckg.VERDICTS},
            "restoration": {"worktree_restored": True, "index_restored": True, "worktree_clean": True,
                            "index_clean": True, "head_unchanged": True, "tags_unchanged": True}}
    st = {"pass": True, "baseline": {"green": True}}
    return gate, camp, st


class CheckpointGateTests(unittest.TestCase):
    def test_good_evidence_passes(self):
        g, c, s = good()
        r = ckg.check(SHA, g, c, s)
        self.assertTrue(r["pass"], r["findings"])

    def test_each_property_is_checked(self):
        cases = []
        g, c, s = good(); g["identity"]["head"] = "b" * 40; cases.append(("gate head", g, c, s))
        g, c, s = good(); c["head"] = "b" * 40; cases.append(("campaign head", g, c, s))
        g, c, s = good(); g["pass"] = False; cases.append(("gate fail", g, c, s))
        g, c, s = good(); g["battery"]["digests_identical"] = False; cases.append(("digest", g, c, s))
        g, c, s = good(); g["battery"]["runs"] = g["battery"]["runs"][:2]; cases.append(("runs", g, c, s))
        g, c, s = good(); g["wrong_tree"]["pass"] = False; cases.append(("wrong tree", g, c, s))
        g, c, s = good(); g["refs"]["unchanged"] = False; cases.append(("refs", g, c, s))
        g, c, s = good(); g["writers"]["no_other_writer"] = False; cases.append(("writer", g, c, s))
        g, c, s = good(); c["baseline"] = {"green": False}; cases.append(("baseline red", g, c, s))
        g, c, s = good(); c["baseline"] = {"green": None, "skipped": True}; cases.append(("baseline skipped", g, c, s))
        g, c, s = good(); c["summary"]["KILLED"] = 4; c["summary"]["SURVIVED"] = 1; cases.append(("survivor", g, c, s))
        g, c, s = good(); c["summary"]["KILLED"] = 4; c["summary"]["TIMEOUT"] = 1; cases.append(("timeout", g, c, s))
        g, c, s = good(); c["total"] = 0; c["summary"]["KILLED"] = 0; cases.append(("empty campaign", g, c, s))
        g, c, s = good(); c["restoration"]["tags_unchanged"] = False; cases.append(("restoration", g, c, s))
        g, c, s = good(); c["refused"] = "BASELINE_RED"; cases.append(("refused", g, c, s))
        g, c, s = good(); s["pass"] = False; cases.append(("self-test fail", g, c, s))
        g, c, s = good(); s["baseline"] = {"green": False}; cases.append(("self-test baseline", g, c, s))
        g, c, s = good(); del g["battery"]; cases.append(("malformed", g, c, s))
        for label, g, c, s in cases:
            r = ckg.check(SHA, g, c, s)
            self.assertFalse(r["pass"], label)
            self.assertTrue(r["findings"], label)

    @unittest.skipUnless(_GIT_HERE, "no git in tree under test (MU-D15: copy-safe)")
    def test_short_sha_binds_and_tag_checked_against_repo(self):
        g, c, s = good()
        head = subprocess.check_output(["git", "-C", REPO, "rev-parse", "HEAD"], text=True).strip()
        g["identity"]["head"] = head; c["head"] = head
        self.assertTrue(ckg.check(head[:7], g, c, s, repo=REPO)["pass"])
        r = ckg.check(head[:7], g, c, s, repo=REPO, tag="mind-universe-m0")
        self.assertFalse(r["pass"])   # that tag points elsewhere
        self.assertIn("does not point at candidate", r["findings"][0])
        self.assertFalse(ckg.check("0000000", g, c, s, repo=REPO)["pass"])

    def test_cli_exit_codes(self):
        g, c, s = good()
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for name, obj in (("g", g), ("c", c), ("s", s)):
                p = os.path.join(tmp, name + ".json")
                with open(p, "w") as fh:
                    json.dump(obj, fh)
                paths.append(p)
            out = os.path.join(tmp, "out.json")
            rc = subprocess.call([sys.executable, os.path.join(REPO, "scripts", "mu_checkpoint_gate.py"),
                                  "--candidate", SHA, "--gate", paths[0], "--campaign", paths[1], "--self-test", paths[2],
                                  "--repo", tmp, "--json", out], stdout=subprocess.DEVNULL)
            self.assertEqual(rc, 3)      # SHA does not resolve in an empty repo dir -> refused
            c2 = copy.deepcopy(c); c2["summary"]["KILLED"] = 0; c2["summary"]["SURVIVED"] = 5
            with open(paths[1], "w") as fh:
                json.dump(c2, fh)
            rc = subprocess.call([sys.executable, os.path.join(REPO, "scripts", "mu_checkpoint_gate.py"),
                                  "--candidate", SHA, "--gate", paths[0], "--campaign", paths[1], "--self-test", paths[2],
                                  "--repo", tmp], stdout=subprocess.DEVNULL)
            self.assertEqual(rc, 3)
            with open(out) as fh:
                self.assertIn("findings", json.load(fh))

    def test_self_audit_evidence_is_checked_when_supplied(self):
        g, c, s = good()
        self.assertTrue(ckg.check(SHA, g, c, s, self_audit={"head": SHA, "pass": True})["pass"])
        r = ckg.check(SHA, g, c, s, self_audit={"head": SHA, "pass": False, "checks": {"census_orphans": 2}})
        self.assertFalse(r["pass"]); self.assertIn("self-audit did not PASS", r["findings"][0])
        r = ckg.check(SHA, g, c, s, self_audit={"head": "b" * 40, "pass": True})
        self.assertFalse(r["pass"]); self.assertIn("self-audit evidence head", r["findings"][0])
        self.assertFalse(ckg.check(SHA, g, c, s, self_audit="garbage")["pass"])

    def test_delta_campaign_must_chain_to_a_full_base_campaign(self):
        g, c, s = good()
        base = copy.deepcopy(c); base["head"] = "b" * 40
        d = copy.deepcopy(c); d["delta"] = {"changed_since": "b" * 40, "changed_files": ["mind_universe/x.py"]}
        self.assertFalse(ckg.check(SHA, g, d, s)["pass"])                                  # delta without base
        self.assertTrue(ckg.check(SHA, g, d, s, base_campaign=base)["pass"])
        wrong = copy.deepcopy(base); wrong["head"] = "c" * 40
        self.assertFalse(ckg.check(SHA, g, d, s, base_campaign=wrong)["pass"])              # chain mismatch
        red = copy.deepcopy(base); red["summary"]["KILLED"] = 4; red["summary"]["SURVIVED"] = 1
        self.assertFalse(ckg.check(SHA, g, d, s, base_campaign=red)["pass"])                # base must itself pass
        self.assertFalse(ckg.check(SHA, g, c, s, base_campaign=base)["pass"])               # base given for a non-delta

    def test_completion_gate_digest_depends_on_test_identities(self):
        """MU-D23: a passing battery's digest must change when the set of tests changes."""
        import importlib.util, tempfile, textwrap
        spec = importlib.util.spec_from_file_location("cg", os.path.join(REPO, "scripts", "mu_completion_gate.py"))
        cg = importlib.util.module_from_spec(spec); spec.loader.exec_module(cg)
        digests = []
        for body in ("def test_a(self): pass", "def test_a(self): pass\n    def test_b(self): pass"):
            with tempfile.TemporaryDirectory() as tmp:
                os.makedirs(os.path.join(tmp, "tests"))
                open(os.path.join(tmp, "tests", "__init__.py"), "w").close()
                with open(os.path.join(tmp, "tests", "test_x.py"), "w") as f:
                    f.write(textwrap.dedent("import unittest\nclass T(unittest.TestCase):\n    %s\n" % body))
                old_repo = cg.REPO; cg.REPO = tmp
                try:
                    digests.append(cg.battery(1)["digests"][0])
                finally:
                    cg.REPO = old_repo
        self.assertNotEqual(digests[0], digests[1])
        self.assertNotIn("565339bc4d33d728", digests)

    @unittest.skipUnless(_GIT_HERE, "no git in tree under test (MU-D15: copy-safe)")
    def test_real_checkpoint_evidence_binds(self):
        ev = os.path.join(REPO, "evidence")
        g = _load(os.path.join(ev, "MU-U1-M3-GATE-1b3a969.json"))
        c = _load(os.path.join(ev, "MU-U1-M3-MUTATION-CAMPAIGN-1b3a969.json"))
        s = _load(os.path.join(ev, "MU-U1-M3-HARNESS-SELF-TEST-1b3a969.json"))
        r = ckg.check("1b3a969", g, c, s, repo=REPO, tag="mind-universe-u1-m3-candidate")
        self.assertTrue(r["pass"], r["findings"])


if __name__ == "__main__":
    unittest.main()
