import json
import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.models import (SyntheticAdapter, ModelBrainError,
                                 ModelIntegrityError, RoutingRefused,
                                 ActivationRefused)
from captain_mind.capability import CapabilityState
from captain_mind.memory import _record_hash

CORPUS = [{"input": f"q{i}", "expected": f"a{i}", "solvable_at": i / 10}
          for i in range(1, 11)]


class ModelCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.mb = self.k.model_brain
        self.local = SyntheticAdapter("lionbrand", "local-planner", 0.7, 0.0,
                                      5, "LOCAL_REAL")
        self.simA = SyntheticAdapter("extA", "sim-reasoner-a", 0.9, 2.0,
                                     300, "SIMULATED")
        self.simB = SyntheticAdapter("extB", "sim-reasoner-b", 0.5, 0.5,
                                     100, "SIMULATED")
        self.mb.register_model("lionbrand", "local-planner", "REASONING",
                               CapabilityState.LOCAL_REAL, adapter=self.local,
                               cost_per_call=0.0, latency_ms=5,
                               evidence="runs locally in battery",
                               approved_uses=(), forbidden_uses=("child_data",))
        self.mb.register_model("extA", "sim-reasoner-a", "REASONING",
                               CapabilityState.SIMULATED, adapter=self.simA,
                               cost_per_call=2.0, latency_ms=300)
        self.mb.register_model("extB", "sim-reasoner-b", "REASONING",
                               CapabilityState.NOT_CONNECTED,
                               cost_per_call=0.5, latency_ms=100)

    def tearDown(self):
        self.dir.cleanup()


class TestRegistryTruth(ModelCase):
    def test_record_has_spec_fields(self):
        m = self.mb.model_truth("lionbrand/local-planner")
        for f in ("provider", "model_id", "capability_class", "status",
                  "adapter_status", "verification_status", "benchmark_evidence",
                  "cost_per_call", "latency_ms", "limitations", "approved_uses",
                  "forbidden_uses", "last_tested", "version", "provenance"):
            self.assertIn(f, m)

    def test_executable_status_requires_evidence(self):
        with self.assertRaises(ModelBrainError):
            self.mb.register_model("x", "fake-proven", "REASONING",
                                   CapabilityState.PROVEN)

    def test_unavailable_providers_stay_not_connected(self):
        self.assertEqual(self.mb.model_truth("extB/sim-reasoner-b")["status"],
                         "NOT CONNECTED")

    def test_unknown_class_and_model_refused(self):
        with self.assertRaises(ModelBrainError):
            self.mb.register_model("x", "y", "TELEPATHY",
                                   CapabilityState.NOT_BUILT)
        with self.assertRaises(ModelBrainError):
            self.mb.model_truth("ghost/model")


