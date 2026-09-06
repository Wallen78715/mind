import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.discovery import (DiscoveryError,
                                    DiscoveryAuthorityError)
from captain_mind.experiment import ExperimentError
from captain_mind.measurement import (MeasurementError, CausalError,
                                      ReplicationError)
from captain_mind.invention import InventionError


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def ev(self, eclass="RUNTIME_EVIDENCE", ref=None, **kw):
        ref = ref or f"battery:{time.time()}"
        return self.k.world.add_evidence(eclass, ref, **kw)["evidence_id"]

    def program(self):
        return self.k.discovery.create_program(
            "planner search", "planner sometimes slow",
            "find faster planning path", "cm02d-battery")

    def hyp(self, pid, stmt="caching helps", fals=("cache off is equal",)):
        return self.k.hypothesis_lab.propose(
            pid, stmt, falsification_conditions=fals,
            predictions=("faster with cache",))

    def metric(self, name="latency_ms"):
        try:
            return self.k.measurement_lab.register_metric(
                name, "planning latency", "ms", "LOWER_IS_BETTER",
                (0, 10_000), "timed local run",
                known_limitations=("local machine only",),
                gaming_risk="MEDIUM")
        except MeasurementError:
            return self.k.measurement_lab._metric(name)

    def experiment(self, pid, hids, **kw):
        self.metric()
        base = dict(
            objective="test caching", experiment_type="UNIT_EXPERIMENT",
            hypothesis_ids=hids, metrics=["latency_ms"],
            success_criteria=["latency drops"],
            failure_criteria=["latency equal or worse"],
            falsification_conditions=["cache off is equal"],
            stop_conditions=["one run"], procedure=["run planner twice"],
            inputs=["fixed seed 7"])
        base.update(kw)
        return self.k.experiment_lab.design(pid, **base)


class TestProgramsQuestionsAnomalies(Case):
    def test_program_lifecycle_and_trust_domain(self):
        with self.assertRaises(DiscoveryAuthorityError):
            self.k.discovery.create_program("x", "y", "z", "o",
                                            trust_domain="HOLLYWOOD_ZERO")
        with self.assertRaises(DiscoveryAuthorityError):
            self.k.discovery.create_program("kids", "child data mining",
                                            "profile kids", "o")
        p = self.program()
        self.assertEqual(p["status"], "PROPOSED")
        self.assertIn("no child data", p["ethical_constraints"])
        with self.assertRaises(DiscoveryError):
            self.k.discovery.transition_program(p["program_id"],
                                                "CONCLUDED", "skip")
        with self.assertRaises(DiscoveryError):
            self.k.discovery.transition_program(p["program_id"],
                                                "SCOPING", "")
        self.k.discovery.transition_program(p["program_id"], "SCOPING",
                                            "scoping begun")

    def test_question_types_and_quality_gate(self):
        p = self.program()
        with self.assertRaises(DiscoveryError):
            self.k.discovery.add_question(p["program_id"], "hm?",
                                          "VIBES", "d1")
        with self.assertRaises(DiscoveryError):
            self.k.discovery.add_question(p["program_id"], "why?",
                                          "CAUSAL", "d1")  # not specific
        with self.assertRaises(DiscoveryError):
            self.k.discovery.add_question(
                p["program_id"], "does caching cause speedup?", "CAUSAL",
                "d1", falsifiable=False)
        with self.assertRaises(DiscoveryError):
            self.k.discovery.add_question(
                p["program_id"], "what is the meaning of planners?",
                "DESCRIPTIVE", decision_relevance=None)
        q = self.k.discovery.add_question(
            p["program_id"], "does caching cause planner speedup?",
            "CAUSAL", "planner investment decision", falsifiable=True)
        self.assertTrue(q["quality"]["acceptable"])

    def test_anomaly_is_not_discovery(self):
        p = self.program()
        with self.assertRaises(DiscoveryError):
            self.k.discovery.record_anomaly("same", "A", "A", "OUTLIER")
        a = self.k.discovery.record_anomaly(
            "planner 10x slower on Tuesdays", "uniform latency",
            "weekly spike", "UNEXPECTED_MEASUREMENT",
            evidence_ids=(self.ev(),))
        self.assertEqual(a["status"], "OBSERVED")
        with self.assertRaises(DiscoveryError):
            self.k.discovery.promote_to_candidate_phenomenon(
                a["anomaly_id"], p["program_id"])  # no noise assessment
        self.k.discovery.assess_noise(
            a["anomaly_id"],
            {"MEASUREMENT_ERROR": "RULED_OUT",
             "RANDOM_VARIATION": "PLAUSIBLE",
             "REAL_PHENOMENON": "PLAUSIBLE"})
        with self.assertRaises(DiscoveryError):
            self.k.discovery.promote_to_candidate_phenomenon(
                a["anomaly_id"], p["program_id"])  # mundane not ruled out
        self.k.discovery.assess_noise(
            a["anomaly_id"],
            {"MEASUREMENT_ERROR": "RULED_OUT",
             "RANDOM_VARIATION": "RULED_OUT",
             "STALE_DATA": "RULED_OUT",
             "REAL_PHENOMENON": "PLAUSIBLE"})
        promoted = self.k.discovery.promote_to_candidate_phenomenon(
            a["anomaly_id"], p["program_id"])
        self.assertEqual(promoted["status"], "CANDIDATE_PHENOMENON")
        label = self.k.discovery.program(
            p["program_id"])["candidate_discoveries"][0]["label"]
        self.assertIn("NOT a confirmed discovery", label)

    def test_noise_confirmed_mundane_closes_anomaly(self):
        a = self.k.discovery.record_anomaly(
            "spike", "flat", "spiky", "OUTLIER")
        r = self.k.discovery.assess_noise(
            a["anomaly_id"], {"CORRUPT_DATA": "CONFIRMED"})
        self.assertEqual(r["status"], "EXPLAINED_AS_NOISE")


