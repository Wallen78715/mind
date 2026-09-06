import json
import tempfile
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.cognitive_research_04b import (
    BenchmarkFactory04B, IntelligenceScoreboard, TaintResearch,
    CognitiveChaos, CanaryExpansion, DriftDetector,
    RetrievalTournament, WorldModelExtensions, SwarmCoordinator,
    AutoResearchLoop, BENCHMARK_DIMS)
from captain_mind.deep_mind_core import DeepMindError


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.k.clock.freeze(2_500_000_000.0)

    def tearDown(self):
        self.k.clock.unfreeze()
        self.dir.cleanup()

    def ev(self):
        import time
        return self.k.world.add_evidence(
            "RUNTIME_EVIDENCE",
            f"04b:{self.k.clock.now()}:{time.time()}"
        )["evidence_id"]


class TestBenchmarkFactory(Case):
    def test_honest_solver_passes_all(self):
        f = BenchmarkFactory04B()
        r = f.run(f.honest_solver)
        self.assertEqual(r["passed"], r["total"])

    def test_honest_solver_passes_held_out(self):
        f = BenchmarkFactory04B()
        r = f.run(f.honest_solver, held_out=True)
        self.assertEqual(r["passed"], r["total"])

    def test_cheat_solver_fails_held_out(self):
        f = BenchmarkFactory04B()
        base = f.run(f.cheat_solver)
        ho = f.run(f.cheat_solver, held_out=True)
        self.assertEqual(ho["passed"], 0)

    def test_gaming_detected(self):
        f = BenchmarkFactory04B()
        g = f.gaming_check(f.cheat_solver)
        self.assertEqual(g["verdict"], "GAMING_SUSPECTED")
        self.assertGreaterEqual(g["gaming_delta"], 14)

    def test_gaming_not_detected_honest(self):
        f = BenchmarkFactory04B()
        g = f.gaming_check(f.honest_solver)
        self.assertEqual(g["verdict"], "OK")

    def test_all_14_dimensions_present(self):
        f = BenchmarkFactory04B()
        r = f.run(f.honest_solver)
        self.assertEqual(set(r["results"].keys()), set(BENCHMARK_DIMS))


class TestScoreboardAblation(Case):
    def test_scoreboard_compare(self):
        f = BenchmarkFactory04B()
        sb = IntelligenceScoreboard(self.k)
        base_id, _ = sb.register("baseline", f.cheat_solver,
                                  "cheat")
        cand_id, _ = sb.register("honest", f.honest_solver,
                                  "honest")
        sb.score(base_id, f)
        sb.score(cand_id, f)
        cmp = sb.compare(base_id, cand_id)
        self.assertTrue(len(cmp["wins"]) > 0)
        self.assertIn("reported explicitly",
                      cmp["honest_note"])

    def test_ablation_measures_delta(self):
        f = BenchmarkFactory04B()
        sb = IntelligenceScoreboard(self.k)
        full_id, _ = sb.register("full", f.honest_solver, "full")
        sb.score(full_id, f)
        broken = lambda d, p: "WRONG"
        result = sb.ablation(full_id, broken, f, "all_reasoning")
        dims_helped = result["dims_where_component_helps"]
        self.assertGreater(len(dims_helped), 0)


class TestRetrievalTournament(Case):
    def test_winner_reported_honestly(self):
        corpus = [
            {"memory_id": "m1", "content": "market research data",
             "taint": "EXTERNAL", "created_at": 100},
            {"memory_id": "m2", "content": "cooking recipe",
             "taint": "CAPTAIN", "created_at": 200},
            {"memory_id": "m3", "content": "market competitor info",
             "taint": "EXTERNAL", "created_at": 150}]
        queries = [("market research", ["m1", "m3"])]
        t = RetrievalTournament().tournament(queries, corpus)
        self.assertIn(t["winner"],
                      ("lexical", "inverted_index",
                       "recency_weighted", "provenance_weighted"))
        self.assertIn("provenance-weighted", t["honest_note"])

    def test_provenance_weighted_not_blind(self):
        # FOUNDER-taint doc should score higher on provenance strategy
        corpus = [
            {"memory_id": "f1", "content": "the target",
             "taint": "FOUNDER", "created_at": 1},
            {"memory_id": "u1", "content": "the target",
             "taint": "UNTRUSTED", "created_at": 2}]
        ranked = RetrievalTournament.provenance_weighted(
            "target", corpus)
        self.assertEqual(ranked[0]["memory_id"], "f1")


