"""M1 — Cinematic Mind Layer I battery. The two clocks are never collapsed,
future reveals never leak backwards, dependencies need evidence, and derived
analysis never becomes canon."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro
from mind_universe import epistemic as ep
from mind_universe import film_mind as fm
from mind_universe import knowledge as kn
from mind_universe import ownership as own
from mind_universe import runtime_root as rr
from mind_universe import universe as uv


def prov(uid="u1", src="screenplay:v1"):
    return ep.make_provenance(src, "SCREENPLAY", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-m1-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        self.authority = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
        self.u = uv.Universe(self.root.path, "u1", self.audit,
                             authority_reader=ro.AuthorityReadAdapter(self.authority, "u1"))
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.m = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.sam = self.u.create_entity("CHARACTER", "Sam", prov())["entity_id"]
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=10)
        self.p = kn.KnowledgeEngine.proposition(self.key, "location", "harbour")
        # screen order 1,2,3 ; story time 10,20,30
        self.s1 = self.m.register_scene("sc1", 1, 10, prov(), characters=[self.sam])
        self.s2 = self.m.register_scene("sc2", 2, 20, prov(), characters=[self.alex])
        self.s3 = self.m.register_scene("sc3", 3, 30, prov(), characters=[self.alex, self.sam])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def evs(self, e):
        return [x for x in self.audit.entries() if x["event"] == e]


class TwoClocksTests(_Base):
    def test_audience_screen_order_vs_character_story_time(self):
        self.m.audience_learns(self.p, "sc1", prov())
        self.assertEqual(self.m.audience_knows_at_scene(self.p, "sc1")["state"], "KNOWS")
        self.assertEqual(self.m.audience_knows_at_scene(self.p, "sc3")["state"], "KNOWS")
        # character knows nothing without an acquisition
        self.assertEqual(self.k.state_of(self.alex, self.p, 30)["state"], "DOES_NOT_KNOW")

    def test_no_future_reveal_leakage(self):
        self.m.audience_learns(self.p, "sc3", prov())
        self.assertEqual(self.m.audience_knows_at_scene(self.p, "sc1")["state"], "DOES_NOT_KNOW")
        self.assertEqual(self.m.audience_knows_at_scene(self.p, "sc2")["state"], "DOES_NOT_KNOW")
        self.assertEqual(self.m.audience_knows_at_scene(self.p, "sc3")["state"], "KNOWS")

    def test_flashback_screen_order_independent_of_story_time(self):
        """A scene shown later but set earlier: audience learns at screen 3 even
        though story time is 5."""
        fb = self.m.register_scene("sc4_flashback", 4, 5, prov(), characters=[self.sam])
        self.m.audience_learns(self.p, "sc4_flashback", prov())
        self.assertEqual(self.m.audience_knows_at_scene(self.p, "sc2")["state"], "DOES_NOT_KNOW")
        self.assertEqual(self.m.audience_knows_at_scene(self.p, "sc4_flashback")["state"], "KNOWS")
        self.assertEqual(fb["story_time"], 5.0)

    def test_scene_registration_requires_provenance_and_unique_screen_order(self):
        with self.assertRaises(fm.EvidenceRequired):
            self.m.register_scene("sc9", 9, 1, None)
        with self.assertRaises(fm.FilmMindError):
            self.m.register_scene("sc9", 1, 1, prov())  # screen_order 1 taken
        with self.assertRaises(uv.UnknownEntity):
            self.m.register_scene("sc9", 9, 1, prov(), characters=["ent_000000000000"])
        self.assertIn("HOLLYWOOD ZERO", self.m.scene("sc1")["ownership"])


class FilmCausalGraphTests(_Base):
    def test_dependency_requires_evidence_and_cannot_be_canon(self):
        self.m.node("SCENE", "sc1"); self.m.node("SCENE", "sc2")
        for kw in ({"evidence_id": ""}, {"provenance": None}):
            args = dict(evidence_id="draft:p12", provenance=prov()); args.update(kw)
            with self.assertRaises(fm.EvidenceRequired):
                self.m.depend("SCENE:sc1", "SCENE:sc2", "ESTABLISHES", **args)
        with self.assertRaises(fm.FilmMindError):
            self.m.depend("SCENE:sc1", "SCENE:sc2", "ESTABLISHES", "e", prov(), truth="CANON")
        with self.assertRaises(fm.FilmMindError):
            self.m.depend("SCENE:sc1", "SCENE:sc1", "ESTABLISHES", "e", prov())
        with self.assertRaises(fm.FilmMindError):
            self.m.depend("SCENE:sc1", "SCENE:nope", "ESTABLISHES", "e", prov())
        self.assertGreaterEqual(len(self.evs("FALSE_DEPENDENCY_REFUSED")), 2)

    def test_what_breaks_and_why_required(self):
        for r in ("sc1", "sc2", "sc3"):
            self.m.node("SCENE", r)
        d1 = self.m.depend("SCENE:sc1", "SCENE:sc2", "ESTABLISHES", "draft:p12", prov())
        d2 = self.m.depend("SCENE:sc2", "SCENE:sc3", "PAYS_OFF", "draft:p30", prov())
        b = self.m.what_breaks_if_removed("SCENE:sc1")
        self.assertEqual([x["node"] for x in b["breaks"]], ["SCENE:sc2", "SCENE:sc3"])
        self.assertEqual([x["hops"] for x in b["breaks"]], [1, 2])
        self.assertEqual(b["breaks"][0]["evidence"], ["draft:p12"])
        self.assertEqual([x["node"] for x in self.m.what_breaks_if_removed("SCENE:sc1", max_hops=1)["breaks"]], ["SCENE:sc2"])
        self.assertEqual(self.m.what_breaks_if_removed("SCENE:sc3")["breaks"], [])
        w = self.m.why_required("SCENE:sc3")
        self.assertEqual([x["node"] for x in w["required_by"]], ["SCENE:sc2", "SCENE:sc1"])
        self.assertEqual(b["truth"], "DERIVED_VIEW")

    def test_graph_nodes_reference_real_universe_objects(self):
        f = list(self.u._load("facts").values())[0]["item_id"]
        self.assertEqual(self.m.node("WORLD_FACT", f)["kind"], "WORLD_FACT")
        with self.assertRaises(uv.UniverseError):
            self.m.node("WORLD_FACT", "fct_000000000000")
        with self.assertRaises(fm.FilmMindError):
            self.m.node("STORY_EVENT", "evt_000000000000")
        with self.assertRaises(fm.FilmMindError):
            self.m.node("SOMETHING", "x")
        with self.assertRaises(fm.FilmMindError):
            self.m.node("SCENE", "sc1", truth="CANON")


class ScenePurposeTests(_Base):
    def test_multiple_purposes_no_scoring_evidence_required(self):
        with self.assertRaises(fm.EvidenceRequired):
            self.m.assert_purpose("sc1", "PLOT", "", prov())
        with self.assertRaises(fm.FilmMindError):
            self.m.assert_purpose("sc1", "VIBES", "e", prov())
        self.m.assert_purpose("sc1", "PLOT", "draft:p3", prov())
        self.m.assert_purpose("sc1", "CHARACTER", "draft:p4", prov())
        self.m.assert_purpose("sc1", "SETUP", "draft:p5", prov())
        r = self.m.purposes_of("sc1")
        self.assertEqual(r["purposes"], ["CHARACTER", "PLOT", "SETUP"])
        self.assertEqual(r["truth"], "CREATIVE_JUDGMENT")
        self.assertIsNone(r["score"])
        self.assertEqual(self.m.purposes_of("sc2")["truth"], "UNKNOWN")


class AudienceQuestionTests(_Base):
    def test_question_states_follow_screen_order_only(self):
        q = self.m.open_question("Where is the key?", "sc1", prov())
        qid = q["question_id"]
        self.assertEqual(self.m.question_state(qid, "sc1")["state"], "OPEN")
        self.m.question_event(qid, "sc3", "ANSWERED", "draft:p30", prov())
        self.assertEqual(self.m.question_state(qid, "sc1")["state"], "OPEN")
        self.assertEqual(self.m.question_state(qid, "sc2")["state"], "OPEN")
        self.assertEqual(self.m.question_state(qid, "sc3")["state"], "ANSWERED")

    def test_question_cannot_be_answered_before_opened(self):
        q = self.m.open_question("Who lied?", "sc3", prov())
        with self.assertRaises(fm.FilmMindError):
            self.m.question_event(q["question_id"], "sc1", "ANSWERED", "e", prov())
        self.assertEqual(len(self.evs("QUESTION_ANSWERED_BEFORE_OPENED")), 1)
        self.assertEqual(self.m.question_state(q["question_id"], "sc1")["state"], "UNKNOWN")

    def test_question_event_requires_evidence_and_valid_state(self):
        q = self.m.open_question("Q", "sc1", prov())
        with self.assertRaises(fm.EvidenceRequired):
            self.m.question_event(q["question_id"], "sc2", "ANSWERED", "", prov())
        with self.assertRaises(fm.FilmMindError):
            self.m.question_event(q["question_id"], "sc2", "OPEN", "e", prov())


class InformationFlowTests(_Base):
    def test_trace_source_character_audience_scene_consequence(self):
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 11, "scene:sc1", prov())
        self.k.acquire(self.alex, self.p, "KNOWS", "CONVERSATION", 21, "scene:sc2", prov(), from_character=self.sam)
        self.m.audience_learns(self.p, "sc2", prov())
        for r in ("sc2", "sc3"):
            self.m.node("SCENE", r)
        self.m.depend("SCENE:sc2", "SCENE:sc3", "REVEALS", "draft:p30", prov())
        t = self.m.trace(self.p)
        self.assertEqual([x["character"] for x in t["character_path"]], [self.sam, self.alex])
        self.assertEqual(t["character_path"][1]["pathway"], "CONVERSATION")
        self.assertEqual(t["character_path"][1]["from"], self.sam)
        self.assertEqual([x["scene_ref"] for x in t["audience_path"]], ["sc2"])
        self.assertEqual([c["node"] for c in t["consequences"]], ["SCENE:sc3"])
        self.assertEqual(t["world"]["status"], "KNOWN")


class SetupPayoffTests(_Base):
    def test_marks_need_evidence_and_analysis_is_creative_judgment(self):
        with self.assertRaises(fm.EvidenceRequired):
            self.m.mark("sc1", "the key", "SETUP", "", prov())
        with self.assertRaises(fm.FilmMindError):
            self.m.mark("sc1", "the key", "FORESHADOW", "e", prov())
        self.m.mark("sc1", "the key", "SETUP", "draft:p3", prov())
        a = self.m.setup_payoff_analysis()
        self.assertEqual(a["possible_orphan_setups"], ["the key"])
        self.assertEqual(a["truth"], "CREATIVE_JUDGMENT")
        self.assertIn("never manufactured", a["note"])
        self.m.mark("sc3", "the key", "PAYOFF", "draft:p30", prov())
        a = self.m.setup_payoff_analysis()
        self.assertEqual(a["possible_orphan_setups"], [])
        self.assertEqual([x["role"] for x in a["elements"]["the key"]], ["SETUP", "PAYOFF"])

    def test_unsupported_payoff_and_over_repetition(self):
        self.m.mark("sc2", "the locket", "PAYOFF", "draft:p20", prov())
        a = self.m.setup_payoff_analysis()
        self.assertEqual(a["possible_unsupported_payoffs"], ["the locket"])
        for i, sc in enumerate(("sc1", "sc2", "sc3")):
            self.m.mark(sc, "the storm", "REMINDER", "draft:r%d" % i, prov())
        self.assertEqual(self.m.setup_payoff_analysis()["possible_over_repetition"], ["the storm"])


class DramaticIronyAndRevealTests(_Base):
    def test_irony_needs_world_audience_and_character_established(self):
        r = self.m.dramatic_irony_at_scene("sc2", self.alex, self.p)
        self.assertFalse(r["dramatic_irony"]); self.assertEqual(r["truth"], "UNKNOWN")
        self.m.audience_learns(self.p, "sc1", prov())
        r = self.m.dramatic_irony_at_scene("sc2", self.alex, self.p)
        self.assertTrue(r["dramatic_irony"]); self.assertEqual(r["truth"], "INFERENCE")
        self.assertEqual((r["world"], r["audience"], r["character_state"]), ("KNOWN", "KNOWS", "DOES_NOT_KNOW"))
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 15, "scene:sc2", prov())
        self.assertFalse(self.m.dramatic_irony_at_scene("sc2", self.alex, self.p)["dramatic_irony"])

    def test_irony_unknown_when_scene_story_time_unknown(self):
        s = self.m.register_scene("sc5", 5, None, prov(), characters=[self.alex])
        self.m.audience_learns(self.p, "sc1", prov())
        r = self.m.dramatic_irony_at_scene("sc5", self.alex, self.p)
        self.assertFalse(r["dramatic_irony"]); self.assertEqual(r["truth"], "UNKNOWN")

    def test_reveal_report(self):
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 11, "scene:sc1", prov())
        sec = self.k.define_secret(self.p, [self.sam], 10, prov(), "where the key is")
        self.k.reveal(sec["secret_id"], self.alex, 30, "CONVERSATION", self.sam, "scene:sc3", prov(),
                      scene_ref="sc3", to_audience=False)
        self.m.audience_learns(self.p, "sc3", prov())
        rep = self.m.reveal_report(sec["secret_id"], "sc3")
        self.assertEqual(rep["learners"], [self.alex])
        self.assertEqual(rep["belief_changes"], [{"character": self.alex, "before": "DOES_NOT_KNOW", "after": "KNOWS"}])
        self.assertEqual((rep["audience_before"], rep["audience_after"]), ("DOES_NOT_KNOW", "KNOWS"))
        self.assertEqual(rep["truth"], "DERIVED_VIEW")


class DerivedNeverCanonTests(_Base):
    def test_full_m1_workload_leaves_universe_and_captain_untouched(self):
        cap_dir = os.path.join(self.root.path, "captain")
        fp = own.fingerprint([self.u.store.base, cap_dir])
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 11, "scene:sc1", prov())
        self.m.audience_learns(self.p, "sc1", prov())
        for r in ("sc1", "sc2", "sc3"):
            self.m.node("SCENE", r)
        self.m.depend("SCENE:sc1", "SCENE:sc2", "ESTABLISHES", "draft:p12", prov())
        self.m.assert_purpose("sc1", "SETUP", "draft:p3", prov())
        q = self.m.open_question("Where is the key?", "sc1", prov())
        self.m.question_event(q["question_id"], "sc3", "ANSWERED", "draft:p30", prov())
        self.m.mark("sc1", "the key", "SETUP", "draft:p3", prov())
        self.m.mark("sc3", "the key", "PAYOFF", "draft:p30", prov())
        self.m.trace(self.p); self.m.setup_payoff_analysis()
        self.m.dramatic_irony_at_scene("sc2", self.alex, self.p)
        self.m.what_breaks_if_removed("SCENE:sc1"); self.m.why_required("SCENE:sc2")
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base, cap_dir]), "universe canon + captain")
        c = own.census(self.root.path)
        self.assertTrue(all(n.startswith(os.path.join("mind", "u1")) for n in c["MIND"]["u1"]))
        self.assertEqual(c["ORPHAN"], [])
        self.assertEqual(self.u.summary()["canon_version"], 0)

    def test_cross_universe_isolation(self):
        u2 = uv.Universe(self.root.path, "u2", self.audit)
        k2 = kn.KnowledgeEngine(self.root.path, u2, self.audit)
        m2 = fm.FilmMind(self.root.path, u2, k2, self.audit)
        bob = u2.create_entity("CHARACTER", "Bob", prov("u2"))["entity_id"]
        m2.register_scene("sc1", 1, 1, prov("u2"), characters=[bob])
        fp = own.fingerprint([m2.store.base])
        with self.assertRaises(uv.UnknownEntity):
            self.m.register_scene("sc9", 9, 1, prov(), characters=[bob])
        self.assertEqual(sorted(self.m._load("scenes")), ["sc1", "sc2", "sc3"])
        self.assertEqual(sorted(m2._load("scenes")), ["sc1"])
        own.assert_unchanged(fp, own.fingerprint([m2.store.base]))

    def test_restart_preserves_graph_and_analysis(self):
        for r in ("sc1", "sc2"):
            self.m.node("SCENE", r)
        self.m.depend("SCENE:sc1", "SCENE:sc2", "ESTABLISHES", "draft:p12", prov())
        self.m.mark("sc1", "the key", "SETUP", "draft:p3", prov())
        audit2 = AuditLedger(self.audit.path)
        u2 = uv.Universe(self.root.path, "u1", audit2)
        k2 = kn.KnowledgeEngine(self.root.path, u2, audit2)
        m2 = fm.FilmMind(self.root.path, u2, k2, audit2)
        self.assertEqual([x["node"] for x in m2.what_breaks_if_removed("SCENE:sc1")["breaks"]], ["SCENE:sc2"])
        self.assertEqual(m2.setup_payoff_analysis()["possible_orphan_setups"], ["the key"])
        self.assertEqual(audit2.verify_chain(), len(audit2.entries()))


if __name__ == "__main__":
    unittest.main()