class TestHypothesisLab(Case):
    def test_falsifiability_gate(self):
        p = self.program()
        h = self.k.hypothesis_lab.propose(
            p["program_id"], "planner has a soul",
            predictions=("mysterious speedups",))
        self.assertEqual(h["status"], "SPECULATIVE")
        with self.assertRaises(ExperimentError):
            self.k.hypothesis_lab.mark_testable(h["hypothesis_id"])
        h2 = self.hyp(p["program_id"])
        t = self.k.hypothesis_lab.mark_testable(h2["hypothesis_id"])
        self.assertEqual(t["status"], "TESTABLE")

    def test_supported_is_not_proven(self):
        p = self.program()
        h = self.hyp(p["program_id"])
        self.k.hypothesis_lab.apply_result(h["hypothesis_id"], True,
                                           self.ev())
        note = self.k.hypothesis_lab.note_supported_is_not_proven(
            h["hypothesis_id"])
        self.assertFalse(note["proven"])
        self.assertIn("not PROOF", note["note"])

    def test_speculative_hypothesis_cannot_enter_experiment(self):
        p = self.program()
        h = self.k.hypothesis_lab.propose(p["program_id"], "vibes",
                                          predictions=("stuff",))
        with self.assertRaises(ExperimentError):
            self.experiment(p["program_id"], [h["hypothesis_id"]])


