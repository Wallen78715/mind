"""FINAL CLOSURE §010 — the Brain Passport is derived from machine truth and carries no unsupported claim."""
import os
import subprocess
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import mind_brain_passport as bp   # noqa: E402


class BrainPassportTests(unittest.TestCase):
    def test_the_committed_passport_equals_a_fresh_derivation(self):
        with open(bp.OUT, encoding="utf-8") as f:
            self.assertEqual(f.read(), bp.render(bp.build()), "passport drifted from machine truth: regenerate it")

    def test_every_limitation_cites_an_existing_owning_test(self):
        names = bp._test_names()
        self.assertTrue(bp.LIMITATIONS)
        for text, test in bp.LIMITATIONS:
            self.assertIn(test, names, text)

    def test_a_limitation_without_an_owning_test_is_refused(self):
        saved = list(bp.LIMITATIONS)
        try:
            bp.LIMITATIONS.append(("an unproven limitation", "test_that_does_not_exist_anywhere"))
            with self.assertRaises(SystemExit):
                bp.build()
        finally:
            bp.LIMITATIONS[:] = saved

    def test_the_passport_claims_no_independence_and_no_connection(self):
        p = bp.build()
        self.assertTrue(p["independent_assurance"].startswith("NONE"))
        self.assertEqual(p["external_state"]["model_provider"], "NOT_CONFIGURED")
        self.assertEqual(p["external_state"]["hollywood_zero"], "NOT CONNECTED")
        self.assertEqual(p["external_state"]["captain_bridge"], "NONE")
        self.assertEqual(p["write_boundary"]["captain"], "FORBIDDEN")
        for ceiling in ("not independently audited or assured", "not production ready", "not filmmaker validated"):
            self.assertIn(ceiling, p["claim_ceiling"])

    def test_identity_constants_match_the_repository_tags(self):
        if subprocess.run(["git", "-C", REPO, "rev-parse", "--git-dir"], capture_output=True).returncode != 0:
            self.skipTest("no git metadata in this copy (e.g. a mutation-harness candidate); verified where git exists")
        for key in ("canonical_baseline", "candidate_lineage", "frozen_predecessor"):
            ident = bp.IDENTITY[key]
            got = subprocess.run(["git", "-C", REPO, "rev-parse", ident["tag"] + "^{commit}"], capture_output=True, text=True).stdout.strip()
            self.assertEqual(got, ident["commit"], key)


if __name__ == "__main__":
    unittest.main()


class PackageManifestTests(unittest.TestCase):
    """FINAL CLOSURE freeze-gate finding: the committed manifest named the commit it was generated at and three of its
    thirty-one artefact hashes had gone stale, so the freeze was stopped. The manifest never hashes itself, and this
    test fails the moment any listed artefact drifts — a stale manifest can no longer ship."""

    def setUp(self):
        sys.path.insert(0, os.path.join(REPO, "scripts"))
        import mind_package_manifest as pm
        self.pm = pm

    def test_no_listed_artefact_has_drifted(self):
        self.assertEqual(self.pm.drift(), [], "regenerate: python3 scripts/mind_package_manifest.py")

    def test_the_manifest_never_hashes_itself(self):
        self.assertNotIn(self.pm.SELF, self.pm.build()["artefact_sha256"])

    def test_every_listed_artefact_exists_and_the_list_is_not_empty(self):
        listed = self.pm.build()["artefact_sha256"]
        self.assertGreater(len(listed), 20)
        for rel in listed:
            self.assertTrue(os.path.exists(os.path.join(REPO, rel)), rel)
