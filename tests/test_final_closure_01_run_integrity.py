"""FINAL CLOSURE census row 24 / PRE-EXTERNAL §017-§018 — the test estate must not fill the machine, and a battery must
not be called green without evidence that it finished.

Measured on the candidate: one full battery left ~195 disposable directories (25 MB) in the shared temp dir; repeated
validation filled the disk once (MIND-NEXT-02 environment incident). Reproduced: a test that calls os._exit(0) kills the
unittest runner with exit status 0 and no summary — a shell gate trusting the exit code calls that green.
Repairs are test infrastructure only (scripts/battery.sh, scripts/mu_mutation.run_contained); no product byte changes."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import mu_mutation as mm   # noqa: E402

LEAKER = "import tempfile\nfor _ in range(4):\n    tempfile.mkdtemp(prefix='fc1-leak-')\n"


class HarnessContainmentTests(unittest.TestCase):
    def test_every_temp_dir_a_run_leaks_is_reclaimed(self):
        parent = tempfile.gettempdir()
        before = {e for e in os.listdir(parent) if e.startswith(("fc1-leak-", "mu-battery-tmp-"))}
        r = mm.run_contained([sys.executable, "-c", LEAKER], REPO, 30)
        self.assertEqual(r["rc"], 0)
        self.assertEqual(r["scratch_reclaimed"], 4)
        after = {e for e in os.listdir(parent) if e.startswith(("fc1-leak-", "mu-battery-tmp-"))}
        self.assertEqual(after, before, "a leaked or scratch directory survived the run")

    def test_scratch_is_reclaimed_even_when_the_run_times_out(self):
        parent = tempfile.gettempdir()
        before = {e for e in os.listdir(parent) if e.startswith("mu-battery-tmp-")}
        r = mm.run_contained([sys.executable, "-c", "import tempfile, time; tempfile.mkdtemp(); time.sleep(30)"], REPO, 1)
        self.assertTrue(r["timeout"])
        self.assertEqual({e for e in os.listdir(parent) if e.startswith("mu-battery-tmp-")}, before)

    def test_the_battery_runner_uses_containment(self):
        self.assertIs(mm.run_battery.__code__.co_names.count("run_contained") > 0, True)


class BatteryShellCompletionTests(unittest.TestCase):
    """battery.sh run in a disposable miniature repository (its own tests/ dir) so the attacks never touch this one."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fc1-shell-")
        self.repo = os.path.join(self.tmp, "repo")
        os.makedirs(os.path.join(self.repo, "scripts"))
        shutil.copy(os.path.join(REPO, "scripts", "battery.sh"), os.path.join(self.repo, "scripts", "battery.sh"))
        for pkg in ("mind_universe", "captain_mind"):
            shutil.copytree(os.path.join(REPO, pkg), os.path.join(self.repo, pkg), ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(os.path.join(self.repo, "tests"))
        self.write("test_fine.py", "import tempfile, unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        tempfile.mkdtemp(prefix='fc1-shell-leak-')\n")
        self.write("test_death.py", "import os, unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n    def test_b(self):\n        os._exit(0)\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, name, text):
        with open(os.path.join(self.repo, "tests", name), "w", encoding="utf-8") as f:
            f.write(text)

    def run_sh(self, pattern):
        env = {k: v for k, v in os.environ.items() if not k.startswith("MU_EXPECTED_")}
        env["TMPDIR"] = self.tmp
        return subprocess.run(["sh", os.path.join(self.repo, "scripts", "battery.sh"), "-p", pattern],
                              cwd=self.repo, capture_output=True, text=True, timeout=120, env=env)

    def test_a_healthy_run_is_green_and_leaves_nothing_behind(self):
        r = self.run_sh("test_fine.py")
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        left = [e for e in os.listdir(self.tmp) if e != "repo"]
        self.assertEqual(left, [], "scratch, log or leaked directories survived: %s" % left)

    def test_an_exit_zero_runner_death_is_invalid_not_green(self):
        r = self.run_sh("test_death.py")
        self.assertEqual(r.returncode, 6, r.stderr[-400:])
        self.assertIn("BATTERY INVALID", r.stderr)
        self.assertEqual([e for e in os.listdir(self.tmp) if e != "repo"], [])

    def test_a_zero_test_run_is_not_green(self):
        r = self.run_sh("zz_no_such_battery*.py")
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()


class WrongGuardAccountingTests(unittest.TestCase):
    """FINAL CLOSURE §020/§041 — assurance-instrument defect found by the delta campaign: the anchor test reads the
    mutation registry, so ANY applied mutant made it fail and the harness credited a kill no property test had seen
    (10 mutants were killed by it alone). The guard is now skipped while a mutant is applied, and a kill seen only by
    an excluded guard is WRONG_GUARD, not a kill."""
    RESTORED = {"worktree_restored": True, "index_restored": True, "head_unchanged": True, "tags_unchanged": True}

    def _ev(self, **counts):
        s = {k: 0 for k in mm.VERDICTS}; s.update({"CONTROL_SURVIVED": 0, "CONTROL_KILLED": 0, "CONTROL_NOT_APPLIED": 0}); s.update(counts)
        return {"summary": s, "restoration": dict(self.RESTORED), "total": sum(counts.values())}

    def test_a_kill_seen_only_by_an_excluded_guard_is_wrong_guard(self):
        meta = {"anchor_found": True, "bytes_changed": 12, "syntax_valid": True, "target_reachable": True,
                "battery": {"ran": 1588, "failures": 1, "errors": 0, "ok": False,
                            "failing": ["tests.test_mu_m0_firewall.MutationHarnessTests.test_all_mu_mutant_anchors_exist_in_source"]}}
        self.assertEqual(mm.classify(meta)[0], "WRONG_GUARD")

    def test_a_kill_a_property_test_saw_is_still_a_kill(self):
        meta = {"anchor_found": True, "bytes_changed": 12, "syntax_valid": True, "target_reachable": True,
                "battery": {"ran": 1588, "failures": 2, "errors": 0, "ok": False,
                            "failing": ["tests.test_x.T.test_the_property", "tests.test_mu_m0_firewall.MutationHarnessTests.test_all_mu_mutant_anchors_exist_in_source"]}}
        self.assertEqual((mm.classify(meta)[0]), "KILLED")

    def test_wrong_guard_fails_the_campaign(self):
        self.assertFalse(mm.evaluate_campaign(self._ev(KILLED=5, WRONG_GUARD=1))[0])

    def test_a_control_that_could_not_be_applied_is_not_counted_as_killed(self):
        ok, why = mm.evaluate_campaign(self._ev(KILLED=5, CONTROL_SURVIVED=1, CONTROL_NOT_APPLIED=1, NOT_APPLIED=1))
        self.assertFalse(ok)                       # still not FULL: something was not applied
        self.assertNotIn("does not discriminate", why)   # but not because a control was killed

    def test_the_anchor_guard_skips_while_a_mutant_is_applied(self):
        import subprocess
        env = dict(os.environ, MU_MUTANT_ACTIVE="probe")
        r = subprocess.run([sys.executable, "-m", "unittest", "tests.test_mu_m0_firewall.MutationHarnessTests.test_all_mu_mutant_anchors_exist_in_source"],
                           cwd=REPO, capture_output=True, text=True, env=env, timeout=120)
        self.assertEqual(r.returncode, 0)
        self.assertIn("skipped=1", r.stderr)
