"""FINAL CLOSURE census rows 3/5/7/16 (§014 of PRE-EXTERNAL, §13A.4 of the closure directive, §012 invalidation /
duplicate-mechanism audit) — DIRECT owning checks for the epistemic core on the candidate under test.

Each property has its own check (a property caught only by some other guard is not directly proven):
  chronology · cannot-know-what-the-world-lacks · belief ≠ truth · audience ≠ character · irony derived from those ·
  irony withheld when the world CONTRADICTS the audience (misdirection is not dramatic irony) · canon byte-identical under
  branch activity · canon updates after a fork are not inherited · one project cannot see or use another's entities.
All fixtures are synthetic."""
import json
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from mind_universe import character_mind as cm, cross_checks as xc, epistemic as ep, film_mind as fm
from mind_universe import knowledge as kn, runtime_root as rr, universe as uv


def prov(uid="u1"):
    return ep.make_provenance("script:v1", "SCRIPT", uid, "v1", "read")


class _World(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fc1-epi-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        self.u = uv.Universe(self.root.path, "u1", self.audit)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.x = xc.CrossChecks(self.u, self.k, self.f, self.c)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=10)   # the world: harbour from t=10
        self.H = kn.KnowledgeEngine.proposition(self.key, "location", "harbour")     # true from t=10
        self.C = kn.KnowledgeEngine.proposition(self.key, "location", "cellar")      # contradicted by the world

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def learn(self, prop, at, state="KNOWS", branch="main"):
        return self.k.acquire(self.alex, prop, state, "OBSERVATION", at, "scene:S", prov(), branch=branch)


class ChronologyTests(_World):
    def test_character_does_not_know_before_acquiring(self):
        self.learn(self.H, 15)
        self.assertEqual(self.k.state_of(self.alex, self.H, 12)["state"], "DOES_NOT_KNOW")
        self.assertEqual(self.k.state_of(self.alex, self.H, 15)["state"], "KNOWS")
        self.assertEqual(self.k.state_of(self.alex, self.H, 30)["state"], "KNOWS")

    def test_cannot_know_what_the_world_does_not_yet_hold(self):
        # TEST DEFECT caught red-first: the builder assumed a downgrade here; the engine is stricter — KNOWS before the
        # fact is valid is REFUSED at acquisition (KNOWLEDGE_BEFORE_FACT_REFUSED). This check pins that refusal.
        with self.assertRaises(kn.TemporalKnowledgeError):
            self.learn(self.H, 5)                                  # the world holds it only from t=10
        self.assertEqual(self.k.state_of(self.alex, self.H, 12)["state"], "DOES_NOT_KNOW")

    def test_cannot_keep_knowing_what_the_world_no_longer_holds(self):
        self.u.assert_fact(self.key, "condition", "wet", prov(), valid_from=0, valid_to=20)
        W = kn.KnowledgeEngine.proposition(self.key, "condition", "wet")
        self.learn(W, 12)
        self.assertEqual(self.k.state_of(self.alex, W, 15)["state"], "KNOWS")
        self.assertEqual(self.k.state_of(self.alex, W, 25)["state"], "BELIEVES")   # the world stopped holding it at t=20

    def test_audience_knowledge_respects_chronology(self):
        self.k.audience_learns(self.H, 12, "S2", prov())
        self.assertEqual(self.k.audience_knows(self.H, 11)["state"], "DOES_NOT_KNOW")
        self.assertEqual(self.k.audience_knows(self.H, 12)["state"], "KNOWS")


class BeliefVersusTruthTests(_World):
    def test_belief_differs_from_truth_as_false_belief(self):
        self.learn(self.C, 12, "BELIEVES")
        st = self.k.state_of(self.alex, self.C, 14)
        self.assertEqual((st["state"], st["truth"]), ("FALSE_BELIEF", "INFERENCE"))
        wt = self.k.world_truth(self.C, 14)
        self.assertEqual((wt["value"], wt["agrees"]), ("harbour", False))

    def test_a_belief_never_writes_the_world(self):
        before = json.dumps(self.u._load("facts"), sort_keys=True)
        self.learn(self.C, 12, "BELIEVES")
        self.learn(self.H, 13)
        self.assertEqual(json.dumps(self.u._load("facts"), sort_keys=True), before)


class AudienceVersusCharacterTests(_World):
    def test_the_audience_learning_teaches_no_character(self):
        before = json.dumps(self.k._load("acquisitions"), sort_keys=True)
        self.k.audience_learns(self.H, 12, "S2", prov())
        self.assertEqual(self.k.state_of(self.alex, self.H, 20)["state"], "DOES_NOT_KNOW")
        self.assertEqual(json.dumps(self.k._load("acquisitions"), sort_keys=True), before)

    def test_a_character_learning_teaches_the_audience_nothing(self):
        self.learn(self.H, 12)
        self.assertEqual(self.k.audience_knows(self.H, 20)["state"], "DOES_NOT_KNOW")


