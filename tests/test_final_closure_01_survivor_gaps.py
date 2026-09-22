"""FINAL CLOSURE §020 — owning checks for the TEN mutants that survived once the assurance instrument was repaired.

Each had been credited as 'killed' only by the registry anchor guard, which fails for any applied mutation and is
therefore no evidence about these properties. All ten change real behaviour (none is equivalent), so each gets the
check that observes it. Engine-level and workstation-level, synthetic fixtures throughout."""
import io
import os
import shutil
import tempfile
import unittest

from mind_universe import draft_carry as dc, epistemic as ep, knowledge as kn
from mind_universe.platform import MindPlatform
from mind_universe.production_mind import SourceRequired
from mind_workstation import queries as q
from mind_workstation.app import create_app
from mind_workstation.projects import ProjectRegistry

LOCAL = {"Host": "127.0.0.1", "Origin": "http://127.0.0.1"}
DRAFT1 = "INT. ROOM - DAY\n\nNIA\nThe key is in the harbour.\n\nINT. HALL - NIGHT\n\nBEN\nStay here.\n"
DRAFT2 = "INT. ROOM - DAY\n\nNIA\nThe key is gone.\n\nINT. HALL - NIGHT\n\nBEN\nStay here.\n"


class _P(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fc1-gap-")
        self.P = MindPlatform(os.path.join(self.tmp, "rt"), "u1")
        self.P.register_source("n:", "NOTES", "v1", "read", family_prefix=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def prov(self):
        return ep.make_provenance("n:v1", "NOTES", self.P.universe.universe_id, "v1", "read", source_family="n:")


class EngineGapTests(_P):
    def test_carry_forward_applies_only_carried_decisions(self):          # draft_carries_changed_scene
        self.P.ingest(DRAFT1, fmt="fountain", name="d.fountain")
        before = dc.snapshot(self.P)
        self.P.ingest(DRAFT2, fmt="fountain", name="d.fountain")
        plan = dc.plan_carry_forward(self.P, before)
        statuses = {d["new_scene_ref"]: d["status"] for d in plan["decisions"]}
        self.assertEqual(statuses["S1"], "NEEDS_REVIEW")                   # its dialogue changed
        # the changed scene must be refused because its status is not CARRIED — not merely because there is nothing to
        # carry and not because the engine would refuse anyway. Give its decision a carryable story time on an
        # UNANCHORED scene, so an unguarded apply would succeed and be visible.
        s1 = [d for d in plan["decisions"] if d.get("new_scene_ref") == "S1"][0]
        s1["story_time"] = 4.0
        result = dc.apply_carry_forward(self.P, plan, evidence_id="n:v1")
        applied = [r.get("new_scene_ref") for r in result["applied"]]
        skipped = [(r.get("new_scene_ref"), r.get("reason", "")) for r in result["skipped"]]
        self.assertNotIn("S1", applied, "analysis was carried onto a scene whose content changed")
        s1_skip = [r for r in skipped if r[0] == "S1"]
        self.assertTrue(s1_skip, "the changed scene was neither applied nor refused")
        self.assertNotIn("nothing to carry", s1_skip[0][1], "refused for the wrong reason: it had a story time to carry")
        self.assertIsNone(self.P.film.scene("S1")["story_time"], "the changed scene was anchored from the old draft")

    def test_a_decision_needs_provenance(self):                            # sys_decision_provenance_optional
        with self.assertRaises(SourceRequired):
            self.P.production.decision("lock the harbour", provenance=None)

    def test_a_character_cannot_learn_from_themselves(self):               # u2_self_conversation_allowed
        alex = self.P.universe.create_entity("CHARACTER", "Alex", self.prov())["entity_id"]
        key = self.P.universe.create_entity("OBJECT", "Key", self.prov())["entity_id"]
        self.P.universe.assert_fact(key, "location", "harbour", self.prov(), valid_from=0)
        p = kn.KnowledgeEngine.proposition(key, "location", "harbour")
        # Alex already holds it, so the social-pathway guard ("the source must hold it") cannot be what refuses:
        # only the self-conversation rule can. Without that rule this acquisition would be accepted.
        self.P.knowledge.acquire(alex, p, "KNOWS", "OBSERVATION", 4, "scene:S1", self.prov())
        with self.assertRaises(kn.TelepathyRefused):
            self.P.knowledge.acquire(alex, p, "KNOWS", "CONVERSATION", 5, "scene:S1", self.prov(), from_character=alex)


class WorkstationGapTests(_P):
    def entity(self, kind, name):
        return self.P.universe.create_entity(kind, name, self.prov())["entity_id"]

    def test_why_shows_the_real_evidence_status_not_a_claimed_one(self):   # ws_why_fabricates_evidence_status
        alex = self.entity("CHARACTER", "Alex"); key = self.entity("OBJECT", "Key")
        self.P.universe.assert_fact(key, "location", "harbour", self.prov(), valid_from=0)
        p = kn.KnowledgeEngine.proposition(key, "location", "harbour")
        self.P.knowledge.acquire(alex, p, "KNOWS", "OBSERVATION", 5, "n:v1", self.prov())
        why = q.why_knowledge(self.P, alex, "location", "harbour")
        self.assertTrue(why.get("found"), why)
        self.assertEqual({s["evidence_status"] for s in why["steps"]}, {self.P.evidence.resolve("n:v1")["status"]})
        acq = self.P.knowledge._load("acquisitions")
        for a in acq.values():
            a["source_id"] = "never-registered:v9"                          # the evidence can no longer resolve
        self.P.knowledge._save("acquisitions", acq)
        steps = q.why_knowledge(self.P, alex, "location", "harbour")["steps"]
        self.assertEqual({s["evidence_status"] for s in steps},
                         {self.P.evidence.resolve("never-registered:v9")["status"]},
                         "the WHY view reports an evidence status the registry did not give it")
        self.assertNotIn("RESOLVED", {s["evidence_status"] for s in steps})

    def test_secrets_name_who_is_in_the_dark(self):                        # ws_secrets_infer_unrecorded_knowledge
        alex, sam = self.entity("CHARACTER", "Alex"), self.entity("CHARACTER", "Sam")
        key = self.entity("OBJECT", "Key")
        self.P.universe.assert_fact(key, "location", "harbour", self.prov(), valid_from=0)
        p = kn.KnowledgeEngine.proposition(key, "location", "harbour")
        self.P.film.register_scene("S1", 1, 10.0, self.prov(), characters=[alex, sam])
        self.P.knowledge.define_secret(p, [alex], 1, self.prov(), "where the key is")
        rows = q.secrets_view(self.P)["secrets"]
        self.assertTrue(rows)
        self.assertIn("Sam", rows[0]["in_the_dark"], "a character who does not hold the secret is not shown as in the dark")

    def test_every_untrustworthy_status_reaches_the_other_surfaces(self):  # ws_untrustworthy_only_reads_mis_attached
        rec = {"draft_transitions": [{"decisions": [
            {"status": "MIS_ATTACHED", "new_scene_ref": "S1", "reason": "moved"},
            {"status": "NEEDS_REVIEW", "new_scene_ref": "S2", "reason": "content changed"},
            {"status": "ORPHANED", "old_scene_ref": "S3", "reason": "scene gone"}]}]}
        out = q.untrustworthy_scene_refs(rec)
        self.assertEqual(sorted(out), ["S1", "S2", "S3"])

    def test_an_untagged_line_is_not_reported_as_checked(self):            # ws_untagged_line_reads_consistent
        self.P.ingest(DRAFT1, fmt="fountain", name="d.fountain")
        view = q.dialogue_integrity_view(self.P, "S1")
        self.assertTrue(view["lines"])
        self.assertEqual({r["state"] for r in view["lines"]}, {"UNTAGGED"})
        self.assertEqual(view["untagged"], len(view["lines"]))

    def test_coverage_never_claims_cover_or_gap_from_an_absence(self):     # ws_shotlist_infers_coverage
        self.P.ingest(DRAFT1, fmt="fountain", name="d.fountain")
        claim = str(q.shotlist_view(self.P, {"project_id": "u1", "runtime_root": self.tmp})["coverage_claim"])
        self.assertTrue(claim.startswith("NONE"), claim)
        self.assertIn("does not infer", claim)
        for row in q.coverage_view(self.P)["scenes"]:       # a scene with no shots is UNKNOWN, never "uncovered"
            if row["shots"] == 0:
                self.assertEqual(row["possible_gaps"], [])
                self.assertIn("nothing has been entered", row["why"])

    def test_an_empty_production_desk_says_nothing_is_recorded(self):      # ws_production_empty_claims_no_problem
        self.P.ingest(DRAFT1, fmt="fountain", name="d.fountain")
        self.assertTrue(q.production_view(self.P)["nothing_recorded"])


class ShotlistColumnTests(unittest.TestCase):
    def test_a_shot_list_without_the_required_columns_is_refused(self):    # ws_shotlist_guesses_columns
        tmp = tempfile.mkdtemp(prefix="fc1-gap-ws-")
        try:
            app = create_app(workstation_home=tmp); app.logger.disabled = True
            c = app.test_client()
            pid = c.post("/projects/new", data={"name": "p", "screenplay": (io.BytesIO(DRAFT1.encode()), "p.fountain")},
                         content_type="multipart/form-data").headers["Location"].rsplit("/", 1)[-1]
            # The property this owns is the REASON: MIND asks the filmmaker to declare the columns instead of letting
            # the import fail later with a generic refusal. Safety is guarded twice (the ingestor also refuses, so a
            # header is never guessed either way) — that defence in depth is why only the reason distinguishes them.
            for form in ({}, {"col_scene": "scene"}, {"col_label": "label"}):
                data = {"shotlist": (io.BytesIO(b"scene,label,size\nS1,wide of the room,WIDE\n"), "sl.csv")}
                data.update(form)
                r = c.post("/projects/%s/shotlist" % pid, data=data, content_type="multipart/form-data", headers=LOCAL)
                self.assertEqual(r.status_code, 400, r.data[:200])
                body = r.data.decode()
                self.assertIn("Column mapping required", body, form)
                self.assertIn("never guessed", body, form)
            ok = c.post("/projects/%s/shotlist" % pid, data={"shotlist": (io.BytesIO(b"scene,label\nS1,wide\n"), "sl.csv"),
                                                             "col_scene": "scene", "col_label": "label"},
                        content_type="multipart/form-data", headers=LOCAL)
            self.assertIn(ok.status_code, (200, 302), ok.data[:200])          # a declared mapping still imports
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()


class NaturalLanguageAbsenceTests(_P):
    """FINAL CLOSURE closing census — the last wrong-reason catch-alls: the natural-language answers turned ANY failure
    of the scene lookup into 'There is no scene X in this project.' An unreadable store is not an absence."""

    def ask(self, question):
        from mind_language import nl
        return nl.answer(self.P, question) if hasattr(nl, "answer") else nl.ask(self.P, question)

    def test_a_missing_scene_is_still_answered_as_absent(self):
        self.P.ingest(DRAFT1, fmt="fountain", name="d.fountain")
        out = str(self.ask("who knows what at scene S9"))
        self.assertIn("no scene", out.lower())

    def test_an_unreadable_store_is_not_answered_as_a_missing_scene(self):
        import glob
        from mind_universe.ownership import CorruptStore
        self.P.ingest(DRAFT1, fmt="fountain", name="d.fountain")
        path = glob.glob(os.path.join(self.tmp, "**", "scenes.json"), recursive=True)[0]
        with open(path, "w", encoding="utf-8") as f:
            f.write("{ corrupt")
        with self.assertRaises(CorruptStore):
            self.ask("who knows what at scene S1")


class AskBoundaryLaunderingTests(unittest.TestCase):
    """FINAL CLOSURE closing census, Founder-confirmed as closure-blocking:
        STORE/LOOKUP FAILURE != SCENE ABSENCE.  UNREADABLE/CORRUPT STATE != NOT FOUND.
    The whole ask boundary is checked, not only the repaired line: a corrupt store behind a character question or a
    scene question must reach the operator as the unreadable-store refusal, never as 'I couldn't identify that
    character' and never as 'There is no scene X'."""
    LOCAL = {"Host": "127.0.0.1", "Origin": "http://127.0.0.1"}
    SCRIPT = b"INT. ROOM - DAY\n\nNIA, 11, watches.\n\nNIA\nGo.\n"

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fc1-ask-")
        self.app = create_app(workstation_home=self.tmp); self.app.logger.disabled = True
        self.c = self.app.test_client()
        self.pid = self.c.post("/projects/new", data={"name": "p", "screenplay": (io.BytesIO(self.SCRIPT), "p.fountain")},
                               content_type="multipart/form-data").headers["Location"].rsplit("/", 1)[-1]
        self.root = ProjectRegistry().get(self.pid)["runtime_root"]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def corrupt(self, store):
        import glob
        path = [p for p in glob.glob(os.path.join(self.root, "**", store), recursive=True)][0]
        with open(path, "w", encoding="utf-8") as f:
            f.write("{ corrupt")

    def ask(self, question):
        return self.c.post("/projects/%s/ask" % self.pid, data={"question": question}, headers=self.LOCAL)

    def test_a_healthy_question_is_answered(self):
        self.assertEqual(self.ask("what does NIA know").status_code, 200)

    def test_a_corrupt_entity_store_is_not_answered_as_an_unidentifiable_character(self):
        self.corrupt("entities.json")
        r = self.ask("what does NIA know")
        body = r.data.decode()
        self.assertEqual(r.status_code, 500)
        self.assertIn("store is unreadable", body)
        self.assertNotIn("couldn't identify", body)

    def test_a_corrupt_scene_store_is_not_answered_as_a_missing_scene(self):
        # BOTH answers that look a scene up must behave this way — the first campaign run showed the second site
        # (scene impact) was unguarded because only the who-knows question was asked.
        for question in ("who knows what at scene S1", "what breaks if I remove scene S1"):
            self.setUp() if question != "who knows what at scene S1" else None
            self.corrupt("scenes.json")
            r = self.ask(question)
            body = r.data.decode()
            self.assertEqual(r.status_code, 500, question)
            self.assertIn("store is unreadable", body, question)
            self.assertNotIn("There is no scene", body, question)

    def test_a_genuinely_missing_scene_is_still_answered_as_absent_on_both_paths(self):
        from mind_language import nl
        from mind_universe.platform import MindPlatform
        P = MindPlatform(ProjectRegistry().get(self.pid)["runtime_root"], self.pid)
        for question in ("who knows what at scene S9", "what breaks if I remove scene S9"):
            self.assertIn("no scene", str(nl.ask(P, question)).lower(), question)
