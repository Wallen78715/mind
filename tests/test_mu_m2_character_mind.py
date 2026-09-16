"""M2 — Character intelligence battery."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import AuthorityModel
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro
from mind_universe import character_mind as cm
from mind_universe import epistemic as ep
from mind_universe import film_mind as fm
from mind_universe import knowledge as kn
from mind_universe import ownership as own
from mind_universe import runtime_root as rr
from mind_universe import universe as uv


def prov(uid="u1", src="script:v1", ver="v1"):
    return ep.make_provenance(src, "SCRIPT", uid, ver, "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-m2-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        self.authority = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
        self.u = uv.Universe(self.root.path, "u1", self.audit, authority_reader=ro.AuthorityReadAdapter(self.authority, "u1"))
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.sam = self.u.create_entity("CHARACTER", "Sam", prov())["entity_id"]
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=10)
        self.p = kn.KnowledgeEngine.proposition(self.key, "location", "harbour")
        for i, t in ((1, 5.0), (2, 15.0), (3, 25.0), (4, None)):
            self.f.register_scene("sc%d" % i, i, t, prov(), characters=[self.alex, self.sam])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def evs(self, event):
        return [e for e in self.audit.entries() if e["event"] == event]


class SourceLawTests(_Base):
    def test_emotion_needs_source_and_is_never_a_scalar(self):
        with self.assertRaises(cm.SourceRequired):
            self.c.emotional_state(self.alex, "sc1", "fear", "HIGH", "storm", "", prov())
        with self.assertRaises(cm.CharacterMindError):
            self.c.emotional_state(self.alex, "sc1", 0.8, "HIGH", "storm", "e", prov())
        with self.assertRaises(cm.CharacterMindError):
            self.c.emotional_state(self.alex, "sc1", "fear", 0.8, "storm", "e", prov())
        self.assertEqual(len(self.evs("EMOTION_INVENTED_WITHOUT_SOURCE")), 1)
        self.assertEqual(len(self.evs("EMOTION_SCALAR_REFUSED")), 1)
        e = self.c.emotional_state(self.alex, "sc1", "fear", "HIGH", "storm", "script:p3", prov())
        self.assertEqual(e["truth"], "OBSERVATION")

    def test_motivation_unknown_by_default_never_invented(self):
        w = self.c.why(self.alex, "sc1", "leaves")
        self.assertEqual((w["class"], w["motive"], w["truth"]), ("UNKNOWN", None, "UNKNOWN"))
        with self.assertRaises(cm.SourceRequired):
            self.c.assert_motivation(self.alex, "sc1", "leaves", "fear", "SUPPORTED_INFERENCE", "", prov())
        with self.assertRaises(cm.SourceRequired):
            self.c.assert_motivation(self.alex, "sc1", "leaves", "fear", "EXPLICIT", "e", prov())  # no quote
        self.assertEqual(len(self.evs("MOTIVATION_INVENTION_REFUSED")), 1)
        self.c.assert_motivation(self.alex, "sc1", "leaves", "fear", "POSSIBLE_INTERPRETATION", "e1", prov())
        self.assertEqual(self.c.why(self.alex, "sc1", "leaves")["truth"], "CREATIVE_JUDGMENT")
        self.c.assert_motivation(self.alex, "sc1", "leaves", "duty", "EXPLICIT", "e2", prov(), note='"I have to go"')
        w = self.c.why(self.alex, "sc1", "leaves")
        self.assertEqual((w["class"], w["motive"], w["truth"]), ("EXPLICIT", "duty", "OBSERVATION"))
        self.assertEqual(len(w["candidates"]), 2)

    def test_relationship_and_agency_and_lines_need_sources(self):
        with self.assertRaises(cm.SourceRequired):
            self.c.observe_relationship(self.alex, self.sam, "sc1", "TRUST", "DOWN", "", prov())
        with self.assertRaises(cm.CharacterMindError):
            self.c.observe_relationship(self.alex, self.alex, "sc1", "TRUST", "DOWN", "e", prov())
        with self.assertRaises(cm.SourceRequired):
            self.c.analyze_agency(self.alex, "sc1", "escapes", "CHOICE", "", prov())
        with self.assertRaises(cm.SourceRequired):
            self.c.record_line(self.alex, "sc1", "I'm fine", "", prov())
        with self.assertRaises(cm.SourceRequired):
            self.c.observe(self.alex, "sc1", "GOAL", "escape", "", prov())

    def test_knowledge_dimension_is_read_from_u2_only(self):
        with self.assertRaises(cm.CharacterMindError):
            self.c.observe(self.alex, "sc1", "KNOWLEDGE", "knows the key is in the harbour", "e", prov())
        self.assertEqual(len(self.evs("KNOWLEDGE_DIMENSION_IS_READ_FROM_U2")), 1)
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 12, "scene:2", prov())
        arc = self.c.arc(self.alex, propositions=[self.p])
        self.assertEqual(arc["dimensions"]["KNOWLEDGE"]["changes"],
                         [{"proposition": self.p, "from": "DOES_NOT_KNOW", "to": "KNOWS", "at_scene": "sc2"}])
        self.assertEqual(arc["dimensions"]["KNOWLEDGE"]["source"], "U2 knowledge engine")


class ArcAndAgencyTests(_Base):
    def test_arc_lists_evidence_backed_changes_without_template(self):
        self.c.observe(self.alex, "sc1", "GOAL", "escape", "e1", prov())
        self.c.observe(self.alex, "sc2", "GOAL", "escape", "e2", prov())
        self.c.observe(self.alex, "sc3", "GOAL", "protect Sam", "e3", prov())
        arc = self.c.arc(self.alex)
        g = arc["dimensions"]["GOAL"]
        self.assertEqual(g["observations"], 3)
        self.assertEqual(g["changes"], [{"from": "escape", "to": "protect Sam", "from_scene": "sc2", "to_scene": "sc3",
                                         "evidence": ["e2", "e3"]}])
        self.assertEqual(arc["dimensions"]["BELIEF"]["truth"], "UNKNOWN")
        self.assertIsNone(arc["template"])

    def test_agency_profile_has_no_score(self):
        self.c.analyze_agency(self.alex, "sc1", "trapped", "EXTERNAL_FORCE", "e1", prov())
        self.c.analyze_agency(self.alex, "sc2", "escapes", "CHOICE", "e2", prov())
        self.c.analyze_agency(self.alex, "sc3", "captured", "COERCION", "e3", prov(), actor=self.sam)
        self.c.analyze_agency(self.alex, "sc4", "falls", "UNKNOWN", "", prov())
        pr = self.c.agency_profile(self.alex)
        self.assertIsNone(pr["score"])
        self.assertEqual(pr["counts"]["CHOICE"], 1); self.assertEqual(pr["counts"]["UNKNOWN"], 1)
        self.assertEqual(pr["outcomes"][2]["by"], self.sam)
        self.assertEqual(pr["outcomes"][3]["truth"], "UNKNOWN")
        with self.assertRaises(cm.CharacterMindError):
            self.c.analyze_agency(self.alex, "sc1", "x", "DESTINY", "e", prov())


class RelationshipTests(_Base):
    def test_relationship_is_observations_not_measurement(self):
        self.c.observe_relationship(self.alex, self.sam, "sc1", "TRUST", "UP", "e1", prov())
        self.c.observe_relationship(self.sam, self.alex, "sc3", "TRUST", "DOWN", "e3", prov(), note="the lie")
        r = self.c.relationship(self.alex, self.sam)
        self.assertIsNone(r["measurement"])
        self.assertEqual([x["direction"] for x in r["dimensions"]["TRUST"]], ["UP", "DOWN"])
        self.assertEqual(self.c.relationship(self.alex, self.key)["truth"], "UNKNOWN")

    def test_power_leverage_with_evidence_and_unknown_default(self):
        self.assertEqual(self.c.power(self.alex, self.sam, "sc1")["leverage"], "UNKNOWN")
        self.c.observe_relationship(self.alex, self.sam, "sc2", "POWER", "UP", "e2", prov(), note="holds the key")
        self.assertEqual(self.c.power(self.alex, self.sam, "sc1")["leverage"], "UNKNOWN")  # before evidence
        p = self.c.power(self.alex, self.sam, "sc3")
        self.assertEqual((p["leverage"], p["evidence"], p["truth"]), (self.alex, ["e2"], "INFERENCE"))
        self.c.observe_relationship(self.alex, self.sam, "sc3", "POWER", "STABLE", "e3", prov())
        self.assertEqual(self.c.power(self.alex, self.sam, "sc4")["leverage"], "BALANCED")


class EmotionalContinuityTests(_Base):
    def test_transitions_structured_no_scalar_and_stale_detection(self):
        self.c.emotional_state(self.alex, "sc1", "calm", "LOW", None, "e1", prov(ver="v1"))
        self.c.emotional_state(self.alex, "sc2", "fear", "HIGH", "the storm", "e2", prov(ver="v1"))
        self.c.emotional_state(self.alex, "sc3", "grief", "HIGH", None, "e3", prov(ver="v1"))
        self.c.emotional_state(self.alex, "sc4", "hope", "MEDIUM", "letter", "e4", prov(ver="v1"))
        ec = self.c.emotional_continuity(self.alex)
        self.assertIsNone(ec["scalar"])
        self.assertEqual(ec["unplaced_scenes"], ["sc4"])
        t = ec["transitions"]
        self.assertEqual(len(t), 2)
        self.assertEqual(t[0]["what_caused_it"], "the storm"); self.assertTrue(t[0]["previous_supports_current"])
        self.assertEqual(t[1]["what_caused_it"], "UNKNOWN"); self.assertFalse(t[1]["previous_supports_current"])
        self.assertEqual(t[1]["truth"], "HYPOTHESIS")
        self.assertEqual(ec["stale"], [])
        ec2 = self.c.emotional_continuity(self.alex, current_source_versions={"script:v1": "v2"})
        self.assertEqual(len(ec2["stale"]), 4)
        self.assertEqual(ec2["stale"][0]["truth"], "STALE")

    def test_story_order_not_screen_order(self):
        # flashback: sc4 has no time; make a scene with early story time but late screen order
        self.f.register_scene("sc5", 5, 1.0, prov(), characters=[self.alex])
        self.c.emotional_state(self.alex, "sc5", "joy", "HIGH", None, "e5", prov())
        self.c.emotional_state(self.alex, "sc1", "calm", "LOW", None, "e1", prov())
        ec = self.c.emotional_continuity(self.alex)
        self.assertEqual((ec["transitions"][0]["from_scene"], ec["transitions"][0]["to_scene"]), ("sc5", "sc1"))

    def test_story_time_resolved_live_not_from_a_stale_recording_snapshot(self):
        """MU-REHEARSAL-02 finding: the ONLY supported ingestion workflow (ingest, THEN anchor) always
        records an observation while its scene is still unanchored. emotional_continuity() must not trust a
        story_time snapshot frozen at that moment; it must resolve the scene's CURRENT story_time."""
        self.f.register_scene("sc6", 6, None, prov(), characters=[self.alex])   # unanchored, like right after ingest
        self.c.emotional_state(self.alex, "sc6", "dread", "HIGH", None, "e6", prov())
        before = self.c.emotional_continuity(self.alex)
        self.assertIn("sc6", before["unplaced_scenes"])
        self.f.anchor_story_time("sc6", 2.0, "e6-anchor", prov())               # anchored AFTER the observation
        after = self.c.emotional_continuity(self.alex)
        self.assertNotIn("sc6", after["unplaced_scenes"])