class IronyDerivationTests(_World):
    def test_irony_when_the_audience_knows_a_true_proposition_the_character_lacks(self):
        self.k.audience_learns(self.H, 12, "S2", prov())
        g = self.k.knowledge_gap(self.H, self.alex, 12)
        self.assertEqual((g["dramatic_irony"], g["truth"]), (True, "INFERENCE"))
        self.learn(self.H, 14)
        self.assertFalse(self.k.knowledge_gap(self.H, self.alex, 14)["dramatic_irony"])   # gap closes

    def test_no_irony_claimed_when_domains_not_established(self):
        self.k.audience_learns(self.H, 4, "S1", prov())           # the world does not hold it until t=10
        g = self.k.knowledge_gap(self.H, self.alex, 5)
        self.assertEqual((g["dramatic_irony"], g["truth"]), (False, "UNKNOWN"))
        self.assertIn("no irony claimed", g["note"])

    def test_no_irony_when_the_audience_does_not_know(self):
        g = self.k.knowledge_gap(self.H, self.alex, 12)
        self.assertEqual((g["dramatic_irony"], g["truth"]), (False, "UNKNOWN"))

    # DEFECT reproduced on 1f20f82 (all three irony mechanisms): an audience holding a proposition the world CONTRADICTS
    # was reported as ahead of the character (dramatic irony, INFERENCE). Misdirection is not irony.
    def test_a_misdirected_audience_is_not_ahead_of_anyone(self):
        self.k.audience_learns(self.C, 12, "S2", prov())           # told the key is in the cellar; the world says harbour
        g = self.k.knowledge_gap(self.C, self.alex, 14)
        self.assertFalse(g["dramatic_irony"])
        self.assertIn("contradicts", g["note"])

    def test_a_shared_false_belief_is_not_irony(self):
        self.k.audience_learns(self.C, 12, "S2", prov())
        self.learn(self.C, 12, "BELIEVES")
        g = self.k.knowledge_gap(self.C, self.alex, 14)
        self.assertEqual(g["character"], "FALSE_BELIEF")
        self.assertFalse(g["dramatic_irony"])


class SceneIronyAgreesWithTheEngineTests(_World):
    def setUp(self):
        super().setUp()
        self.f.register_scene("sc1", 1, 5.0, prov(), characters=[self.alex])
        self.f.register_scene("sc2", 2, 15.0, prov(), characters=[self.alex])

    def test_scene_irony_is_withheld_for_a_contradicted_proposition(self):
        self.f.audience_learns(self.C, "sc1", prov())
        r = self.f.dramatic_irony_at_scene("sc2", self.alex, self.C)
        self.assertFalse(r["dramatic_irony"])
        self.assertIn("contradicts", r["note"])

    def test_scene_irony_still_found_for_a_true_proposition(self):
        self.f.audience_learns(self.H, "sc1", prov())
        self.assertTrue(self.f.dramatic_irony_at_scene("sc2", self.alex, self.H)["dramatic_irony"])

    def test_audience_lead_rows_carry_the_same_irony_verdict_as_the_engine(self):
        # The information lead keeps its inherited meaning (the audience holds p, the character does not — the MU-SYSTEM
        # scenario pins a flashback lead the world does not yet establish). What changes: each row carries the ONE irony
        # predicate's verdict, so no surface can call misdirection or an unestablished claim "dramatic irony".
        D = kn.KnowledgeEngine.proposition(self.key, "colour", "red")      # no world fact at all
        for p in (self.H, self.C, D):
            self.f.audience_learns(p, "sc1", prov())
        rows = {r["proposition"]["value"]: r for r in self.x.audience_lead(self.alex, "sc2")["lead"]}
        self.assertEqual(sorted(rows), ["cellar", "harbour", "red"])
        self.assertEqual((rows["harbour"]["irony_established"], rows["harbour"]["irony_reason"]), (True, None))
        self.assertFalse(rows["cellar"]["irony_established"]); self.assertIn("contradicts", rows["cellar"]["irony_reason"])
        self.assertFalse(rows["red"]["irony_established"]); self.assertIn("not established", rows["red"]["irony_reason"])
        for value, row in rows.items():   # the row verdict equals the scene-level mechanism's, for every proposition
            p = kn.KnowledgeEngine.proposition(self.key, row["proposition"]["predicate"], value)
            self.assertEqual(row["irony_established"], self.f.dramatic_irony_at_scene("sc2", self.alex, p)["dramatic_irony"], value)