class TestArena(ModelCase):
    def bench(self):
        return self.mb.define_benchmark("reasoning-v1", "REASONING", CORPUS)

    def test_framework_local_real_results_labeled_by_reality(self):
        b = self.bench()
        run = self.mb.run_benchmark(b["bench_id"],
                                    ["lionbrand/local-planner",
                                     "extA/sim-reasoner-a",
                                     "extB/sim-reasoner-b"])
        self.assertEqual(run["framework_reality"], "LOCAL_REAL")
        by = {r["key"]: r for r in run["results"]}
        self.assertEqual(by["lionbrand/local-planner"]["reality"], "LOCAL_REAL")
        self.assertEqual(by["extA/sim-reasoner-a"]["reality"], "SIMULATED")
        self.assertEqual(by["extB/sim-reasoner-b"]["reality"], "NOT CONNECTED")
        self.assertIsNone(by["extB/sim-reasoner-b"]["score"])
        self.assertTrue(any("SIMULATED" in l for l in run["limitations"]))

    def test_deterministic_scores_and_winner(self):
        b = self.bench()
        r1 = self.mb.run_benchmark(b["bench_id"], ["lionbrand/local-planner",
                                                   "extA/sim-reasoner-a"])
        r2 = self.mb.run_benchmark(b["bench_id"], ["lionbrand/local-planner",
                                                   "extA/sim-reasoner-a"])
        s1 = {r["key"]: r["score"] for r in r1["results"]}
        s2 = {r["key"]: r["score"] for r in r2["results"]}
        self.assertEqual(s1, s2)
        self.assertEqual(r1["winner"], "extA/sim-reasoner-a")
        self.assertEqual(s1["lionbrand/local-planner"], 0.7)

    def test_malformed_corpus_and_adapter_failure(self):
        with self.assertRaises(ModelBrainError):
            self.mb.define_benchmark("bad", "REASONING", [{"input": "x"}])
        broken = SyntheticAdapter("brk", "boom", 0.5, 0, 1, "SIMULATED",
                                  fail=True)
        self.mb.register_model("brk", "boom", "REASONING",
                               CapabilityState.SIMULATED, adapter=broken)
        b = self.bench()
        run = self.mb.run_benchmark(b["bench_id"], ["brk/boom"])
        row = run["results"][0]
        self.assertEqual(row["score"], 0.0)
        self.assertEqual(row["errors"], len(CORPUS))

    def test_benchmark_tamper_detected(self):
        b = self.bench()
        run = self.mb.run_benchmark(b["bench_id"], ["lionbrand/local-planner"])
        p = self.k.store.path("models.json")
        with open(p) as f:
            data = json.load(f)
        data["benchmarks"][run["run_id"]]["results"][0]["score"] = 1.0
        with open(p, "w") as f:
            json.dump(data, f)
        with self.assertRaises(ModelIntegrityError):
            CaptainMind(self.dir.name)


class TestRouter(ModelCase):
    def prep(self):
        b = self.mb.define_benchmark("reasoning-v1", "REASONING", CORPUS)
        self.mb.run_benchmark(b["bench_id"], ["lionbrand/local-planner",
                                              "extA/sim-reasoner-a"])

    def test_route_prefers_verified_executable(self):
        self.prep()
        r = self.mb.route("REASONING")
        # SIMULATED extA is not executable; NOT CONNECTED extB is not either
        self.assertEqual(r["chosen"], "lionbrand/local-planner")
        keys = {x["key"] for x in r["rejections"]}
        self.assertIn("extA/sim-reasoner-a", keys)
        self.assertIn("extB/sim-reasoner-b", keys)

    def test_forbidden_use_bypass_impossible(self):
        self.prep()
        with self.assertRaises(RoutingRefused):
            self.mb.route("REASONING", task_use="child_data")

    def test_cost_and_latency_constraints_enforced(self):
        self.prep()
        with self.assertRaises(RoutingRefused):
            self.mb.route("REASONING", max_cost=-1)
        r = self.mb.route("REASONING", max_cost=0.0, max_latency_ms=10)
        self.assertEqual(r["chosen"], "lionbrand/local-planner")

    def test_stale_benchmark_blocks_routing(self):
        self.prep()
        m = self.mb._data["models"]["lionbrand/local-planner"]
        m["last_tested"] = time.time() - 40 * 24 * 3600
        self.mb._seal(m)
        self.mb._persist()
        with self.assertRaises(RoutingRefused):
            self.mb.route("REASONING")

    def test_verified_but_simulated_model_still_rejected_by_status(self):
        """Kills mutant model_router_status_gate_disabled: verification
        must never substitute for executable status truth."""
        sim = SyntheticAdapter("extC", "sim-verified", 0.95, 0.0, 1,
                               "SIMULATED")
        self.mb.register_model("extC", "sim-verified", "REASONING",
                               CapabilityState.SIMULATED, adapter=sim,
                               cost_per_call=0.0, latency_ms=1,
                               evidence="simulated adapter verified locally")
        self.prep()
        b = self.mb.define_benchmark("r2", "REASONING", CORPUS)
        self.mb.run_benchmark(b["bench_id"], ["extC/sim-verified"])
        r = self.mb.route("REASONING")
        self.assertEqual(r["chosen"], "lionbrand/local-planner")
        rej = {x["key"]: x["reason"] for x in r["rejections"]}
        self.assertIn("extC/sim-verified", rej)
        self.assertIn("SIMULATED", rej["extC/sim-verified"])

    def test_empty_class_refused_truthfully(self):
        with self.assertRaises(RoutingRefused):
            self.mb.route("VIDEO")
        events = [e["event"] for e in self.k.audit.entries()]
        self.assertIn("ROUTING_REFUSED", events)