class SubtextAndDialogueTests(_Base):
    def test_subtext_is_interpretation_never_canon(self):
        l = self.c.record_line(self.alex, "sc2", "I'm fine.", "e1", prov(), addressed_to=self.sam)
        with self.assertRaises(cm.CharacterMindError):
            self.c.assert_subtext(l["line_id"], "I am terrified", "BEHAVIOR", "e2", prov(), canonical=True)
        self.assertEqual(len(self.evs("SUBTEXT_CANON_REFUSED")), 1)
        with self.assertRaises(cm.CharacterMindError):
            self.c.assert_subtext(l["line_id"], "x", "VIBES", "e2", prov())
        s = self.c.assert_subtext(l["line_id"], "I am terrified", "BEHAVIOR", "e2", prov())
        self.assertEqual(s["truth"], "CREATIVE_JUDGMENT")

    def test_says_vs_knows_reads_u2(self):
        l = self.c.record_line(self.alex, "sc2", "The key is in the harbour.", "e1", prov())
        r = self.c.says_vs_knows(l["line_id"], self.p)
        self.assertEqual(r["verdict"], "UNSUPPORTED_CLAIM")  # Alex has no path to that knowledge at t=15
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 12, "scene:2", prov())
        self.assertEqual(self.c.says_vs_knows(l["line_id"], self.p)["verdict"], "CONSISTENT")
        wrong = kn.KnowledgeEngine.proposition(self.key, "location", "attic")
        l2 = self.c.record_line(self.alex, "sc2", "The key is in the attic.", "e2", prov())
        self.assertEqual(self.c.says_vs_knows(l2["line_id"], wrong)["verdict"], "POSSIBLE_LIE_OR_ERROR")
        self.k.acquire(self.sam, wrong, "BELIEVES", "DOCUMENT", 11, "fake map", prov())
        l3 = self.c.record_line(self.sam, "sc2", "It's in the attic.", "e3", prov())
        self.assertEqual(self.c.says_vs_knows(l3["line_id"], wrong)["verdict"], "SINCERE_BUT_FALSE")
        l4 = self.c.record_line(self.sam, "sc4", "It's in the attic.", "e4", prov())
        self.assertEqual(self.c.says_vs_knows(l4["line_id"], wrong)["truth"], "UNKNOWN")  # no story time

    def test_says_vs_knows_resolves_story_time_live_not_from_a_stale_recording_snapshot(self):
        """MU-REHEARSAL-02 finding: the ONLY supported ingestion workflow (ingest, THEN anchor) always
        records a line while its scene is still unanchored. says_vs_knows() must not trust a story_time
        snapshot frozen at that moment; it must resolve the scene's CURRENT story_time."""
        self.f.register_scene("sc6", 6, None, prov(), characters=[self.alex])   # unanchored, like right after ingest
        l = self.c.record_line(self.alex, "sc6", "The key is in the harbour.", "e6", prov())
        before = self.c.says_vs_knows(l["line_id"], self.p)
        self.assertEqual((before["verdict"], before["truth"]), ("UNKNOWN", "UNKNOWN"))
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 12, "scene:2", prov())
        self.f.anchor_story_time("sc6", 12.0, "e6-anchor", prov())              # anchored AFTER the line was recorded
        after = self.c.says_vs_knows(l["line_id"], self.p)
        self.assertEqual(after["verdict"], "CONSISTENT")

    def test_behavior_vs_dialogue_surfaces_without_judging(self):
        self.c.record_line(self.alex, "sc2", "I'll never leave you.", "e1", prov())
        self.c.observe(self.alex, "sc2", "BEHAVIOR", "packs a bag", "e2", prov(), note="contradicts_dialogue")
        r = self.c.behavior_vs_dialogue(self.alex)
        self.assertEqual(r["pairs"][0]["divergence"], "POSSIBLE")
        self.assertEqual(r["pairs"][0]["note"], "may be intentional")
        self.assertEqual(self.c.behavior_vs_dialogue(self.sam)["truth"], "UNKNOWN")