class CanonUnderBranchActivityTests(_World):
    def _main_snapshot(self):
        facts = {k: v for k, v in self.u._load("facts").items() if v["branch"] == uv.MAIN}
        acq = {k: v for k, v in self.k._load("acquisitions").items() if v["branch"] == "main"}
        aud = {k: v for k, v in self.k._load("audience").items() if v["branch"] == "main"}
        return json.dumps([facts, acq, aud, self.u.world_state(20), self.k.state_of(self.alex, self.H, 20),
                           self.k.audience_knows(self.H, 20)], sort_keys=True)

    def test_branch_activity_leaves_canon_byte_identical(self):
        self.learn(self.H, 12)
        self.k.audience_learns(self.H, 12, "S2", prov())
        before = self._main_snapshot()
        harbour_fact = next(iter(self.u._load("facts")))
        b = self.u.create_branch("COUNTERFACTUAL", "what if the key were in the cellar", shadow_facts=(harbour_fact,))["branch_id"]
        self.u.assert_fact(self.key, "location", "cellar", prov(), branch=b, valid_from=0)
        self.learn(self.C, 12, branch=b)
        self.k.audience_learns(self.C, 12, "S2", prov(), branch=b)
        nested = self.u.create_branch("EXPERIMENTAL", "a lab inside the what-if", parent=b)["branch_id"]
        self.u.assert_fact(self.key, "location", "attic", prov(), branch=nested, valid_from=0)
        with self.assertRaises(uv.BranchViolation):
            self.u.merge_branch(b)                                     # a counterfactual never becomes canon
        self.assertEqual(self._main_snapshot(), before)
        self.assertEqual([f["value"] for f in self.u.world_state(20, branch=b)["facts"] if f["predicate"] == "location"], ["cellar"])

    def test_canon_updates_after_fork_are_not_inherited(self):
        b = self.u.create_branch("ALTERNATE", "fork")["branch_id"]
        self.u.assert_fact(self.key, "owner", "Sam", prov(), valid_from=0)          # canon changes after the fork
        self.assertIn("Sam", [f["value"] for f in self.u.world_state(20)["facts"]])
        self.assertNotIn("Sam", [f["value"] for f in self.u.world_state(20, branch=b)["facts"]])


class CrossProjectIsolationTests(unittest.TestCase):
    def test_one_project_cannot_see_or_use_anothers_entities(self):
        tmp = tempfile.mkdtemp(prefix="fc1-iso-")
        try:
            root = rr.IsolatedRuntimeRoot(os.path.join(tmp, "runtime"))
            audit = AuditLedger(os.path.join(root.subdir("_audit"), "audit.jsonl"))
            a, b = uv.Universe(root.path, "uA", audit), uv.Universe(root.path, "uB", audit)
            alex = a.create_entity("CHARACTER", "Alex", prov("uA"))["entity_id"]
            a.assert_fact(alex, "mood", "calm", prov("uA"), valid_from=0)
            self.assertEqual(b.world_state(20)["facts"], [])
            with self.assertRaises(uv.UnknownEntity):
                b.entity(alex)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------------------------
# §006 surface: what was withheld from irony reaches the operator, with the reason; no false reassurance
# ---------------------------------------------------------------------------------------------------
import re as _re


class IronyWithheldSurfaceTests(unittest.TestCase):
    def setUp(self):
        from mind_universe.platform import MindPlatform
        from mind_workstation.app import create_app
        from mind_workstation.projects import ProjectRegistry
        self.tmp = tempfile.mkdtemp(prefix="fc1-aud-")
        self.app = create_app(workstation_home=self.tmp); self.app.logger.disabled = True
        self.c = self.app.test_client()
        r = self.c.post("/demo", follow_redirects=False)
        self.pid = r.headers["Location"].rsplit("/", 1)[-1]
        rec = ProjectRegistry().get(self.pid)
        self.P = MindPlatform(rec["runtime_root"], rec["project_id"])
        self.P.register_source("fc1:", "NOTES", "v1", "read", family_prefix=True)
        pv = ep.make_provenance("fc1:v1", "NOTES", self.P.universe.universe_id, "v1", "read", source_family="fc1:")
        lantern = self.P.universe.create_entity("OBJECT", "Lantern", pv)["entity_id"]
        self.P.universe.assert_fact(lantern, "location", "harbour", pv, valid_from=0)
        first = sorted((s for s in self.P.report("scenes")["scenes"] if s["story_time"] is not None and s["characters"]),
                       key=lambda s: s["screen_order"])[0]
        self.P.film.audience_learns(kn.KnowledgeEngine.proposition(lantern, "location", "cellar"), first["scene_ref"], pv)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_a_contradicted_audience_belief_is_withheld_from_irony_with_its_reason(self):
        from mind_workstation import queries as q
        aud = q.audience_view(self.P)
        self.assertNotIn("cellar", [i["proposition"]["value"] for i in aud["irony"]])
        withheld = [w for w in aud["irony_withheld"] if w["proposition"]["value"] == "cellar"]
        self.assertTrue(withheld)
        self.assertIn("contradicts", withheld[0]["reason"])
        body = self.c.get("/projects/%s/audience" % self.pid).data.decode()
        block = _re.search(r'id="irony-withheld">(.*?)</div>', body, _re.S)
        self.assertIsNotNone(block)
        self.assertIn("cellar", block.group(1))
        self.assertIn("contradicts", block.group(1))
