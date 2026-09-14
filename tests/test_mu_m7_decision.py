"""M7 — Decision-support intelligence battery."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro, camera_mind as cam, causality as cz, character_mind as cm
from mind_universe import cross_checks as xc, decision_mind as dm, editorial_mind as em, epistemic as ep
from mind_universe import film_mind as fm, knowledge as kn, ownership as own, production_mind as pm
from mind_universe import runtime_root as rr, staging_mind as sm, universe as uv


def prov(uid="u1"):
    return ep.make_provenance("notes:v1", "NOTES", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-m7-")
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
        self.s = sm.StagingMind(self.root.path, self.u, self.k, self.f, self.c, self.z, self.audit)
        self.m = cam.CameraMind(self.root.path, self.u, self.f, self.c, self.s, self.audit)
        self.e = em.EditorialMind(self.root.path, self.u, self.f, self.m, self.audit)
        self.p = pm.ProductionMind(self.root.path, self.u, self.k, self.z, self.f, self.c, self.s, self.m, self.e, self.audit)
        self.x = xc.CrossChecks(self.u, self.k, self.f, self.c)
        self.d = dm.DecisionMind(self.root.path, self.u, self.k, self.f, self.c, self.p, self.x, self.audit, authority_reader=self.reader)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.f.register_scene("sc1", 1, 5.0, prov(), characters=[self.alex])
        self.f.register_scene("sc2", 2, 15.0, prov(), characters=[self.alex])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def founder(self):
        return self.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "taste", "ok")["id"]

    def captain(self):
        return self.authority.record(Actor.CAPTAIN, StatementType.CAPTAIN_RECOMMENDATION, "taste", "rec")["id"]

    def evs(self, event):
        return [e for e in self.audit.entries() if e["event"] == event]


class VoiAndAssumptionTests(_Base):
    def test_value_of_information_prioritises_material_unknowns(self):
        d1 = self.p.decision("lock harbour", depends_on=["SCENE:sc1"], deadline=100, provenance=prov())
        d2 = self.p.decision("book crane", deadline=50, provenance=prov())
        u1 = self.d.register_unknown("Is the harbour available in October?", "PRODUCTION", [d1["decision_id"]], acquisition="call the port", provenance=prov())
        u2 = self.d.register_unknown("Colour of the key?", "WORLD", provenance=prov())
        u3 = self.d.register_unknown("Crane weight limit?", "PRODUCTION", [d2["decision_id"]], provenance=prov())
        with self.assertRaises(dm.DecisionMindError):
            self.d.register_unknown("x", "VIBES", provenance=prov())
        with self.assertRaises(dm.DecisionMindError):
            self.d.register_unknown("x", "WORLD", ["dec_nope"], provenance=prov())
        v = self.d.value_of_information()
        self.assertEqual([r["class"] for r in v["unknowns"]], ["MATERIAL", "MATERIAL", "UNKNOWN"])
        self.assertEqual(v["unknowns"][0]["unknown_id"], u3["unknown_id"])   # earlier deadline first
        self.assertFalse(v["certainty_pretended"])
        self.p.decide(d2["decision_id"], self.founder(), self.reader)
        v = self.d.value_of_information()
        cls = {r["unknown_id"]: r["class"] for r in v["unknowns"]}
        self.assertEqual(cls[u3["unknown_id"]], "IMMATERIAL")
        with self.assertRaises(dm.SourceRequired):
            self.d.resolve_unknown(u1["unknown_id"], "", prov(), "yes")
        self.d.resolve_unknown(u1["unknown_id"], "port:email-3", prov(), "yes")
        self.assertNotIn(u1["unknown_id"], [r["unknown_id"] for r in self.d.value_of_information()["unknowns"]])

    def test_assumptions_need_triggers_and_heatmap_has_no_global_score(self):
        with self.assertRaises(dm.DecisionMindError):
            self.d.assume("the bridge exists", "WORLD", [], prov())
        self.assertEqual(len(self.evs("ASSUMPTION_WITHOUT_INVALIDATION_TRIGGER")), 1)
        a = self.d.assume("the bridge exists in 1962", "WORLD", ["archive shows demolition before 1962"], prov())
        self.assertEqual(a["truth"], "HYPOTHESIS")
        self.d.register_unknown("q", "WORLD", provenance=prov())
        h = self.d.uncertainty_heatmap()
        self.assertEqual((h["areas"]["WORLD"]["assumptions"], h["areas"]["WORLD"]["unknowns"], h["global_score"]), (1, 1, None))
        with self.assertRaises(dm.SourceRequired):
            self.d.invalidate(a["assumption_id"], "archive", "", prov())
        self.d.invalidate(a["assumption_id"], "archive shows demolition 1958", "archive:7", prov())
        h = self.d.uncertainty_heatmap()
        self.assertEqual((h["areas"]["WORLD"]["assumptions"], h["areas"]["WORLD"]["invalidated"]), (0, 1))
        self.assertEqual(self.d._load("assumptions")[a["assumption_id"]]["truth"], "CONFLICTED")


class TasteTests(_Base):
    def test_taste_only_from_verified_founder_decisions(self):
        with self.assertRaises(dm.DecisionMindError):
            self.d.learn_taste("TONE", "dry humour under threat", None, "review:1", prov())
        with self.assertRaises(dm.DecisionMindError):
            self.d.learn_taste("TONE", "dry humour under threat", "forged", "review:1", prov())
        with self.assertRaises(dm.DecisionMindError):
            self.d.learn_taste("TONE", "dry humour under threat", self.captain(), "review:1", prov())
        self.assertEqual(len(self.evs("TASTE_WITHOUT_FOUNDER_DECISION_REFUSED")), 3)
        self.assertEqual(self.d.taste_profile()["truth"], "UNKNOWN")
        t = self.d.learn_taste("TONE", "dry humour under threat", self.founder(), "review:1", prov(), scene_ref="sc1")
        self.assertEqual((t["scope"], t["universal"]), ("PROJECT:u1", False))
        self.d.learn_taste("TONE", "earnest", self.founder(), "review:2", prov(), scene_ref="sc2")
        pr = self.d.taste_profile()
        self.assertEqual(pr["universal_rules"], [])
        self.assertEqual(pr["drift_indicators"][0]["dimension"], "TONE")
        with self.assertRaises(dm.DecisionMindError):
            self.d.learn_taste("SMELL", "x", self.founder(), "e", prov())


class DreamAndIdeaTests(_Base):
    def test_dream_room_isolated_and_never_prefers(self):
        with self.assertRaises(dm.DecisionMindError):
            self.d.dream("sc1", "BALANCED", "same scene, tighter", prov(), "")
        with self.assertRaises(dm.DecisionMindError):
            self.d.dream("sc1", "WEIRDER", "x", prov(), "y")
        self.d.dream("sc1", "NO_DIALOGUE", "the confession happens through the letter", prov(), "removes all dialogue; information via prop")
        self.d.dream("sc1", "ONE_TAKE", "single take from the doorway", prov(), "no cuts; blocking carries reveals")
        r = self.d.dream_room("sc1")
        self.assertEqual((r["preferred"], r["space"], r["truth"]), (None, "ISOLATED_PROPOSAL_SPACE", "PROPOSAL"))
        self.assertEqual(r["lenses_covered"], ["NO_DIALOGUE", "ONE_TAKE"])
        self.assertEqual(self.d.dream_room("sc2")["truth"], "UNKNOWN")

    def test_idea_genealogy_graveyard_and_resurrection(self):
        i1 = self.d.idea("Key in the harbour", "the key is hidden in the harbour master's office", prov(), source="writer room")
        i2 = self.d.idea("Key in the harbour, found by Sam", "Sam finds the harbour key first", prov(), parents=[i1["idea_id"]])
        with self.assertRaises(dm.DecisionMindError):
            self.d.idea("x", "y", prov(), parents=["ide_nope"])
        with self.assertRaises(dm.SourceRequired):
            self.d.reject_idea(i1["idea_id"], "too convenient", "", prov())
        self.d.reject_idea(i1["idea_id"], "too convenient", "review:4", prov())
        g = self.d.genealogy(i2["idea_id"])
        self.assertEqual([x["idea_id"] for x in g["lineage"]], [i2["idea_id"], i1["idea_id"]])
        self.assertEqual([x["idea_id"] for x in g["graveyard"]], [i1["idea_id"]])
        rc = self.d.resurrection_check("Key hidden in the harbour", "the key is hidden in the harbour office")
        self.assertEqual(rc["possible_resurrections"][0]["idea_id"], i1["idea_id"])
        self.assertEqual(self.d.resurrection_check("Dragon", "a dragon appears")["truth"], "UNKNOWN")
        with self.assertRaises(dm.DecisionMindError):
            self.d.adopt_idea(i2["idea_id"], self.captain())
        a = self.d.adopt_idea(i2["idea_id"], self.founder())
        self.assertEqual((a["state"], a["truth"]), ("ADOPTED_BY_FOUNDER", "OBSERVATION"))


class SyntheticAndExplanationTests(_Base):
    def test_synthetic_lenses_are_marked_synthetic(self):
        with self.assertRaises(dm.DecisionMindError):
            self.d.synthetic_lens("BOX_OFFICE")
        self.u.create_entity("CHARACTER", "Sam", prov(), aliases=("Alex",))
        for lens in dm.SYNTHETIC_LENSES:
            r = self.d.synthetic_lens(lens)
            self.assertTrue(r["synthetic"]); self.assertEqual(r["truth"], "CREATIVE_JUDGMENT")
        self.assertEqual(self.d.synthetic_lens("CHARACTER_CONFUSION")["data"]["shared_names"],
                         {"Alex": sorted([self.alex, self.u.resolve_name("Sam")["candidates"][0]])})   # deterministic order (MU-D12)
        q = self.f.open_question("Who has the key?", "sc1", prov())
        self.assertEqual(self.d.synthetic_lens("ENDING_RESOLUTION")["data"]["open_at_end"], 1)
        self.f.question_event(q["question_id"], "sc2", "ANSWERED", "e", prov())
        self.assertEqual(self.d.synthetic_lens("ENDING_RESOLUTION")["data"]["answered"], 1)

    def test_explanations_need_evidence_and_cannot_assign_canon(self):
        with self.assertRaises(dm.SourceRequired):
            self.d.explain("Scene 2 depends on Scene 1", [], "x", "y", "INFERENCE")
        with self.assertRaises(dm.DecisionMindError):
            self.d.explain("Scene 2 depends on Scene 1", ["n1"], "x", "y", "CANON")
        x = self.d.explain("Scene 2 depends on Scene 1", ["n1", "n2"], "Sc2 needs the key reveal from Sc1.",
                           "The reveal in Sc1 establishes the audience knowledge Sc2's irony relies on.", "INFERENCE",
                           why_not=["not a continuity dependency: no prop crosses"])
        self.assertEqual(self.d.explanation(x["explanation_id"])["text"], "Sc2 needs the key reveal from Sc1.")
        self.assertEqual(self.d.explanation(x["explanation_id"], "forensic")["forensic"], [{"evidence_id": "n1"}, {"evidence_id": "n2"}])
        self.assertEqual(len(self.d.explanation(x["explanation_id"], "detailed")["why_not"]), 1)
        with self.assertRaises(dm.DecisionMindError):
            self.d.explanation(x["explanation_id"], "vibes")

    def test_canon_untouched(self):
        fp = own.fingerprint([self.u.store.base])
        self.d.register_unknown("q", "WORLD", provenance=prov()); self.d.assume("a", "WORLD", ["t"], prov())
        self.d.learn_taste("PACE", "slow", self.founder(), "e", prov()); self.d.dream("sc1", "EPIC", "x", prov(), "y")
        i = self.d.idea("t", "s", prov()); self.d.synthetic_lens("WORLD_COMPLEXITY"); self.d.value_of_information()
        self.d.uncertainty_heatmap(); self.d.taste_profile(); self.d.genealogy(i["idea_id"])
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base]), "universe canon")


if __name__ == "__main__":
    unittest.main()