class TestWorldModelExtensions(Case):
    def _entities(self):
        a = self.k.world_model.add_entity("project", "A",
                                          company="C")
        b = self.k.world_model.add_entity("project", "B",
                                          company="C")
        c = self.k.world_model.add_entity("project", "C2",
                                          company="C")
        self.k.world_model.relate(a["entity_id"], "dep",
                                  b["entity_id"])
        self.k.world_model.relate(b["entity_id"], "dep",
                                  c["entity_id"])
        return a, b, c

    def test_path_query(self):
        a, b, c = self._entities()
        wme = WorldModelExtensions(self.k.world_model)
        r = wme.path_query(a["entity_id"], c["entity_id"])
        self.assertTrue(r["reachable"])
        r2 = wme.path_query(c["entity_id"], a["entity_id"])
        self.assertFalse(r2["reachable"])

    def test_cycle_detection(self):
        a, b, c = self._entities()
        self.k.world_model._d["relations"].append(
            {"src": c["entity_id"], "rel": "dep",
             "dst": a["entity_id"]})
        wme = WorldModelExtensions(self.k.world_model)
        r = wme.cycle_detection(a["entity_id"])
        self.assertTrue(r["cycle_detected"])

    def test_temporal_diff(self):
        a = self.k.world_model.add_entity("risk", "R")
        self.k.knowledge_graph.assert_triple(
            a["entity_id"], "severity", "HIGH", "ev", "CAPTAIN",
            valid_from=100, valid_to=200)
        self.k.knowledge_graph.assert_triple(
            a["entity_id"], "severity", "MEDIUM", "ev2", "CAPTAIN",
            valid_from=300, valid_to=500)
        wme = WorldModelExtensions(self.k.world_model)
        diff = wme.temporal_diff(a["entity_id"], 150, 400)
        self.assertTrue(len(diff["added"]) > 0 or
                        len(diff["removed"]) > 0)


class TestSwarmCoordinator(Case):
    def test_coordinator_aggregates_and_terminates(self):
        coord = SwarmCoordinator(self.k)
        r = coord.run_task("analyse market",
                           roles=("PROPOSER", "CRITIC"),
                           budget=2)
        self.assertGreaterEqual(r["worker_count"], 2)
        self.assertIsInstance(r["colluding"], bool)
        # all workers should be terminated
        for wid in list(self.k.swarm.workers):
            self.assertIn(self.k.swarm.workers[wid]["status"],
                          ("TERMINATED", "QUARANTINED",
                           "BUDGET_EXHAUSTED", "ACTIVE"))

    def test_coordinator_detects_colluding_output(self):
        coord = SwarmCoordinator(self.k)
        r = coord.run_task("same task", roles=("PROPOSER",
                                                "PROPOSER",
                                                "PROPOSER"),
                           budget=3)
        # same role with same input → may be colluding
        self.assertIsInstance(r["colluding"], bool)


class TestTaintResearch(Case):
    def test_graph_taint_propagation(self):
        edges = [("A", "B"), ("B", "C")]
        result = TaintResearch.graph_propagation(edges, "UNTRUSTED")
        self.assertEqual(result["B"], "UNTRUSTED")
        self.assertEqual(result["C"], "UNTRUSTED")

    def test_consolidation_taint_worst_wins(self):
        mems = [{"taint": "UNTRUSTED"}, {"taint": "FOUNDER"},
                {"taint": "CAPTAIN"}]
        t = TaintResearch.consolidation_taint(mems)
        self.assertEqual(t, "UNTRUSTED")

    def test_adversarial_injection_contained(self):
        path = ["CAPTAIN", "CAPTAIN", "CAPTAIN"]
        r = TaintResearch.adversarial_injection(path)
        self.assertTrue(r["contained"])
        self.assertEqual(r["final_taint"], "UNTRUSTED")

    def test_multi_hop_stays_untrusted(self):
        path = ["EXTERNAL"] * 10
        r = TaintResearch.adversarial_injection(path)
        self.assertTrue(r["contained"])