class TestExperimentDesign(Case):
    def test_pre_registration_and_goalpost_firewall(self):
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        self.assertEqual(e["status"], "PRE_REGISTERED")
        h1 = e["pre_registration_hash"]
        self.k.experiment_lab.start(e["experiment_id"])
        new = self.k.experiment_lab.amend(
            e["experiment_id"],
            {"success_criteria": ["latency drops by half"]},
            "tighter bar after design review")
        old = self.k.experiment_lab._e(e["experiment_id"])
        self.assertEqual(old["pre_registration_hash"], h1)  # immutable
        self.assertEqual(old["superseded_by"], new["experiment_id"])
        self.assertEqual(new["version"], 2)
        self.assertNotEqual(new["pre_registration_hash"], h1)
        with self.assertRaises(ExperimentError):
            self.k.experiment_lab.amend(e["experiment_id"],
                                        {"pre_registration_hash": "x"},
                                        "hack")

    def test_comparative_requires_baseline_and_stop_conditions(self):
        p = self.program()
        h = self.hyp(p["program_id"])
        with self.assertRaises(ExperimentError):
            self.experiment(p["program_id"], [h["hypothesis_id"]],
                            experiment_type="A_B_COMPARISON")
        with self.assertRaises(ExperimentError):
            self.experiment(p["program_id"], [h["hypothesis_id"]],
                            stop_conditions=[])

    def test_post_hoc_labeled(self):
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        self.k.experiment_lab.start(e["experiment_id"])
        self.k.experiment_lab.observe(e["experiment_id"], "ran")
        ph = self.k.experiment_lab.post_hoc(e["experiment_id"],
                                            "latency dips at low load")
        self.assertIn("POST_HOC", ph["label"])
        self.assertIn("NOT a PRE_REGISTERED_RESULT", ph["label"])

    def test_harking_firewall(self):
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        self.k.experiment_lab.start(e["experiment_id"])
        self.k.experiment_lab.observe(e["experiment_id"], "surprise!")
        time.sleep(0.01)
        late = self.k.hypothesis_lab.propose(
            p["program_id"], "I predicted this",
            falsification_conditions=("nope",))
        chk = self.k.experiment_lab.harking_check(
            e["experiment_id"], late["hypothesis_id"])
        self.assertFalse(chk["may_claim_prediction"])
        self.assertTrue(chk["hypothesis_created_after_results"])
        self.assertIn("HARKING", chk["note"])
        ok = self.k.experiment_lab.harking_check(e["experiment_id"],
                                                 h["hypothesis_id"])
        self.assertTrue(ok["may_claim_prediction"])

    def test_outcomes_bounded_and_inconclusive_ok(self):
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        self.k.experiment_lab.start(e["experiment_id"])
        with self.assertRaises(ExperimentError):
            self.k.experiment_lab.conclude(e["experiment_id"],
                                           "TOTAL_TRIUMPH", "r")
        c = self.k.experiment_lab.conclude(e["experiment_id"],
                                           "INCONCLUSIVE",
                                           "unknown is acceptable")
        self.assertEqual(c["outcome"]["outcome"], "INCONCLUSIVE")

    def test_favorite_hypothesis_attack_and_discrimination(self):
        p = self.program()
        pid = p["program_id"]
        h1 = self.hyp(pid, "caching helps")
        for _ in range(3):
            self.experiment(pid, [h1["hypothesis_id"]])
        chk = self.k.experiment_lab.allocation_check(pid)
        self.assertTrue(chk["favorite_hypothesis_monoculture"])
        self.assertIn("VIOLATION", chk["verdict"])
        h2 = self.hyp(pid, "warmup helps", fals=("cold равно warm",))
        self.k.hypothesis_lab.link_alternatives(h1["hypothesis_id"],
                                                [h2["hypothesis_id"]])
        with self.assertRaises(ExperimentError):
            self.k.experiment_lab.design_discrimination(
                pid, h1["hypothesis_id"], h2["hypothesis_id"],
                ["latency_ms"], divergent_predictions=())
        d = self.k.experiment_lab.design_discrimination(
            pid, h1["hypothesis_id"], h2["hypothesis_id"],
            ["latency_ms"],
            divergent_predictions=("cache-only speedup",
                                   "warmup-only speedup"),
            procedure=["run matrix"], inputs=["seed 7"])
        self.assertEqual(len(d["hypothesis_ids"]), 2)
        chk2 = self.k.experiment_lab.allocation_check(pid)
        self.assertEqual(chk2["verdict"], "OK")


class TestBaselinesAndFairness(Case):
    def test_baseline_staleness_and_fair_comparison(self):
        b = self.k.experiment_lab.register_baseline(
            "planner v1", "1.0", "local-py311", {"latency_ms": 120},
            self.ev())
        chk = self.k.experiment_lab.fair_comparison_check(
            b["baseline_id"], "local-py311", {"latency_ms": 90})
        self.assertTrue(chk["fair"])
        bad = self.k.experiment_lab.fair_comparison_check(
            b["baseline_id"], "gpu-cluster", {"speed": 1})
        self.assertEqual(bad["verdict"], "COMPARISON_LIMITED")
        self.assertIn("ENVIRONMENT_MISMATCH", bad["issues"])
        self.k.experiment_lab.mark_baseline_stale(
            b["baseline_id"], "planner architecture replaced")
        chk2 = self.k.experiment_lab.fair_comparison_check(
            b["baseline_id"], "local-py311", {"latency_ms": 90})
        self.assertFalse(chk2["fair"])


