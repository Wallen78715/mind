"""Layer III Frontier Lab battery."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro, causality as cz, character_mind as cm, epistemic as ep
from mind_universe import film_mind as fm, frontier_lab as fl, knowledge as kn, ownership as own
from mind_universe import runtime_root as rr, universe as uv


def prov(uid="u1"):
    return ep.make_provenance("lab:v1", "LAB", uid, "v1", "simulate")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-lab-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        self.authority = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
        self.reader = ro.AuthorityReadAdapter(self.authority, "u1")
        self.u = uv.Universe(self.root.path, "u1", self.audit, authority_reader=self.reader)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.z = cz.WorldCausality(self.root.path, self.u, self.audit, knowledge=self.k)
        self.fw = fl.FrontierFirewall(self.root.path, self.u, self.audit, authority_reader=self.reader)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=0)
        self.p = kn.KnowledgeEngine.proposition(self.key, "location", "harbour")
        self.f.register_scene("sc1", 1, 5.0, prov(), characters=[self.alex])
        self.f.register_scene("sc2", 2, 15.0, prov(), characters=[self.alex])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def founder(self):
        return self.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "lab", "review ok")["id"]

    def evs(self, event):
        return [e for e in self.audit.entries() if e["event"] == event]


class FirewallTests(_Base):
    def test_activation_ladder_no_jumps_no_production(self):
        self.assertEqual(self.fw.state("NARRATIVE_DYNAMICS"), "OFF")
        with self.assertRaises(fl.FirewallBreach):
            self.fw.activate("NARRATIVE_DYNAMICS", "RESEARCH_VALIDATED", evidence_id="e")
        with self.assertRaises(fl.FirewallBreach):
            self.fw.activate("NARRATIVE_DYNAMICS", "PRODUCTION")
        with self.assertRaises(fl.FirewallError):
            self.fw.activate("NARRATIVE_DYNAMICS", "SANDBOX")   # needs a reason
        self.fw.activate("NARRATIVE_DYNAMICS", "SANDBOX", reason="explore")
        with self.assertRaises(fl.FirewallError):
            self.fw.activate("NARRATIVE_DYNAMICS", "RESEARCH_VALIDATED")   # needs evidence
        self.fw.activate("NARRATIVE_DYNAMICS", "RESEARCH_VALIDATED", evidence_id="lab-report:1")
        with self.assertRaises(fl.FirewallBreach):
            self.fw.activate("NARRATIVE_DYNAMICS", "CANDIDATE_FOR_PROMOTION")   # needs founder review
        with self.assertRaises(fl.FirewallBreach):
            self.fw.activate("NARRATIVE_DYNAMICS", "CANDIDATE_FOR_PROMOTION", founder_statement_id="forged")
        self.fw.activate("NARRATIVE_DYNAMICS", "CANDIDATE_FOR_PROMOTION", founder_statement_id=self.founder())
        self.assertEqual(self.fw.state("NARRATIVE_DYNAMICS"), "CANDIDATE_FOR_PROMOTION")
        self.fw.activate("NARRATIVE_DYNAMICS", "OFF", reason="pause")
        self.assertEqual(self.fw.state("NARRATIVE_DYNAMICS"), "OFF")
        self.assertEqual(len(self.evs("LAB_ACTIVATION_JUMP_REFUSED")), 1)
        with self.assertRaises(fl.FirewallError):
            self.fw.state("TELEPORTER")

    def test_outputs_cannot_reach_anything_and_are_never_promoted(self):
        with self.assertRaises(fl.FirewallBreach):
            self.fw.emit("EMOTIONAL_FIELD", {"x": 1}, ["a"], prov())   # OFF
        self.fw.activate("EMOTIONAL_FIELD", "SANDBOX", reason="explore")
        with self.assertRaises(fl.FirewallError):
            self.fw.emit("EMOTIONAL_FIELD", {"x": 1}, [], prov())      # assumptions required
        out = self.fw.emit("EMOTIONAL_FIELD", {"x": 1}, ["affect propagates along relationships"], prov())
        self.assertEqual(out["truth"], "LAB_SIMULATION"); self.assertTrue(out["synthetic"])
        self.assertEqual(out["can_reach"], {k: False for k in fl.FORBIDDEN_REACH})
        with self.assertRaises(fl.FirewallBreach):
            out["can_reach"] = {"canon": True}
        with self.assertRaises(fl.FirewallBreach):
            out["truth"] = "FACT"
        with self.assertRaises(fl.FirewallBreach):
            self.fw.promote(out["output_id"], founder_statement_id=self.founder())
        self.assertEqual(len(self.evs("LAB_OUTPUT_PROMOTION_REFUSED")), 1)
        r = self.fw.report()
        self.assertEqual((r["outputs"], r["breaches"], r["engines"]["EMOTIONAL_FIELD"]), (1, [], "SANDBOX"))


class NarrativeDynamicsTests(_Base):
    def test_simulation_on_isolated_branch_with_divergence(self):
        storm = self.u.record_event("storm", 10, prov()); letter = self.u.record_event("letter arrives", 12, prov())
        self.z.link(storm["event_id"], letter["event_id"], "CAUSES", "delayed post", "e1", prov())
        self.k.acquire(self.alex, self.p, "KNOWS", "DOCUMENT", 12, letter["event_id"], prov())
        nd = fl.NarrativeDynamics(self.fw, self.u, self.k, self.z, self.c)
        with self.assertRaises(fl.FirewallBreach):
            nd.simulate_event_removed(storm["event_id"], [self.alex], [self.p], 20, prov())
        self.fw.activate("NARRATIVE_DYNAMICS", "SANDBOX", reason="explore")
        fp = own.fingerprint([os.path.join(self.u.store.base, "facts.json"), os.path.join(self.u.store.base, "events.json"),
                              os.path.join(self.k.store.base, "acquisitions.json")])
        out = nd.simulate_event_removed(storm["event_id"], [self.alex], [self.p], 20, prov())
        own.assert_unchanged(fp, own.fingerprint([os.path.join(self.u.store.base, "facts.json"), os.path.join(self.u.store.base, "events.json"),
                                                   os.path.join(self.k.store.base, "acquisitions.json")]), "main + knowledge")
        pl = out["payload"]
        self.assertEqual(pl["events_not_occurring"], [letter["event_id"]])
        self.assertEqual(pl["divergence_points"][0]["main"], "KNOWS"); self.assertEqual(pl["divergence_points"][0]["branch"], "DOES_NOT_KNOW")
        self.assertEqual(out["truth"], "LAB_SIMULATION"); self.assertEqual(len(out["assumptions"]), 3)
        self.assertEqual(self.k.state_of(self.alex, self.p, 20)["state"], "KNOWS")   # MAIN knowledge untouched
        b = self.u._load("branches")[pl["branch_id"]]
        self.assertEqual(b["kind"], "COUNTERFACTUAL")
        with self.assertRaises(uv.BranchViolation):
            self.u.merge_branch(pl["branch_id"], founder_statement_id=self.founder())


class AudienceBeliefTests(_Base):
    def test_synthetic_hypotheses_and_elimination(self):
        sim = fl.AudienceBeliefSim(self.fw, self.f, self.k)
        q = kn.KnowledgeEngine.proposition(self.key, "owner", "Sam")
        with self.assertRaises(fl.FirewallBreach):
            sim.simulate([{"label": "h"}], "sc1", prov())
        self.fw.activate("AUDIENCE_BELIEF_STATE", "SANDBOX", reason="explore")
        self.f.audience_learns(self.p, "sc1", prov()); self.f.audience_learns(q, "sc2", prov())
        hyps = [{"label": "Sam hid it in the harbour", "supported_by": [self.p, q]},
                {"label": "Mira hid it", "supported_by": [self.p], "contradicted_by": [q]}]
        o1 = sim.simulate(hyps, "sc1", prov())["payload"]
        self.assertEqual([h["synthetic_probability"] for h in o1["hypotheses"]], [0.5, 0.5])
        o2 = sim.simulate(hyps, "sc2", prov())["payload"]
        self.assertEqual([h["synthetic_probability"] for h in o2["hypotheses"]], [1.0, 0.0])
        self.assertEqual(o2["hypotheses"][1]["contradicted_seen"], 1)
        self.assertIn("not a measured audience", o2["note"])

    def test_restart_keeps_activation_and_outputs(self):
        self.fw.activate("EMOTIONAL_FIELD", "SANDBOX", reason="x")
        self.fw.emit("EMOTIONAL_FIELD", {"x": 1}, ["a"], prov())
        audit2 = AuditLedger(self.audit.path)
        fw2 = fl.FrontierFirewall(self.root.path, uv.Universe(self.root.path, "u1", audit2), audit2)
        self.assertEqual(fw2.state("EMOTIONAL_FIELD"), "SANDBOX"); self.assertEqual(fw2.report()["outputs"], 1)
        self.assertEqual(audit2.verify_chain(), len(audit2.entries()))


if __name__ == "__main__":
    unittest.main()