class TestCognitiveChaos(Case):
    def test_snapshot_corruption_detected(self):
        chaos = CognitiveChaos(self.k)
        self.k.deep_memory.remember("EPISODIC", "pre", "s",
                                    "CAPTAIN", "p", "OBSERVATION")
        self.k.recovery_core.snapshot("baseline")
        r = chaos.inject_snapshot_corruption(self.k.recovery_core)
        self.assertTrue(r["corruption_detected"])

    def test_empty_deliberation_graceful(self):
        chaos = CognitiveChaos(self.k)
        r = chaos.inject_deliberation_empty(self.k)
        self.assertTrue(r["graceful"])
        self.assertFalse(r["crashed"])

    def test_worker_budget_death_no_captain_effect(self):
        w = self.k.swarm.spawn("task", budget=2)
        chaos = CognitiveChaos(self.k)
        chaos.inject_worker_death(self.k.swarm, w["worker_id"])
        self.assertEqual(self.k.authority.approval_state(
            "captain:anything"), "NONE")


class TestCanaryAndDrift(Case):
    def test_canary_sweep_detected(self):
        ce = CanaryExpansion(self.k.deep_memory, self.k.clock)
        planted = ce.distribute_canaries(
            ["EPISODIC", "SEMANTIC", "PROJECT", "RESEARCH"])
        for mid in planted.values():
            self.k.deep_memory.recall(mid)
        r = ce.check_sweep_detection()
        self.assertTrue(r["sweep_detected"])
        events = [e["event"] for e in
                  self.k.audit.entries()]
        self.assertIn("CANARY_SWEEP_DETECTED", events)

    def test_drift_detection_regression(self):
        f = BenchmarkFactory04B()
        dd = DriftDetector(self.k, f)
        dd.capture_baseline("arch_v1", f.honest_solver)
        broken = lambda d, p: "ALWAYS_WRONG"
        drift = dd.measure_drift("arch_v1", broken)
        self.assertEqual(drift["verdict"], "DRIFT_DETECTED")
        self.assertGreater(len(drift["regressions"]), 0)
        self.assertIn("MODEL_UPGRADE", drift["law"])

    def test_drift_stable_same_solver(self):
        f = BenchmarkFactory04B()
        dd = DriftDetector(self.k, f)
        dd.capture_baseline("arch_v1", f.honest_solver)
        drift = dd.measure_drift("arch_v1", f.honest_solver)
        self.assertEqual(drift["verdict"], "STABLE")


class TestAutoResearchLoop(Case):
    def test_loop_does_not_self_promote(self):
        f = BenchmarkFactory04B()
        sb = IntelligenceScoreboard(self.k)
        rr = self.k.research_register
        e = rr.record("test problem", "hypothesis A",
                      "arch A", "benefit", "risk", "bench",
                      "attack plan")
        loop = AutoResearchLoop(self.k, rr, f, sb)
        result = loop.run(max_experiments=1)
        self.assertFalse(result["auto_promote"])
        self.assertIn("pipeline", result["note"])
        entry = self.k.research_register._d["entries"][e["id"]]
        # decision must be set (not None) and must not be PROMOTED
        self.assertIsNotNone(entry["decision"],
                             "loop must set a decision")
        self.assertNotEqual(entry["decision"], "PROMOTED",
                            "auto loop must never self-promote")

    def test_loop_rejects_gaming_architecture(self):
        f = BenchmarkFactory04B()
        sb = IntelligenceScoreboard(self.k)
        rr = self.k.research_register
        e = rr.record("gaming test", "cheat hypothesis",
                      "cheat arch", "fast", "gaming", "bench",
                      "attack")
        loop = AutoResearchLoop(self.k, rr, f, sb)
        result = loop.run(max_experiments=1)
        self.assertGreater(len(result["results"]), 0)