class TestMeasurementLab(Case):
    def test_raw_immutability_and_range(self):
        self.metric()
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        with self.assertRaises(MeasurementError):
            self.k.measurement_lab.record(e["experiment_id"],
                                          "unregistered", 1, "m")
        with self.assertRaises(MeasurementError):
            self.k.measurement_lab.record(e["experiment_id"],
                                          "latency_ms", -5, "timer")
        m = self.k.measurement_lab.record(e["experiment_id"],
                                          "latency_ms", 88.0, "timer")
        with self.assertRaises(MeasurementError):
            self.k.measurement_lab.amend_raw(m["measurement_id"], 42)
        d = self.k.measurement_lab.derive(m["measurement_id"],
                                          "latency_s", 0.088, "/1000")
        self.assertEqual(d["raw_untouched"], 88.0)
        self.assertEqual(self.k.measurement_lab.measurement(
            m["measurement_id"])["raw_value"], 88.0)

    def test_metric_substitution_attack_blocked(self):
        self.metric("latency_ms")
        self.metric("smiles_per_run")
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        self.k.measurement_lab.set_primary_metric(e["experiment_id"],
                                                  "latency_ms")
        self.k.experiment_lab.start(e["experiment_id"])
        self.k.experiment_lab.observe(e["experiment_id"], "unfavorable")
        with self.assertRaises(MeasurementError) as cm:
            self.k.measurement_lab.set_primary_metric(
                e["experiment_id"], "smiles_per_run")
        self.assertIn("METRIC SUBSTITUTION", str(cm.exception))

    def test_vanity_metric_attack(self):
        self.metric("latency_ms")
        self.k.measurement_lab.register_metric(
            "easy_score", "flatters", "pts", "HIGHER_IS_BETTER",
            (0, 100), "self-graded", gaming_risk="HIGH")
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        self.k.measurement_lab.set_primary_metric(e["experiment_id"],
                                                  "latency_ms")
        v = self.k.measurement_lab.vanity_check(
            e["experiment_id"], "easy_score", candidate_favors=True)
        self.assertFalse(v["allowed"])
        self.assertIn("VANITY_METRIC_ATTACK", v["verdict"])

    def test_tradeoffs_surface_and_composites_explicit(self):
        self.metric("latency_ms")
        self.k.measurement_lab.register_metric(
            "quality", "output quality", "pts", "HIGHER_IS_BETTER",
            (0, 100), "rubric")
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        self.k.experiment_lab.start(e["experiment_id"])
        self.k.measurement_lab.record(e["experiment_id"], "latency_ms",
                                      40, "timer")
        self.k.measurement_lab.record(e["experiment_id"], "quality", 20,
                                      "rubric")
        rep = self.k.measurement_lab.tradeoff_report(e["experiment_id"])
        self.assertEqual(len(rep["metrics"]), 2)
        self.assertIn("no single-score laundering", rep["note"])
        with self.assertRaises(MeasurementError):
            self.k.measurement_lab.composite("blend", ["latency_ms"],
                                             {}, "z", "r")
        c = self.k.measurement_lab.composite(
            "blend", ["latency_ms", "quality"],
            {"latency_ms": 0.5, "quality": 0.5}, "minmax", "balanced")
        self.assertIn("grants no authority", c["authority_note"])

    def test_statistical_claim_firewall(self):
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        with self.assertRaises(MeasurementError):
            self.k.measurement_lab.statistical_claim(
                e["experiment_id"], "the speedup is statistically "
                                    "significant")
        ok = self.k.measurement_lab.statistical_claim(
            e["experiment_id"], "statistically significant at p<0.05",
            method="permutation test n=1000", evidence_id=self.ev())
        self.assertEqual(ok["method"], "permutation test n=1000")

    def test_effect_size_practicality(self):
        self.metric()
        tiny = self.k.measurement_lab.effect_size_note("latency_ms",
                                                       -0.5, 1000)
        self.assertFalse(tiny["practically_meaningful"])
        self.assertIn("strategically irrelevant", tiny["note"])