class TestSwapNoDrift(ModelCase):
    def test_adapter_swap_preserves_identity_memory_creator_audit(self):
        cid = self.k.identity.captain_id
        self.k.creator.record_explicit("VISUAL_STYLE", "dark cinematic",
                                       scope="PRODUCT:captain_world")
        self.k.memory_commands.remember("Remember that I prefer bold titles.")
        n_audit = self.k.audit.verify_chain()
        alt = SyntheticAdapter("lionbrand", "local-planner-v2", 0.8, 0.0, 4,
                               "LOCAL_REAL")
        self.mb.register_model("lionbrand", "local-planner-v2", "REASONING",
                               CapabilityState.LOCAL_REAL, adapter=alt,
                               evidence="runs locally in battery")
        from captain_mind.brain import BrainProvider

        class AltReasoner(BrainProvider):
            name = "alt-kernel-reasoner"
            kind = "reasoning"

            def complete(self, p):
                return "alt:" + p

            def interpret(self, text):
                return {"goal": "general", "needed_capabilities": ["planning"],
                        "interpreter": self.name}

            def plan(self, text):
                return [{"step": "alt", "capability": "planning"}]

        self.k.brain.register(AltReasoner())
        k2 = CaptainMind(self.dir.name)
        self.assertEqual(k2.identity.captain_id, cid)
        self.assertTrue(k2.identity.verify_integrity())
        self.assertIn("dark cinematic",
                      k2.creator.effective("VISUAL_STYLE",
                                           "PRODUCT:captain_world")["statement"])
        self.assertTrue(k2.memory.retrieve(memory_type="PREFERENCE"))
        self.assertGreaterEqual(k2.audit.verify_chain(), n_audit)
        self.assertEqual(k2.authority.approval_state("anything"), "NONE")


class TestExpansionFlow(ModelCase):
    def test_material_activation_requires_ebrahim_approval(self):
        b = self.mb.define_benchmark("video-v1", "VIDEO", CORPUS)
        sim = SyntheticAdapter("extV", "sim-video", 0.6, 5.0, 900, "SIMULATED")
        self.mb.register_model("extV", "sim-video", "VIDEO",
                               CapabilityState.SIMULATED, adapter=sim)
        run = self.mb.run_benchmark(b["bench_id"], ["extV/sim-video"])
        prop = self.mb.propose_model("extV", "sim-video", "VIDEO",
                                     run["run_id"],
                                     "17% better on approved suite (simulated)")
        with self.assertRaises(ActivationRefused):
            self.mb.activate_proposal(prop["proposal_id"], actor="CAPTAIN")
        self.assertEqual(self.mb._data["proposals"][prop["proposal_id"]]["status"],
                         "PROPOSED")
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                subject="model:extV/sim-video")
        out = self.mb.activate_proposal(prop["proposal_id"], actor="EBRAHIM")
        self.assertEqual(out["status"], "ACTIVATED")

    def test_proposal_requires_benchmark_evidence(self):
        with self.assertRaises(ModelBrainError):
            self.mb.propose_model("x", "y", "VIDEO", "benchrun-ghost", "trust me")

    def test_proposal_recorded_as_recommendation_not_approval(self):
        b = self.mb.define_benchmark("r", "REASONING", CORPUS)
        run = self.mb.run_benchmark(b["bench_id"], ["lionbrand/local-planner"])
        self.mb.propose_model("extA", "sim-reasoner-a", "REASONING",
                              run["run_id"], "candidate upgrade")
        subj = "model:extA/sim-reasoner-a"
        self.assertEqual(self.k.authority.approval_state(subj), "NONE")
        types = [s["type"] for s in self.k.authority.statements(subj)]
        self.assertIn("CAPTAIN_RECOMMENDATION", types)
        self.assertNotIn("EBRAHIM_APPROVAL", types)


if __name__ == "__main__":
    unittest.main()
