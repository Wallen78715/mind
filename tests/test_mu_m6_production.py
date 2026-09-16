"""M6 — Continuity / friction / impossible-movie / constraints / blast radius / decisions battery."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.capability import CapabilityRegistry, CapabilityState
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro, camera_mind as cam, causality as cz, character_mind as cm
from mind_universe import editorial_mind as em, epistemic as ep, film_mind as fm, knowledge as kn, ownership as own
from mind_universe import production_mind as pm, runtime_root as rr, staging_mind as sm, universe as uv


def prov(uid="u1"):
    return ep.make_provenance("script:v1", "SCRIPT", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-m6-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        cap_store, cap_audit = Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl"))
        self.authority = AuthorityModel(cap_store, cap_audit)
        self.registry = CapabilityRegistry(cap_store, cap_audit)
        self.registry.register("render_farm", CapabilityState.NOT_CONNECTED, evidence="none")
        self.reader = ro.AuthorityReadAdapter(self.authority, "u1")
        self.cap_reader = ro.CapabilityReadAdapter(self.registry, "u1")
        self.u = uv.Universe(self.root.path, "u1", self.audit, authority_reader=self.reader)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.z = cz.WorldCausality(self.root.path, self.u, self.audit, knowledge=self.k)
        self.s = sm.StagingMind(self.root.path, self.u, self.k, self.f, self.c, self.z, self.audit)
        self.m = cam.CameraMind(self.root.path, self.u, self.f, self.c, self.s, self.audit)
        self.e = em.EditorialMind(self.root.path, self.u, self.f, self.m, self.audit)
        self.p = pm.ProductionMind(self.root.path, self.u, self.k, self.z, self.f, self.c, self.s, self.m, self.e, self.audit,
                                   capability_reader=self.cap_reader)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=10)
        self.prop = kn.KnowledgeEngine.proposition(self.key, "location", "harbour")
        for i, t in ((1, 5.0), (2, 15.0), (3, 25.0)):
            self.f.register_scene("sc%d" % i, i, t, prov(), characters=[self.alex])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def founder(self):
        return self.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "decision", "ok")["id"]

    def evs(self, event):
        return [e for e in self.audit.entries() if e["event"] == event]


class ContinuityTests(_Base):
    def test_attribute_changes_explained_or_not_and_never_repaired(self):
        with self.assertRaises(pm.SourceRequired):
            self.p.observe_attribute(self.alex, "sc1", "COSTUME", "blue coat", "", prov())
        with self.assertRaises(pm.ProductionMindError):
            self.p.observe_attribute(self.alex, "sc1", "MOOD", "x", "e", prov())
        self.p.observe_attribute(self.alex, "sc1", "COSTUME", "blue coat", "cont:1", prov())
        self.p.observe_attribute(self.alex, "sc2", "COSTUME", "red coat", "cont:2", prov())
        self.p.observe_attribute(self.alex, "sc2", "INJURY", "none", "cont:3", prov())
        self.p.observe_attribute(self.alex, "sc3", "INJURY", "cut hand", "cont:4", prov())
        self.u.record_event("Alex cuts hand on the gate", 20, prov(), participants=[self.alex])
        fp = own.fingerprint([self.u.store.base])
        r = self.p.continuity_report()
        kinds = sorted(f["kind"] for f in r["findings"])
        self.assertEqual(kinds, ["ATTRIBUTE_CHANGE_EXPLAINED", "ATTRIBUTE_CHANGE_UNEXPLAINED"])
        un = [f for f in r["findings"] if f["kind"].endswith("UNEXPLAINED")][0]
        self.assertEqual((un["attribute"], un["from"], un["to"], un["evidence"]), ("COSTUME", "blue coat", "red coat", ["cont:1", "cont:2"]))
        self.assertFalse(un["repaired"])
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base]), "canon")
        self.assertEqual(self.p.observe_attribute(self.alex, "sc3", "COSTUME", "red coat", "cont:5", prov())["truth"], "OBSERVATION")

    def test_attribute_change_found_when_anchored_after_observation_not_before(self):
        """MU-REHEARSAL-02 finding (same class as MU-D31): the ONLY supported operator workflow is ingest,
        THEN anchor — every scene is unanchored at the moment observe_attribute() runs. continuity_report()
        must resolve each observation's story_time LIVE from its scene, not from a snapshot frozen at record
        time, or every normally-ingested screenplay's attribute-continuity detection would silently find
        nothing at all."""
        self.f.register_scene("sc9", 9, None, prov(), characters=[self.alex])    # unanchored, like real ingest
        self.f.register_scene("sc10", 10, None, prov(), characters=[self.alex])
        self.p.observe_attribute(self.key, "sc9", "LOCATION", "drawer", "cont:9", prov())
        self.p.observe_attribute(self.key, "sc10", "LOCATION", "pocket", "cont:10", prov())
        before = self.p.continuity_report()
        self.assertEqual([f for f in before["findings"] if f["subject"] == self.key], [])
        self.f.anchor_story_time("sc9", 30.0, "a9", prov())                       # anchored AFTER both observations
        self.f.anchor_story_time("sc10", 31.0, "a10", prov())
        after = self.p.continuity_report()
        key_findings = [f for f in after["findings"] if f["subject"] == self.key]
        self.assertEqual(len(key_findings), 1)
        self.assertEqual((key_findings[0]["from"], key_findings[0]["to"]), ("drawer", "pocket"))

    def test_report_folds_world_geography_and_dialogue(self):
        self.k.acquire(self.alex, self.prop, "KNOWS", "DOCUMENT", 5, "prophecy", prov())   # before the fact exists (t=10)
        house = self.u.create_entity("BUILDING", "House", prov())["entity_id"]
        self.s.define_zone(house, "kitchen", "plan", prov()); self.s.define_zone(house, "attic", "plan", prov())
        self.s.move(self.alex, "sc1", house, "kitchen", sm.OFF, "b1", prov())
        self.s.move(self.alex, "sc2", house, sm.OFF, "attic", "b2", prov())
        q = kn.KnowledgeEngine.proposition(self.key, "owner", "Sam")
        self.c.record_line(self.alex, "sc1", "Sam owns the key.", "l1", prov(), claims=[q])   # no path to that knowledge
        r = self.p.continuity_report(character_ids=[self.alex])
        kinds = {f["kind"] for f in r["findings"]}
        self.assertIn("WORLD_KNOWLEDGE_BEFORE_ACQUISITION", kinds)
        self.assertIn("SCREEN_GEOGRAPHY_UNKNOWN", kinds)
        self.assertIn("DIALOGUE_UNSUPPORTED_CLAIM", kinds)
        self.assertTrue(all(f["repaired"] is False for f in r["findings"]))


class FrictionTests(_Base):
    def test_capability_friction_reads_registry_never_asserts(self):
        with self.assertRaises(pm.ProductionMindError):
            self.p.friction("night shoot on the bridge", "CAPABILITY", "farm unavailable", "sched:1", prov())
        with self.assertRaises(pm.ProductionMindError):
            self.p.friction("x", "CAPABILITY", "y", "e", prov(), capability_id="teleporter")
        self.assertEqual(len(self.evs("CAPABILITY_UNKNOWN")), 1)
        fr = self.p.friction("cg water sim", "CAPABILITY", "no farm", "sched:1", prov(), capability_id="render_farm")
        self.assertEqual(fr["capability"]["state"], "NOT CONNECTED")
        self.assertEqual(fr["capability"]["source"], "captain_mind.capability")
        with self.assertRaises(pm.ProductionMindError):
            self.p.friction("x", "VIBES", "y", "e", prov())
        self.p.friction("helicopter", "COST", "over budget", "budget:3", prov(), scene_ref="sc2")
        self.assertEqual(len(self.p.frictions("sc2")["frictions"]), 1)
        self.assertEqual(self.p.frictions("sc3")["truth"], "UNKNOWN")


class ImpossibleMovieTests(_Base):
    def test_formal_only_and_minimal_sets(self):
        with self.assertRaises(pm.NotFormal):
            self.p.require("looks beautiful", "TIME", self.key, "beauty", "high", "e", prov())
        with self.assertRaises(pm.NotFormal):
            self.p.require("mood", "AESTHETICS", self.key, "x", "y", "e", prov())
        self.assertEqual(len(self.evs("TASTE_AS_CONSTRAINT_REFUSED")), 1)
        self.assertEqual(len(self.evs("NON_FORMAL_CONSTRAINT_REFUSED")), 1)
        self.assertFalse(self.p.impossible()["impossible"])
        a = self.p.require("key must be in the attic for sc3", "LOCATION", self.key, "location", "attic", "sched:1", prov())
        self.assertFalse(self.p.impossible()["impossible"])   # OBSERVATION world fact does not count as canon
        fid = [f for f in self.u._load("facts").values()][0]["item_id"]
        self.u.transition_fact(fid, "FACT", "corroborated", evidence_id="script:v2")
        r = self.p.impossible()
        self.assertTrue(r["impossible"]); self.assertEqual(r["contradiction_sets"][0]["kind"], "REQUIREMENT_VS_WORLD_FACT")
        self.assertEqual(r["contradiction_sets"][0]["minimal_set"], [a["req_id"], fid])
        b = self.p.require("key must be in the harbour", "LOCATION", self.key, "location", "harbour", "sched:2", prov())
        kinds = sorted(s["kind"] for s in self.p.impossible()["contradiction_sets"])
        self.assertEqual(kinds, ["REQUIREMENT_VS_REQUIREMENT", "REQUIREMENT_VS_WORLD_FACT"])
        self.assertEqual(self.u.fact(fid)["claim"]["value"], "harbour")   # nothing resolved


class BlastRadiusAndDecisionTests(_Base):
    def test_blast_radius_buckets_via_graph(self):
        sh = self.m.shot("sc1", "1A", "CU", "STATIC", [self.alex], "sl:1", prov())
        cue = self.e.cue("sc2", "theme", ["THEME"], "temp:1", prov())
        self.f.depend("SCENE:sc1", "SCENE:sc2", "DEPENDS_ON", "n1", prov())
        self.f.depend("SCENE:sc1", "SHOT:" + sh["shot_id"], "REQUIRES_ASSET", "n2", prov())
        self.f.depend("SCENE:sc2", "MUSIC_CUE:" + cue["cue_id"], "MUSIC_DEPENDENCY", "n3", prov())
        br = self.p.blast_radius("SCENE:sc1")
        self.assertEqual([b["node"] for b in br["affected"]["scenes"]], ["SCENE:sc2"])
        self.assertEqual(len(br["affected"]["shots"]), 1); self.assertEqual(len(br["affected"]["music"]), 1)
        self.assertEqual(br["count"], 3)
        self.assertEqual(self.p.blast_radius("SCENE:sc3")["count"], 0)

    def test_decisions_blocked_and_founder_only(self):
        d1 = self.p.decision("lock the harbour location", depends_on=["SCENE:sc1"], deadline=100, reversibility="COSTLY_TO_REVERSE", provenance=prov())
        d2 = self.p.decision("book the crane", depends_on=[d1["decision_id"]], deadline=50, provenance=prov())
        self.assertEqual((d1["state"], d2["state"], d2["blocked_by"]), ("OPEN", "BLOCKED", [d1["decision_id"]]))
        with self.assertRaises(pm.ProductionMindError):
            self.p.decision("x", depends_on=["SCENE:nope"], provenance=prov())
        with self.assertRaises(pm.ProductionMindError):
            self.p.decide(d2["decision_id"], self.founder(), self.reader)     # blocked
        with self.assertRaises(pm.ProductionMindError):
            self.p.decide(d1["decision_id"], "forged", self.reader)
        cap_st = self.authority.record(Actor.CAPTAIN, StatementType.CAPTAIN_RECOMMENDATION, "d", "r")["id"]
        with self.assertRaises(pm.ProductionMindError):
            self.p.decide(d1["decision_id"], cap_st, self.reader)
        rep = self.p.decisions_report(now=120)
        self.assertEqual(rep["overdue"], [d1["decision_id"], d2["decision_id"]])
        self.p.decide(d1["decision_id"], self.founder(), self.reader)
        rep = self.p.decisions_report(now=40)
        states = {d["decision_id"]: d["state"] for d in rep["decisions"]}
        self.assertEqual((states[d1["decision_id"]], states[d2["decision_id"]]), ("DECIDED", "OPEN"))
        self.assertEqual(rep["blocked"], []); self.assertEqual(rep["overdue"], [])
        self.assertEqual(self.p.blast_radius("SCENE:sc1")["review_decisions"], [d1["decision_id"]])


if __name__ == "__main__":
    unittest.main()