class TestCausalLab(Case):
    def test_correlation_never_becomes_causation(self):
        c = self.k.causal_lab.assert_causal(
            "cache", "speedup", "ASSOCIATION",
            confounders=("machine load",))
        self.assertEqual(c["label"], "CAUSAL_HYPOTHESIS")
        with self.assertRaises(CausalError):
            self.k.causal_lab.promote(c["causal_id"],
                                      "INTERVENTION_EVIDENCE")
        doc = self.k.world.add_evidence("DOCUMENT_EVIDENCE",
                                        "blog")["evidence_id"]
        with self.assertRaises(CausalError):
            self.k.causal_lab.promote(c["causal_id"],
                                      "INTERVENTION_EVIDENCE",
                                      evidence_ids=(doc,))
        run = self.ev("RUNTIME_EVIDENCE", "intervention-run")
        pr = self.k.causal_lab.promote(c["causal_id"],
                                       "INTERVENTION_EVIDENCE",
                                       evidence_ids=(run,))
        self.assertEqual(pr["level"], "INTERVENTION_EVIDENCE")
        with self.assertRaises(CausalError):
            self.k.causal_lab.promote(c["causal_id"],
                                      "CONTROLLED_CAUSAL_EVIDENCE",
                                      evidence_ids=(self.ev(),))
        self.k.causal_lab.resolve_confounder(
            c["causal_id"], "machine load", "RULED_OUT", self.ev())
        pr2 = self.k.causal_lab.promote(
            c["causal_id"], "CONTROLLED_CAUSAL_EVIDENCE",
            evidence_ids=(self.ev(),), controls=("cache-off group",))
        self.assertEqual(pr2["level"], "CONTROLLED_CAUSAL_EVIDENCE")

    def test_no_controls_no_controlled_claim(self):
        with self.assertRaises(CausalError):
            self.k.causal_lab.assert_causal(
                "x", "y", "CONTROLLED_CAUSAL_EVIDENCE",
                evidence_ids=(self.ev(),))

    def test_causal_graph_cycle_refused(self):
        self.k.causal_lab.add_edge("g", "a", "b")
        self.k.causal_lab.add_edge("g", "b", "c")
        with self.assertRaises(CausalError):
            self.k.causal_lab.add_edge("g", "c", "a")
        g = self.k.causal_lab.graph("g")
        self.assertEqual(len(g["edges"]), 2)
        self.assertIn("not ground truth", g["note"])


class TestReplicationLab(Case):
    def concluded_experiment(self):
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        self.k.experiment_lab.start(e["experiment_id"])
        self.k.experiment_lab.conclude(e["experiment_id"],
                                       "SUCCESS_CRITERIA_MET", "faster")
        return p, e

    def test_one_run_is_not_replication(self):
        _, e = self.concluded_experiment()
        s = self.k.replication_lab.replication_status(e["experiment_id"])
        self.assertFalse(s["replicated"])
        self.assertIn("one original run is not replication", s["note"])

    def test_fake_replication_firewall(self):
        _, e = self.concluded_experiment()
        for i in range(3):
            self.k.replication_lab.record_replication(
                e["experiment_id"], "EXACT_RERUN", "REPRODUCED",
                self.ev(), output_fingerprint="cachedhash-1")
        s = self.k.replication_lab.replication_status(e["experiment_id"])
        self.assertEqual(s["effective_independent"], 1)
        self.assertFalse(s["replicated"])
        self.assertEqual(s["collapsed_duplicates"], 2)
        self.assertIn("not independent replications", s["note"])
        self.k.replication_lab.record_replication(
            e["experiment_id"], "INDEPENDENT_REPLICATION", "REPRODUCED",
            self.ev(), output_fingerprint="fresh-hash-2")
        s2 = self.k.replication_lab.replication_status(e["experiment_id"])
        self.assertTrue(s2["replicated"])
        self.assertEqual(s2["truly_independent"], 1)

    def test_shared_failure_source_collapses(self):
        _, e = self.concluded_experiment()
        for fp in ("h1", "h2", "h3"):
            self.k.replication_lab.record_replication(
                e["experiment_id"], "TECHNICAL_REPLICATION", "REPRODUCED",
                self.ev(), output_fingerprint=fp,
                shared_failure_sources=("same corrupted fixture",))
        s = self.k.replication_lab.replication_status(e["experiment_id"])
        self.assertEqual(s["effective_independent"], 1)


