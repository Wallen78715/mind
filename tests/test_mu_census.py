"""Census tool self-test: the orphan/reachability heuristic must classify a synthetic fixture correctly,
including a module reached only via dynamic invocation (subprocess -m / importlib), the exact false-positive
class discovered while auditing mind_universe/cli_entry.py (no ast.Import exists for either mechanism)."""
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_GIT_HERE = os.path.isdir(os.path.join(REPO, ".git")) or os.path.isfile(os.path.join(REPO, ".git"))   # MU-D15: copy-safe
spec = importlib.util.spec_from_file_location("scripts.mu_census", os.path.join(REPO, "scripts", "mu_census.py"))
mu_census = importlib.util.module_from_spec(spec)
sys.modules["scripts.mu_census"] = mu_census
spec.loader.exec_module(mu_census)


class CensusOrphanHeuristicTests(unittest.TestCase):
    """Exercises compute_reachability() directly: a small, fast, dependency-free unit test rather than a
    full main() run (which also needs a git-tracked tree and a real scripts/mu_mutation.py to census). The
    fixture file lives entirely OUTSIDE this repository's tests/ directory — it imports a module that does
    not exist, so it must never be picked up by the real `unittest discover -s tests`."""

    def setUp(self):
        self.product = ["mind_universe/used.py", "mind_universe/orphan.py", "mind_universe/dynamic_only.py"]
        self.imported_by = {"mind_universe.used": {"tests.test_fixture"}}   # only 'used' is statically imported
        self.fixture_dir = tempfile.mkdtemp(prefix="mu-census-fixture-")
        with open(os.path.join(self.fixture_dir, "test_fixture.py"), "w") as f:
            f.write("from mind_universe import used\n"
                    "import subprocess, sys\n"
                    "def test_x():\n"
                    "    used.helper()\n"
                    "    subprocess.run([sys.executable, '-m', \"mind_universe.dynamic_only\"])\n")

    def tearDown(self):
        shutil.rmtree(self.fixture_dir, ignore_errors=True)

    def _run(self):
        return mu_census.compute_reachability(self.product, ["test_fixture.py"], self.imported_by, self.fixture_dir)

    def test_orphan_flagged_used_module_not_flagged(self):
        r = self._run()
        self.assertTrue(r["mind_universe/orphan.py"]["orphan_candidate"])
        self.assertFalse(r["mind_universe/used.py"]["orphan_candidate"])
        self.assertEqual(r["mind_universe/used.py"]["imported_by_tests"], ["tests.test_fixture"])

    def test_dynamically_invoked_module_is_not_a_false_positive(self):
        r = self._run()
        self.assertFalse(r["mind_universe/dynamic_only.py"]["orphan_candidate"])
        self.assertEqual(r["mind_universe/dynamic_only.py"]["dynamically_referenced_in"], ["test_fixture.py"])
        self.assertEqual(r["mind_universe/dynamic_only.py"]["imported_by_tests"], [])   # reachable, but NOT via static import

    @unittest.skipUnless(_GIT_HERE, "no git in tree under test (MU-D15: copy-safe)")
    def test_real_repo_cli_entry_is_not_an_orphan(self):
        """Pins the actual defect found: mind_universe/cli_entry.py is exercised only via subprocess -m and
        importlib dynamic loading in the real test suite, and must not be miscounted as dead code."""
        real_tests = [r for r in mu_census.tracked_files() if r.startswith("tests/") and r.endswith(".py")]
        real_imported_by = {}
        modules = {r: mu_census.analyse(r) for r in mu_census.tracked_files() if r.endswith(".py")}
        graph = mu_census.import_graph(modules)
        for src, deps in graph.items():
            for d in deps:
                real_imported_by.setdefault(d, set()).add(src)
        r = mu_census.compute_reachability(["mind_universe/cli_entry.py"], real_tests, real_imported_by, REPO)
        self.assertFalse(r["mind_universe/cli_entry.py"]["orphan_candidate"])
        self.assertIn("tests/test_mu_platform.py", r["mind_universe/cli_entry.py"]["dynamically_referenced_in"])
        self.assertIn("tests/test_mu_plug_and_play_rehearsal.py", r["mind_universe/cli_entry.py"]["dynamically_referenced_in"])


if __name__ == "__main__":
    unittest.main()
