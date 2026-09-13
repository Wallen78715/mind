"""U3 — World causality battery. Adjacency ≠ causality, rules are never
invented, contradictions are explained and never repaired, counterfactuals
never touch MAIN."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro
from mind_universe import causality as cz
from mind_universe import epistemic as ep
from mind_universe import knowledge as kn
from mind_universe import ownership as own
from mind_universe import runtime_root as rr
from mind_universe import universe as uv


def prov(uid="u1", src="script:v1"):
    return ep.make_provenance(src, "SCRIPT", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-u3-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        self.authority = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
        self.u = uv.Universe(self.root.path, "u1", self.audit, authority_reader=ro.AuthorityReadAdapter(self.authority, "u1"))
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.c = cz.WorldCausality(self.root.path, self.u, self.audit, knowledge=self.k)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.bridge = self.u.create_entity("BUILDING", "Bridge", prov())["entity_id"]
        self.storm = self.u.record_event("storm hits", 10, prov(), participants=[self.bridge])
        self.collapse = self.u.record_event("bridge collapses", 12, prov(), participants=[self.bridge])
        self.stranded = self.u.record_event("Alex is stranded", 13, prov(), participants=[self.alex])
        self.picnic = self.u.record_event("picnic", 11, prov(), participants=[self.alex])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def founder(self):
        return self.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "canon", "ok")["id"]

    def evs(self, event):
        return [e for e in self.audit.entries() if e["event"] == event]


class CausalTruthTests(_Base):
    def test_adjacency_is_not_causality(self):
        r = self.c.adjacency_is_not_causality(self.storm["event_id"], self.picnic["event_id"])
        self.assertTrue(r["adjacent"]); self.assertFalse(r["causal"]); self.assertEqual(r["truth"], "UNKNOWN")
        for kw in ({"evidence_id": ""}, {"mechanism": ""}, {"provenance": None}):
            args = dict(evidence_id="script:v1#p3", mechanism="structural failure", provenance=prov())
            args.update(kw)
            with self.assertRaises(cz.FalseCausality):
                self.c.link(self.storm["event_id"], self.collapse["event_id"], "CAUSES", **args)
        self.assertGreaterEqual(len(self.evs("FALSE_CAUSALITY_REFUSED")), 3)
        with self.assertRaises(cz.FalseCausality):
            self.c.link(self.collapse["event_id"], self.storm["event_id"], "CAUSES", "reverse", "e", prov())  # cause after effect
        with self.assertRaises(cz.FalseCausality):
            self.c.link(self.storm["event_id"], self.storm["event_id"], "CAUSES", "self", "e", prov())
        with self.assertRaises(cz.CausalityError):
            self.c.link(self.storm["event_id"], self.collapse["event_id"], "CAUSES", "m", "e", prov(), truth="FACT")
        with self.assertRaises(cz.CausalityError):
            self.c.link(self.storm["event_id"], self.collapse["event_id"], "MAKES", "m", "e", prov())

    def test_link_classified_and_traversal_bounded(self):
        l1 = self.c.link(self.storm["event_id"], self.collapse["event_id"], "CAUSES", "structural failure", "e1", prov(), strength="ESTABLISHED")
        l2 = self.c.link(self.collapse["event_id"], self.stranded["event_id"], "CAUSES", "no crossing", "e2", prov())
        self.assertEqual((l1["truth"], l1["strength"]), ("INFERENCE", "ESTABLISHED"))
        eff = self.c.effects_of(self.storm["event_id"])
        self.assertEqual([e["event"] for e in eff["effects"]], [self.collapse["event_id"], self.stranded["event_id"]])
        self.assertEqual([e["hops"] for e in eff["effects"]], [1, 2])
        self.assertEqual([e["event"] for e in self.c.effects_of(self.storm["event_id"], max_hops=1)["effects"]], [self.collapse["event_id"]])
        self.assertEqual(self.c.effects_of(self.picnic["event_id"])["effects"], [])
        self.assertEqual(eff["truth"], "DERIVED_VIEW")
        r = self.c.adjacency_is_not_causality(self.storm["event_id"], self.collapse["event_id"])
        self.assertTrue(r["causal"]); self.assertEqual(r["truth"], "INFERENCE")


class WorldStateTransitionTests(_Base):
    def test_event_changes_state_through_versioned_supersession(self):
        f = self.u.assert_fact(self.bridge, "condition", "intact", prov(), valid_from=0)
        res = self.c.apply_event(self.collapse["event_id"], [(f["item_id"], "collapsed")], prov(), "collapse")
        old = self.u.fact(f["item_id"])
        self.assertEqual(old["valid_to"], 12); self.assertEqual(old["superseded_by"], res[0]["superseded_by"])
        self.assertEqual([x["value"] for x in self.u.world_state(11)["facts"]], ["intact"])
        self.assertEqual([x["value"] for x in self.u.world_state(20)["facts"]], ["collapsed"])
        self.assertEqual(len(self.evs("WORLD_STATE_TRANSITION")), 1)

    def test_canon_fact_change_needs_founder_and_cas(self):
        f = self.u.assert_fact(self.bridge, "condition", "intact", prov(), valid_from=0)
        self.u.transition_fact(f["item_id"], "FACT", "c", evidence_id="e")
        self.u.transition_fact(f["item_id"], "CANON", "ok", founder_statement_id=self.founder())
        with self.assertRaises(ep.AuthorityRequired):
            self.c.apply_event(self.collapse["event_id"], [(f["item_id"], "collapsed")], prov(), "collapse")
        with self.assertRaises(uv.VersionConflict):
            self.c.apply_event(self.collapse["event_id"], [(f["item_id"], "collapsed")], prov(), "collapse",
                               founder_statement_id=self.founder(), expected_version=0)
        self.assertIsNone(self.u.fact(f["item_id"])["superseded_at"])
        self.c.apply_event(self.collapse["event_id"], [(f["item_id"], "collapsed")], prov(), "collapse",
                           founder_statement_id=self.founder(), expected_version=1)
        self.assertEqual(self.u.summary()["canon_version"], 2)

    def test_branch_mismatch_refused(self):
        b = self.u.create_branch("ALTERNATE", "alt")
        f = self.u.assert_fact(self.bridge, "condition", "intact", prov(), valid_from=0, branch=b["branch_id"])
        with self.assertRaises(cz.CausalityError):
            self.c.apply_event(self.collapse["event_id"], [(f["item_id"], "collapsed")], prov(), "x")


class RuleTests(_Base):
    def test_rules_never_invented_unknown_preserved(self):
        r = self.c.rule_for("OBJECT", "condition")
        self.assertEqual((r["rules"], r["truth"]), ([], "UNKNOWN"))
        with self.assertRaises(cz.RuleError):
            self.c.define_rule("IRREVERSIBLE", "OBJECT", "condition", "destroyed", "", prov())
        with self.assertRaises(cz.RuleError):
            self.c.define_rule("MAGIC", "OBJECT", "condition", "x", "e", prov())
        self.assertEqual(len(self.evs("RULE_INVENTION_REFUSED")), 1)
        self.c.define_rule("IRREVERSIBLE", "OBJECT", "condition", "destroyed", "bible:p4", prov())
        self.assertEqual(self.c.rule_for("OBJECT", "condition")["truth"], "OBSERVATION")


class ContradictionTests(_Base):
    def test_incompatible_locations_found_with_evidence_never_repaired(self):
        a = self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=0, valid_to=20)
        b = self.u.assert_fact(self.key, "location", "attic", prov(src="script:v2"), valid_from=10, valid_to=30)
        fp = own.fingerprint([os.path.join(self.u.store.base, "facts.json")])
        res = self.c.detect_contradictions()
        kinds = [f["kind"] for f in res["findings"]]
        self.assertEqual(kinds, ["INCOMPATIBLE_LOCATIONS"])
        self.assertEqual(sorted(res["findings"][0]["evidence"]["facts"]), sorted([a["item_id"], b["item_id"]]))
        self.assertEqual(res["findings"][0]["truth"], "INFERENCE"); self.assertFalse(res["findings"][0]["repaired"])
        own.assert_unchanged(fp, own.fingerprint([os.path.join(self.u.store.base, "facts.json")]), "facts")
        # non-overlapping = no contradiction
        c = self.u.assert_fact(self.bridge, "location", "north", prov(), valid_from=0, valid_to=5)
        d = self.u.assert_fact(self.bridge, "location", "south", prov(), valid_from=5, valid_to=9)
        self.assertEqual([f["kind"] for f in self.c.detect_contradictions()["findings"]], ["INCOMPATIBLE_LOCATIONS"])

    def test_destroyed_then_used(self):
        self.u.relate(self.alex, self.key, "DESTROYED", prov(), valid_from=5)
        self.u.record_event("Alex uses the key", 8, prov(), participants=[self.alex, self.key])
        kinds = [f["kind"] for f in self.c.detect_contradictions()["findings"]]
        self.assertIn("DESTROYED_THEN_USED", kinds)

    def test_rule_violation_forbidden_and_irreversible(self):
        self.c.define_rule("FORBIDDEN_VALUE", "OBJECT", "material", "antimatter", "bible:p2", prov())
        self.u.assert_fact(self.key, "material", "antimatter", prov(), valid_from=0)
        self.c.define_rule("IRREVERSIBLE", "OBJECT", "condition", "destroyed", "bible:p4", prov())
        f = self.u.assert_fact(self.key, "condition", "destroyed", prov(), valid_from=0)
        self.u.supersede_fact(f["item_id"], "intact", prov(src="script:v3"), "magically fixed", at=5)
        kinds = sorted(f["kind"] for f in self.c.detect_contradictions()["findings"])
        self.assertEqual(kinds.count("RULE_VIOLATION"), 2)

    def test_knowledge_before_acquisition_and_exclusive_states(self):
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=10)
        # a direct DOCUMENT acquisition at t=5 about a fact valid from t=10 (observation path would be refused)
        p = kn.KnowledgeEngine.proposition(self.key, "location", "harbour")
        self.k.acquire(self.alex, p, "KNOWS", "DOCUMENT", 5, "prophecy", prov())
        self.c.define_rule("EXCLUSIVE_VALUES", "CHARACTER", "status", "alive|dead", "bible:p1", prov())
        self.u.assert_fact(self.alex, "status", "alive", prov(), valid_from=0)
        self.u.assert_fact(self.alex, "status", "dead", prov(src="script:v2"), valid_from=0)
        kinds = sorted(f["kind"] for f in self.c.detect_contradictions()["findings"])
        self.assertIn("KNOWLEDGE_BEFORE_ACQUISITION", kinds); self.assertIn("MUTUALLY_EXCLUSIVE_STATES", kinds)

    def test_findings_and_counterfactuals_live_in_mind_not_universe(self):
        """MU-D10: derived analysis never lands in the canon namespace."""
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=0, valid_to=20)
        self.u.assert_fact(self.key, "location", "attic", prov(src="script:v2"), valid_from=10, valid_to=30)
        fp = own.fingerprint([self.u.store.base])
        self.c.detect_contradictions()
        self.c.counterfactual_remove_event(self.storm["event_id"], "x")   # creates a branch record in UNIVERSE (branches.json)
        names = self.c.derived.list_names()
        self.assertIn("contradictions.json", names); self.assertIn("counterfactuals.json", names)
        self.assertNotIn("contradictions.json", self.u.store.list_names())
        self.assertNotIn("counterfactuals.json", self.u.store.list_names())
        c = own.census(self.root.path)
        self.assertIn(os.path.join("mind", "u1", "contradictions.json"), c["MIND"]["u1"])
        # only branches.json may change in UNIVERSE (the counterfactual branch itself)
        after = own.fingerprint([self.u.store.base])
        touched = [k for k in set(fp) | set(after) if fp.get(k) != after.get(k)]
        self.assertEqual([os.path.basename(t) for t in touched], ["branches.json"])

    def test_no_contradiction_without_evidence(self):
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=0)
        self.u.assert_fact(self.key, "colour", "red", prov(), valid_from=0)
        self.assertEqual(self.c.detect_contradictions()["count"], 0)


class SpatialTests(_Base):
    def test_unknown_geometry_stays_unknown(self):
        r = self.c.spatial(self.bridge, "VISIBLE_FROM")
        self.assertEqual((r["relations"], r["truth"]), ([], "UNKNOWN"))
        with self.assertRaises(cz.CausalityError):
            self.c.spatial(self.bridge, "NEAR")
        harbour = self.u.create_entity("LOCATION", "Harbour", prov())["entity_id"]
        self.u.relate(self.bridge, harbour, "VISIBLE_FROM", prov(), valid_from=0, valid_to=12)
        self.assertEqual(self.c.spatial(self.bridge, "VISIBLE_FROM", at=5)["truth"], "OBSERVATION")
        self.assertEqual(self.c.spatial(self.bridge, "VISIBLE_FROM", at=20)["truth"], "UNKNOWN")


class CounterfactualTests(_Base):
    def test_counterfactual_isolated_main_untouched(self):
        self.c.link(self.storm["event_id"], self.collapse["event_id"], "CAUSES", "structural", "e1", prov())
        self.c.link(self.collapse["event_id"], self.stranded["event_id"], "REQUIRES", "no crossing", "e2", prov())
        fp = own.fingerprint([os.path.join(self.u.store.base, "events.json"), os.path.join(self.u.store.base, "facts.json")])
        cf = self.c.counterfactual_remove_event(self.storm["event_id"], "no storm")
        self.assertEqual(cf["truth"], "COUNTERFACTUAL")
        self.assertEqual(cf["would_not_occur"], [self.collapse["event_id"], self.stranded["event_id"]])
        b = cf["branch_id"]
        self.assertFalse(self.c.event_occurred(self.storm["event_id"], b)["occurred"])
        self.assertFalse(self.c.event_occurred(self.stranded["event_id"], b)["occurred"])
        self.assertTrue(self.c.event_occurred(self.picnic["event_id"], b)["occurred"])
        self.assertTrue(self.c.event_occurred(self.storm["event_id"])["occurred"])  # MAIN untouched
        own.assert_unchanged(fp, own.fingerprint([os.path.join(self.u.store.base, "events.json"), os.path.join(self.u.store.base, "facts.json")]), "main canon")
        with self.assertRaises(uv.BranchViolation):
            self.u.merge_branch(b, founder_statement_id=self.founder())
        self.assertEqual(self.u.summary()["canon_version"], 0)
        self.assertEqual(len(self.evs("COUNTERFACTUAL_CREATED")), 1)

    def test_counterfactual_does_not_propagate_without_links(self):
        cf = self.c.counterfactual_remove_event(self.storm["event_id"], "no storm")
        self.assertEqual(cf["would_not_occur"], [])
        self.assertTrue(self.c.event_occurred(self.collapse["event_id"], cf["branch_id"])["occurred"])


class IsolationTests(_Base):
    def test_cross_universe_events_refused(self):
        u2 = uv.Universe(self.root.path, "u2", self.audit)
        e2 = u2.record_event("other world", 1, prov("u2"))
        with self.assertRaises(uv.UniverseError):
            self.c.link(self.storm["event_id"], e2["event_id"], "CAUSES", "m", "e", prov())
        with self.assertRaises(uv.UniverseError):
            self.c.counterfactual_remove_event(e2["event_id"], "x")

    def test_restart_preserves_links_rules_findings(self):
        self.c.link(self.storm["event_id"], self.collapse["event_id"], "CAUSES", "s", "e1", prov())
        self.c.define_rule("FORBIDDEN_VALUE", "OBJECT", "material", "antimatter", "b", prov())
        self.u.assert_fact(self.key, "material", "antimatter", prov(), valid_from=0)
        self.c.detect_contradictions()
        audit2 = AuditLedger(self.audit.path)
        u2 = uv.Universe(self.root.path, "u1", audit2)
        c2 = cz.WorldCausality(self.root.path, u2, audit2)
        self.assertEqual(len(c2._load("links")), 1); self.assertEqual(len(c2._load("rules")), 1)
        self.assertEqual(len(c2._load("findings")), 1)
        self.assertEqual(audit2.verify_chain(), len(audit2.entries()))


if __name__ == "__main__":
    unittest.main()