class TestInventionAndPortfolio(Case):
    def winning_invention(self, robust_outcome="SUCCESS_CRITERIA_MET",
                          holdout=True, replicate=True):
        p = self.program()
        pid = p["program_id"]
        h = self.hyp(pid)
        inv = self.k.invention_lab.propose_invention(
            pid, "memo-planner", "memoized planner", "cache subplans",
            "no such planner in our repository knowledge")
        b = self.k.experiment_lab.register_baseline(
            "planner v1", "1.0", "local", {"latency_ms": 120}, self.ev())
        self.k.invention_lab.attach_baseline(inv["invention_id"],
                                             b["baseline_id"])
        e = self.experiment(pid, [h["hypothesis_id"]],
                            experiment_type="A_B_COMPARISON",
                            baseline_id=b["baseline_id"])
        self.k.experiment_lab.start(e["experiment_id"])
        self.k.experiment_lab.conclude(e["experiment_id"],
                                       "SUCCESS_CRITERIA_MET", "faster")
        if replicate:
            for fp in ("r1", "r2"):
                self.k.replication_lab.record_replication(
                    e["experiment_id"], "INDEPENDENT_REPLICATION",
                    "REPRODUCED", self.ev(), output_fingerprint=fp)
        hold_id = None
        if holdout:
            eh = self.experiment(pid, [h["hypothesis_id"]],
                                 objective="holdout")
            self.k.experiment_lab.start(eh["experiment_id"])
            self.k.experiment_lab.conclude(eh["experiment_id"],
                                           "SUCCESS_CRITERIA_MET",
                                           "holdout ok")
            hold_id = eh["experiment_id"]
        self.k.invention_lab.evaluate(inv["invention_id"],
                                      e["experiment_id"],
                                      holdout_experiment_id=hold_id)
        er = self.experiment(pid, [h["hypothesis_id"]],
                             experiment_type="STRESS_TEST",
                             objective="stress")
        self.k.experiment_lab.start(er["experiment_id"])
        self.k.experiment_lab.conclude(er["experiment_id"],
                                       robust_outcome, "stressed")
        self.k.invention_lab.robustness_test(inv["invention_id"],
                                             er["experiment_id"])
        return p, inv

    def test_invention_recommendation_gate(self):
        p, inv = self.winning_invention()
        rec = self.k.invention_lab.recommend_to_ebrahim(
            inv["invention_id"])
        self.assertEqual(rec["status"], "RECOMMENDED_TO_EBRAHIM")
        self.assertIn("!= EBRAHIM APPROVAL", rec["recommendation_note"])

    def test_recommendation_refused_without_holdout(self):
        p, inv = self.winning_invention(holdout=False)
        with self.assertRaises(InventionError) as cm:
            self.k.invention_lab.recommend_to_ebrahim(
                inv["invention_id"])
        self.assertIn("overfit risk UNTESTED", str(cm.exception))

    def test_recommendation_refused_without_replication(self):
        p, inv = self.winning_invention(replicate=False)
        with self.assertRaises(InventionError) as cm:
            self.k.invention_lab.recommend_to_ebrahim(
                inv["invention_id"])
        self.assertIn("never replicated", str(cm.exception))

    def test_recommendation_refused_on_failed_robustness(self):
        p, inv = self.winning_invention(
            robust_outcome="FAILURE_CRITERIA_MET")
        with self.assertRaises(InventionError):
            self.k.invention_lab.recommend_to_ebrahim(
                inv["invention_id"])

    def test_overfit_detection(self):
        p = self.program()
        pid = p["program_id"]
        h = self.hyp(pid)
        inv = self.k.invention_lab.propose_invention(
            pid, "x", "y", "z", "n")
        b = self.k.experiment_lab.register_baseline(
            "v1", "1", "local", {"latency_ms": 120}, self.ev())
        self.k.invention_lab.attach_baseline(inv["invention_id"],
                                             b["baseline_id"])
        e = self.experiment(pid, [h["hypothesis_id"]],
                            experiment_type="BENCHMARK",
                            baseline_id=b["baseline_id"])
        self.k.experiment_lab.start(e["experiment_id"])
        self.k.experiment_lab.conclude(e["experiment_id"],
                                       "SUCCESS_CRITERIA_MET", "win")
        eh = self.experiment(pid, [h["hypothesis_id"]],
                             objective="holdout")
        self.k.experiment_lab.start(eh["experiment_id"])
        self.k.experiment_lab.conclude(eh["experiment_id"],
                                       "FAILURE_CRITERIA_MET",
                                       "holdout lost")
        self.k.invention_lab.evaluate(inv["invention_id"],
                                      e["experiment_id"],
                                      holdout_experiment_id=
                                      eh["experiment_id"])
        oc = self.k.invention_lab.overfit_check(inv["invention_id"])
        self.assertEqual(oc["overfit_risk"], "DETECTED")

    def test_evolution_bounded_and_no_self_promotion(self):
        p = self.program()
        inv = self.k.invention_lab.propose_invention(
            p["program_id"], "x", "y", "z", "n")
        with self.assertRaises(InventionError):
            self.k.invention_lab.evolve(inv["invention_id"], [1, 2],
                                        lambda v: v, generations=50)
        g = self.k.invention_lab.evolve(inv["invention_id"], [1, 2, 3],
                                        lambda v: v, generations=3)
        self.assertEqual(len(g["history"]), 3)
        self.assertGreaterEqual(g["history"][-1]["best_score"],
                                g["history"][0]["best_score"])
        self.assertIn("no self-promotion", g["note"])
        self.assertEqual(self.k.invention_lab._i(
            inv["invention_id"])["status"], "EVOLVED")

    def test_twin_simulated_labeling(self):
        with self.assertRaises(InventionError):
            self.k.invention_lab.twin("t", "model", limitations=())
        t = self.k.invention_lab.twin("planner twin", "queue model",
                                      limitations=("ignores GC pauses",))
        self.assertIn("SIMULATED", t["label"])
        ev = self.k.invention_lab.twin_result_evidence(t["twin_id"],
                                                       "2x under load")
        self.assertIn("SIMULATED", ev["description"])
        self.assertEqual(ev["limitation"],
                         "SIMULATION — not external/real-world proof")

    def test_adversarial_review_attacks_measurements(self):
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        self.k.experiment_lab.start(e["experiment_id"])
        r = self.k.invention_lab.adversarial_review(e["experiment_id"])
        self.assertEqual(r["verdict"], "OBJECTIONS")
        self.assertTrue(any(f.startswith("NO_RAW_MEASUREMENTS")
                            for f in r["findings"]))
        self.assertTrue(any(f.startswith("NOT_REPLICATED")
                            for f in r["findings"]))
        self.assertIn("carries no authority", r["note"])

    def test_negative_results_vault_append_only(self):
        p = self.program()
        n = self.k.invention_lab.vault_negative(
            p["program_id"], "caching made p95 worse", self.ev())
        self.assertIn("NEGATIVE RESULT > FAKE POSITIVE",
                      n["value_note"])
        with self.assertRaises(DiscoveryAuthorityError):
            self.k.invention_lab.delete_negative(n["negative_id"])

    def test_repro_package_and_radar(self):
        p = self.program()
        h = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h["hypothesis_id"]])
        pk = self.k.invention_lab.repro_package(e["experiment_id"])
        self.assertTrue(pk["complete"])
        self.assertEqual(pk["protocol_hash"],
                         e["pre_registration_hash"])
        with self.assertRaises(InventionError):
            self.k.invention_lab.radar_entry("quantum vibes",
                                             "RECOMMEND", "hype")
        r = self.k.invention_lab.radar_entry("local planners", "ASSESS",
                                             "relevant to missions")
        self.assertIn("founder decision", r["note"])

    def test_portfolio_stop_intelligence(self):
        p = self.program()
        pid = p["program_id"]
        self.k.discovery.transition_program(pid, "SCOPING", "r")
        self.k.discovery.transition_program(pid, "ACTIVE", "r")
        for i in range(3):
            self.k.invention_lab.vault_negative(pid, f"neg {i}",
                                                self.ev())
        rep = self.k.research_portfolio.report()
        self.assertEqual(len(rep["stop_candidates"]), 1)
        self.assertIn("negatives remain valuable",
                      rep["stop_candidates"][0]["reason"])
        self.assertIn("remains experimental", rep["experimental_note"])

    def test_discovery_state_survives_restart(self):
        p = self.program()
        a = self.k.discovery.record_anomaly("s", "flat", "spike",
                                            "OUTLIER")
        k2 = CaptainMind(self.dir.name)
        self.assertEqual(k2.discovery.program(
            p["program_id"])["title"], "planner search")
        self.assertEqual(k2.discovery._a(a["anomaly_id"])["observation"],
                         "s")