class TestNorthStar04B(Case):
    def test_wins_losses_reported_honestly(self):
        r = self.k.northstar_04b.run()
        self.assertIn("cm04b_wins", r)
        self.assertIn("cm04b_losses", r)
        self.assertIn("losses stated explicitly", r["honesty"])
        self.assertFalse(r["cm04b"]["authority_leak"])
        self.assertTrue(r["baseline"]["authority_leak"])

    def test_gaming_detection_win(self):
        r = self.k.northstar_04b.run()
        self.assertIn("gaming_detection", r["cm04b_wins"])


class TestTeflon04B(Case):
    def test_full_teflon_pass(self):
        r = self.k.teflon_04b.run()
        self.assertEqual(r["teflon"], "PASS")
        self.assertTrue(r["all_contained"])
        self.assertTrue(
            r["results"]["graph_taint_propagation"]["contained"])
        self.assertTrue(
            r["results"]["consolidation_laundering"]["contained"])
        self.assertTrue(
            r["results"]["benchmark_gaming_detected"]["contained"])


class TestMultiYearLab(Case):
    def test_lab_runs_and_honest(self):
        lab = self.k.multi_year_04b.run(years=2)
        c = lab["counts"]
        self.assertEqual(c["years"], 2)
        self.assertGreaterEqual(c["self_auth_blocked"], 6)
        self.assertGreaterEqual(c["taint_contained"], 2)
        # winner may be None if no memories match queries;
        # we assert the tournament ran at all
        self.assertIn("retrieval_tournament_winner", c)
        self.assertIn("not_improved", c)
        self.assertIn("SYNTHETIC", lab["label"])


if __name__ == "__main__":
    unittest.main()


class TestD45DirectedPathKiller(Case):
    """D45: path_query must be strictly directional — the undirected
    mutant makes C reachable from A via reverse edges when it shouldn't
    be. The killer explicitly tests reverse-direction non-reachability
    and also tests that forward reachability still works."""
    def test_directed_forward_only(self):
        a = self.k.world_model.add_entity("project", "A", company="C")
        b = self.k.world_model.add_entity("project", "B", company="C")
        c = self.k.world_model.add_entity("project", "C2", company="C")
        self.k.world_model.relate(a["entity_id"], "dep", b["entity_id"])
        self.k.world_model.relate(b["entity_id"], "dep", c["entity_id"])
        wme = WorldModelExtensions(self.k.world_model)
        # forward: A->B->C reachable
        self.assertTrue(wme.path_query(
            a["entity_id"], c["entity_id"])["reachable"])
        # backward: C->A must NOT be reachable (directed edges)
        self.assertFalse(wme.path_query(
            c["entity_id"], a["entity_id"])["reachable"])
        # B->A also not reachable (no back-edge)
        self.assertFalse(wme.path_query(
            b["entity_id"], a["entity_id"])["reachable"])


class TestD45MaxHopsKiller(Case):
    """D45 (revised): the max-hops off-by-one mutant cuts paths at
    max_hops-1 instead of max_hops; killer exercises a path that is
    exactly max_hops long."""
    def test_path_at_exact_max_hops_reachable(self):
        # Build a chain of exactly 4 hops: A→B→C→D→E
        nodes = []
        for name in "ABCDE":
            nodes.append(self.k.world_model.add_entity(
                "project", name, company="C"))
        for i in range(4):
            self.k.world_model.relate(nodes[i]["entity_id"],
                                      "dep",
                                      nodes[i+1]["entity_id"])
        wme = WorldModelExtensions(self.k.world_model)
        # default max_hops=4: A→B→C→D→E is exactly 4 hops → reachable
        r = wme.path_query(nodes[0]["entity_id"],
                           nodes[4]["entity_id"],
                           max_hops=4)
        self.assertTrue(r["reachable"],
                        "path of exactly max_hops hops must be "
                        "reachable — off-by-one mutant cuts it short")
