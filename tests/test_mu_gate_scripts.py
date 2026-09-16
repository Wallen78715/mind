"""Assurance-layer tests for the gate scripts, imported under their canonical module names so mutants in them are
reachable (scripts.mu_gate, scripts.mu_checkpoint_gate, scripts.mu_completion_gate)."""
import importlib.util
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, rel))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


gate = _load("scripts.mu_gate", "scripts/mu_gate.py")
ckg = _load("scripts.mu_checkpoint_gate", "scripts/mu_checkpoint_gate.py")
cg = _load("scripts.mu_completion_gate", "scripts/mu_completion_gate.py")

GOOD = "test_a (t.T.test_a) ... ok\nA docstring line ... ok\ntest_c (t.T.test_c) ... skipped 'no git'\n\n----\nRan 3 tests in 0.1s\n\nOK (skipped=1)\n"


class DigestTests(unittest.TestCase):
    def test_digest_covers_every_result_line_form(self):
        d = gate.digest_from_stderr(GOOD)
        self.assertTrue(d["ok"]); self.assertEqual((d["ran"], d["matched"]), (3, 3))
        self.assertEqual(len(d["lines"]), 3)

    def test_polluted_result_line_is_not_credited(self):
        bad = GOOD.replace("test_a (t.T.test_a) ... ok", "test_a (t.T.test_a) ... /tmp/xyz ResourceWarning")
        d = gate.digest_from_stderr(bad)
        self.assertFalse(d["ok"]); self.assertEqual(d["matched"], 2)

    def test_digest_depends_on_test_identities_and_outcomes(self):
        a = gate.digest_from_stderr(GOOD)["digest"]
        b = gate.digest_from_stderr(GOOD.replace("test_a (t.T.test_a)", "test_z (t.T.test_z)"))["digest"]
        c = gate.digest_from_stderr(GOOD.replace("A docstring line ... ok", "A docstring line ... FAIL").replace("\nOK (skipped=1)", "\nFAILED (failures=1)"))
        self.assertNotEqual(a, b); self.assertNotEqual(a, c["digest"]); self.assertFalse(c["ok"])
        self.assertNotEqual(a[:16], "565339bc4d33d728")

    def test_empty_or_countless_run_is_not_credited(self):
        self.assertFalse(gate.digest_from_stderr("")["ok"])
        self.assertFalse(gate.digest_from_stderr("\nOK\n")["ok"])
        self.assertFalse(gate.digest_from_stderr("Ran 0 tests in 0.0s\n\nOK\n")["ok"])

    def test_completion_gate_uses_the_same_digest(self):
        digests = []
        for body in ("def test_a(self): pass", "def test_a(self): pass\n    def test_b(self):\n        \"\"\"documented\"\"\"\n        pass"):
            with tempfile.TemporaryDirectory() as tmp:
                os.makedirs(os.path.join(tmp, "tests"))
                open(os.path.join(tmp, "tests", "__init__.py"), "w").close()
                with open(os.path.join(tmp, "tests", "test_x.py"), "w") as f:
                    f.write("import unittest\nclass T(unittest.TestCase):\n    %s\n" % body)
                old = cg.REPO; cg.REPO = tmp
                try:
                    r = cg.battery(2)
                finally:
                    cg.REPO = old
                self.assertTrue(r["all_ok"] and r["identical"], r)
                digests.append(r["digests"][0])
        self.assertNotEqual(digests[0], digests[1])


class IdentityProbeTests(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(os.path.join(REPO, ".git")), "needs a git checkout")
    def test_wrong_tree_controls_all_refuse_and_correct_accepts(self):
        r = gate.wrong_tree_controls(REPO)
        self.assertTrue(r["pass"], r)
        self.assertTrue(all(v["refused"] for k, v in r.items() if k not in ("pass", "correct_candidate")))
        self.assertFalse(r["correct_candidate"]["refused"])


class CheckpointGateReachabilityTests(unittest.TestCase):
    def test_checkpoint_gate_binds_head_strictly(self):
        sha = "a" * 40
        g = {"identity": {"head": sha}, "pass": True, "battery": {"all_ok": True, "digests_identical": True, "runs": [[1, True]] * 3},
             "wrong_tree": {"pass": True}, "refs": {"unchanged": True}, "source": {"unchanged": True}, "writers": {"no_other_writer": True}}
        c = {"head": sha, "baseline": {"green": True}, "total": 1, "summary": {v: (1 if v == "KILLED" else 0) for v in ckg.VERDICTS},
             "restoration": {"worktree_restored": True, "index_restored": True, "worktree_clean": True, "index_clean": True, "head_unchanged": True, "tags_unchanged": True}}
        s = {"pass": True, "baseline": {"green": True}}
        self.assertTrue(ckg.check(sha, g, c, s)["pass"])
        self.assertFalse(ckg.check("b" * 40, g, c, s)["pass"])
        c2 = dict(c, summary=dict(c["summary"], KILLED=0, SURVIVED=1))
        self.assertFalse(ckg.check(sha, g, c2, s)["pass"])
        c3 = dict(c, summary=dict(c["summary"], KILLED=1, SURVIVED=1))      # KILLED == total but an extra verdict: refused
        self.assertFalse(ckg.check(sha, g, c3, s)["pass"])
        self.assertFalse(ckg.check(sha, g, dict(c, baseline={"green": False}), s)["pass"])


if __name__ == "__main__":
    unittest.main()