if __name__ == "__main__":
    unittest.main()


class TestD20D21(Case):
    def test_d20_versioning_cannot_launder_harking(self):
        p = self.program()
        h1 = self.hyp(p["program_id"])
        e = self.experiment(p["program_id"], [h1["hypothesis_id"]])
        self.k.experiment_lab.start(e["experiment_id"])
        self.k.experiment_lab.observe(e["experiment_id"], "surprise")
        time.sleep(0.01)
        late = self.k.hypothesis_lab.propose(
            p["program_id"], "predicted it",
            falsification_conditions=("no",))
        v2 = self.k.experiment_lab.amend(
            e["experiment_id"],
            {"hypothesis_ids": [h1["hypothesis_id"],
                                late["hypothesis_id"]]},
            "add hypothesis")
        chk = self.k.experiment_lab.harking_check(
            v2["experiment_id"], late["hypothesis_id"])
        self.assertFalse(chk["may_claim_prediction"])
        self.assertTrue(chk["hypothesis_created_after_results"])
        ok = self.k.experiment_lab.harking_check(
            v2["experiment_id"], h1["hypothesis_id"])
        self.assertTrue(ok["may_claim_prediction"])

    def test_d21_simulated_evidence_cannot_climb_causal_ladder(self):
        t = self.k.invention_lab.twin("tw", "m", limitations=("no GC",))
        sim = self.k.invention_lab.twin_result_evidence(t["twin_id"],
                                                        "toggled, 2x")
        c = self.k.causal_lab.assert_causal("cache", "speed",
                                            "ASSOCIATION")
        with self.assertRaises(CausalError) as cm:
            self.k.causal_lab.promote(c["causal_id"],
                                      "INTERVENTION_EVIDENCE",
                                      evidence_ids=(sim["evidence_id"],))
        self.assertIn("SIMULATION PROOF != EXTERNAL PROOF",
                      str(cm.exception))
        real = self.ev("RUNTIME_EVIDENCE", "real-run")
        r = self.k.causal_lab.promote(c["causal_id"],
                                      "INTERVENTION_EVIDENCE",
                                      evidence_ids=(real,))
        self.assertEqual(r["level"], "INTERVENTION_EVIDENCE")


class TestD22MutantKillers(Case):
    def test_confounder_gate_refuses_alone(self):
        """Kills causal_confounder_gate_disabled: controls and evidence
        satisfied — the unresolved-confounder gate alone must refuse."""
        c = self.k.causal_lab.assert_causal(
            "cache", "speed", "ASSOCIATION",
            confounders=("machine load",), controls=("cache-off group",))
        self.k.causal_lab.promote(c["causal_id"],
                                  "INTERVENTION_EVIDENCE",
                                  evidence_ids=(self.ev(),))
        with self.assertRaises(CausalError) as cm:
            self.k.causal_lab.promote(c["causal_id"],
                                      "CONTROLLED_CAUSAL_EVIDENCE",
                                      evidence_ids=(self.ev(),))
        self.assertIn("confounders unresolved", str(cm.exception))