class IsolationTests(_Base):
    def test_canon_never_written_and_cross_universe_refused(self):
        fp = own.fingerprint([self.u.store.base, self.k.store.base if False else os.path.join(self.k.store.base, "acquisitions.json")])
        self.c.observe(self.alex, "sc1", "GOAL", "escape", "e1", prov())
        self.c.emotional_state(self.alex, "sc1", "fear", "HIGH", "storm", "e2", prov())
        l = self.c.record_line(self.alex, "sc2", "hi", "e3", prov())
        self.c.says_vs_knows(l["line_id"], self.p); self.c.arc(self.alex, propositions=[self.p])
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base, os.path.join(self.k.store.base, "acquisitions.json")]), "canon/knowledge")
        u2 = uv.Universe(self.root.path, "u2", self.audit)
        bob = u2.create_entity("CHARACTER", "Bob", prov("u2"))["entity_id"]
        with self.assertRaises(uv.UnknownEntity):
            self.c.observe(bob, "sc1", "GOAL", "x", "e", prov())
        with self.assertRaises(uv.UnknownEntity):
            self.c.observe_relationship(self.alex, bob, "sc1", "TRUST", "UP", "e", prov())

    def test_restart(self):
        self.c.emotional_state(self.alex, "sc1", "fear", "HIGH", "storm", "e2", prov())
        self.c.assert_motivation(self.alex, "sc1", "runs", "fear", "SUPPORTED_INFERENCE", "e", prov())
        audit2 = AuditLedger(self.audit.path)
        u2 = uv.Universe(self.root.path, "u1", audit2); k2 = kn.KnowledgeEngine(self.root.path, u2, audit2)
        f2 = fm.FilmMind(self.root.path, u2, k2, audit2); c2 = cm.CharacterMind(self.root.path, u2, k2, f2, audit2)
        self.assertEqual(c2.emotional_continuity(self.alex)["truth"], "DERIVED_VIEW")
        self.assertEqual(c2.why(self.alex, "sc1", "runs")["class"], "SUPPORTED_INFERENCE")
        self.assertEqual(audit2.verify_chain(), len(audit2.entries()))


if __name__ == "__main__":
    unittest.main()
