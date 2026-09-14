"""Meta-Mind package 3 battery (§5.21-§5.30)."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from mind_universe import character_mind as cm, epistemic as ep, film_mind as fm, knowledge as kn, meta_mind as mm
from mind_universe import meta_mind2 as mm2, meta_mind3 as mm3, ownership as own, runtime_root as rr, universe as uv

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def prov(uid="u1"):
    return ep.make_provenance("script:v1", "SCRIPT", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-mm3-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        self.u = uv.Universe(self.root.path, "u1", self.audit)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.m1 = mm.MetaMind(self.root.path, self.u, self.audit)
        self.m2 = mm2.MetaMind2(self.root.path, self.u, self.m1, audit=self.audit)
        self.m3 = mm3.MetaMind3(self.root.path, self.u, self.m1, self.m2, self.audit)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.f.register_scene("sc1", 1, 5.0, prov(), characters=[self.alex])
        self.c.observe(self.alex, "sc1", "GOAL", "escape", "e1", prov())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class CeilingAndProofTests(_Base):
    def test_truth_ceiling_never_exceeds_transition_table(self):
        self.assertEqual(self.m3.truth_ceiling([])["ceiling"], "UNKNOWN")
        self.assertEqual(self.m3.truth_ceiling([{"truth": "INFERENCE", "source_family": "a"}, {"truth": "INFERENCE", "source_family": "b"}])["ceiling"], "INFERENCE")
        self.assertEqual(self.m3.truth_ceiling([{"truth": "OBSERVATION", "source_family": "a"}])["ceiling"], "OBSERVATION")
        self.assertEqual(self.m3.truth_ceiling([{"truth": "OBSERVATION", "source_family": "a"}, {"truth": "OBSERVATION", "source_family": "a"}])["ceiling"], "OBSERVATION")
        self.assertEqual(self.m3.truth_ceiling([{"truth": "OBSERVATION", "source_family": "a"}, {"truth": "OBSERVATION", "source_family": "b"}])["ceiling"], "FACT")
        self.assertEqual(self.m3.truth_ceiling([{"truth": "OBSERVATION", "source_family": "a"}, {"truth": "CONFLICTED", "source_family": "b"}])["ceiling"], "CONFLICTED")
        self.assertEqual(self.m3.truth_ceiling([{"truth": "PROPOSAL", "source_family": "a"}], founder_statement_verified=True)["ceiling"], "CANON")
        self.assertEqual(self.m3.truth_ceiling([{"truth": "HYPOTHESIS", "source_family": "a"}], founder_statement_verified=True)["ceiling"], "HYPOTHESIS")
        self.assertEqual(self.m3.truth_ceiling([{"truth": "CREATIVE_JUDGMENT", "source_family": "a"}])["ceiling"], "CREATIVE_JUDGMENT")

    def test_claim_to_proof(self):
        c = self.m3.compile_proof("Scene 12 is required", "FACT", current_class="INFERENCE")
        self.assertTrue(c["requirements"][0].startswith("FORBIDDEN"))
        c = self.m3.compile_proof("The key is in the harbour", "FACT", current_class="OBSERVATION", has_families=1)
        self.assertIn("independent evidence", c["requirements"][0]); self.assertFalse(c["promotable"])
        for i in range(len(c["requirements"])):
            c = self.m3.satisfy(c["claim_id"], i, "ev:%d" % i)
        self.assertTrue(c["promotable"])
        c2 = self.m3.compile_proof("x", "CANON", current_class="PROPOSAL", founder_statement=False)
        for i in range(len(c2["requirements"])):
            c2 = self.m3.satisfy(c2["claim_id"], i, "ev")
        self.assertFalse(c2["promotable"])   # founder statement NOT PRESENT blocks
        with self.assertRaises(mm3.MetaMind3Error):
            self.m3.satisfy(c2["claim_id"], 0, "")
        with self.assertRaises(mm3.MetaMind3Error):
            self.m3.compile_proof("x", "VERIFIED")

    def test_proof_coverage_over_the_real_repo_has_no_islands(self):
        cov = self.m3.proof_coverage(REPO)
        self.assertEqual(cov["islands"], [])
        for law in ("NO_TELEPATHY", "INFERENCE_NE_FACT", "TEMP_NE_CLEARED", "MAJORITY_NEVER_PROMOTES", "STALE_NEVER_PUBLISHED"):
            self.assertTrue(cov["laws"][law]["mutants"], law); self.assertTrue(cov["laws"][law]["tests"], law)
        empty = tempfile.mkdtemp()
        try:
            self.assertEqual(len(self.m3.proof_coverage(empty)["islands"]), len(mm3.PERMANENT_LAWS))
        finally:
            shutil.rmtree(empty, ignore_errors=True)


class ProofCoverageReadsDeclaredMutantsTests(_Base):
    def test_mutant_with_parentheses_in_replacement_is_seen(self):
        """MU-D14: regex scraping hid mutants whose replacement text contained ')'."""
        import tempfile
        repo = tempfile.mkdtemp(prefix="mu-cov-")
        os.makedirs(os.path.join(repo, "tests")); os.makedirs(os.path.join(repo, "scripts"))
        with open(os.path.join(repo, "tests", "test_mu_x.py"), "w") as f:
            f.write("def test_canon_untouched(): pass\ndef test_telepathy_refused(): pass\n")
        with open(os.path.join(repo, "scripts", "mu_mutation.py"), "w") as f:
            f.write('X_MUTATIONS = [("x_writes_canon", "mind_universe/a.py", "old", '
                    '"_f = self.universe._load(\\"facts\\"); self.universe._save(\\"facts\\", _f)", "CANON_WRITE_BY_MIND")]\n'
                    'Y_MUTATIONS = [("y_telepathy", "mind_universe/b.py", "old", "new", "TELEPATHY")]\n'
                    'NOT_A_LIST_MUTATIONS = 3\n')
        cov = self.m3.proof_coverage(repo)
        self.assertEqual(cov["laws"]["DERIVED_NEVER_WRITES_CANON"]["mutants"], ["x_writes_canon"])
        self.assertEqual(cov["laws"]["NO_TELEPATHY"]["mutants"], ["y_telepathy"])
        self.assertTrue(cov["laws"]["DERIVED_NEVER_WRITES_CANON"]["proven"])
        self.assertEqual(cov["partial"], [l for l in cov["partial"] if l not in ("DERIVED_NEVER_WRITES_CANON", "NO_TELEPATHY")])

    def test_real_repo_has_no_partials_either(self):
        cov = self.m3.proof_coverage(REPO)
        self.assertEqual(cov["partial"], [], cov["partial"])


class DriftAndContaminationTests(_Base):
    def test_architecture_drift_finds_planted_problems(self):
        self.u.assert_fact(self.alex, "status", "alive", prov(), valid_from=0)   # UNIVERSE/facts.json exists
        self.assertEqual(self.m3.architecture_drift()["count"], 0)
        # plant: derived record claiming CANON; shadow canon file in MIND (duplicate of a real canon file); an orphan
        arc = self.c._load("arc"); oid = list(arc)[0]; arc[oid]["truth"] = "CANON"; arc["p"] = {"truth": "VERIFIED"}; self.c._save("arc", arc)
        self.c.store.write_json("facts.json", {})
        open(os.path.join(self.root.path, "stray.json"), "w").close()
        kinds = sorted(f["kind"] for f in self.m3.architecture_drift()["findings"])
        self.assertEqual(kinds, ["COMPETING_TAXONOMY", "DERIVED_LAYER_CLAIMS_AUTHORITY", "DUPLICATE_OWNERSHIP", "ORPHAN_FILE", "SHADOW_DATABASE"])

    def test_contamination_probe(self):
        u2 = uv.Universe(self.root.path, "u2", self.audit)
        bob = u2.create_entity("CHARACTER", "Bob", prov("u2"))["entity_id"]
        self.assertEqual(self.m3.contamination_probe(["u2"])["count"], 0)
        arc = self.c._load("arc"); arc["leak"] = {"character": bob, "truth": "INFERENCE", "provenance": prov()}; self.c._save("arc", arc)
        r = self.m3.contamination_probe(["u2"])
        self.assertEqual(r["findings"][0]["kind"], "FOREIGN_ENTITY_IN_DERIVED_STORE"); self.assertEqual(r["findings"][0]["entity"], bob)
        self.assertEqual(r["hz"]["status"], "NOT CONNECTED")
        with self.assertRaises(own.OwnershipViolation):
            self.m3.contamination_probe(["../u2"])


class OverrideLearningDebtRegressionTests(_Base):
    def test_override_semantics_and_learning_firewall(self):
        o = self.m3.override_semantics("rec:1", target_class="PROPOSAL", affected_store="decisions.json")
        self.assertIn("FOUNDER", o["overridable_by"]); self.assertIn("STALE", o["downstream_stale"])
        with self.assertRaises(mm3.MetaMind3Error):
            self.m3.learn("PRODUCTION_CODE", "def x(): pass", "st", "e")
        with self.assertRaises(mm3.MetaMind3Error):
            self.m3.learn("TASTE_MEMORY", "prefers dry humour", None, "e")
        with self.assertRaises(mm3.MetaMind3Error):
            self.m3.learn("HEURISTIC", "import os; os.system('x')", None, "e")
        with self.assertRaises(mm3.MetaMind3Error):
            self.m3.learn("HEURISTIC", "prefer fewer cuts in dialogue scenes", None, "")
        l = self.m3.learn("HEURISTIC", "prefer fewer cuts in dialogue scenes", None, "review:2")
        self.assertEqual(l["truth"], "INFERENCE")
        self.m3.learn("TASTE_MEMORY", "dry humour", "stmt:founder-1", "review:3")
        evs = [e["event"] for e in self.audit.entries()]
        self.assertIn("LEARNING_TARGET_REFUSED", evs); self.assertIn("UNGOVERNED_LEARNING_REFUSED", evs); self.assertIn("CODE_LEARNING_REFUSED", evs)

    def test_debt_registers(self):
        e = self.m3.epistemic_debt("WEAK_EVIDENCE", "harbour date rests on one email", ["unk_1"])
        c = self.m3.creative_debt("UNRESOLVED_SETUP", "the red key is set up in sc1 with no payoff yet", ["spm_1"])
        self.assertFalse(c["defect"]); self.assertEqual(c["truth"], "CREATIVE_JUDGMENT")
        with self.assertRaises(mm3.MetaMind3Error):
            self.m3.epistemic_debt("VIBES", "x", [])
        self.m1.advance_source("script:v1", "v2", "delivery")
        r = self.m3.debt_report()
        self.assertEqual(len(r["epistemic"]["open"]), 1); self.assertEqual(len(r["epistemic"]["auto_detected"]), 2)
        with self.assertRaises(mm3.MetaMind3Error):
            self.m3.pay_debt("EPISTEMIC", e["debt_id"], "")
        self.m3.pay_debt("EPISTEMIC", e["debt_id"], "port:email-2")
        self.assertEqual(self.m3.debt_report()["epistemic"]["paid"], 1)

    def test_regression_suite(self):
        before = self.m3.invariants()
        self.assertEqual((before["unknown_preservation"], before["dissent_preservation"], before["isolation"]), (0, 0, 0))
        r = self.m3.regression(before, self.m3.invariants(), "feature-x")
        self.assertEqual(r["verdict"], "PASS")
        arc = self.c._load("arc"); oid = list(arc)[0]; arc[oid]["truth"] = "FACT"; self.c._save("arc", arc)
        after = self.m3.invariants()
        r = self.m3.regression(before, after, "feature-y")
        self.assertEqual(r["verdict"], "REGRESSION")
        self.assertEqual(sorted(x["invariant"] for x in r["regressed"]), ["isolation", "unknown_preservation"])
        r = self.m3.regression({**before, "founder_authority": 5}, {**before, "founder_authority": 3}, "feature-z")
        self.assertEqual(r["regressed"][0]["invariant"], "founder_authority")

    def test_canon_untouched(self):
        fp = own.fingerprint([self.u.store.base])
        self.m3.truth_ceiling([{"truth": "OBSERVATION", "source_family": "a"}]); self.m3.architecture_drift()
        self.m3.contamination_probe([]); self.m3.debt_report(); self.m3.invariants(); self.m3.proof_coverage(REPO)
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base]), "universe canon")


if __name__ == "__main__":
    unittest.main()
