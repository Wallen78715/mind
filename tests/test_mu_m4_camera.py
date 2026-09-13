"""M4 — Camera / coverage / grammar / motif battery."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro
from mind_universe import camera_mind as cam
from mind_universe import causality as cz
from mind_universe import character_mind as cm
from mind_universe import epistemic as ep
from mind_universe import film_mind as fm
from mind_universe import knowledge as kn
from mind_universe import ownership as own
from mind_universe import runtime_root as rr
from mind_universe import staging_mind as sm
from mind_universe import universe as uv


def prov(uid="u1"):
    return ep.make_provenance("shotlist:v1", "SHOTLIST", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-m4-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        self.authority = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
        reader = ro.AuthorityReadAdapter(self.authority, "u1")
        self.u = uv.Universe(self.root.path, "u1", self.audit, authority_reader=reader)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.z = cz.WorldCausality(self.root.path, self.u, self.audit, knowledge=self.k)
        self.s = sm.StagingMind(self.root.path, self.u, self.k, self.f, self.c, self.z, self.audit)
        self.m = cam.CameraMind(self.root.path, self.u, self.f, self.c, self.s, self.audit, authority_reader=reader)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.sam = self.u.create_entity("CHARACTER", "Sam", prov())["entity_id"]
        self.f.register_scene("sc1", 1, 5.0, prov(), characters=[self.alex, self.sam])
        self.f.register_scene("sc2", 2, 15.0, prov(), characters=[self.alex, self.sam])
        self.f.assert_purpose("sc1", "REVEAL", "script:p3", prov())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def founder(self):
        return self.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "grammar", "ok")["id"]

    def captain(self):
        return self.authority.record(Actor.CAPTAIN, StatementType.CAPTAIN_RECOMMENDATION, "grammar", "rec")["id"]

    def evs(self, event):
        return [e for e in self.audit.entries() if e["event"] == event]


class ShotAndIntentTests(_Base):
    def test_shots_need_sources_valid_enums_and_register_graph_nodes(self):
        with self.assertRaises(cam.SourceRequired):
            self.m.shot("sc1", "1A", "CU", "STATIC", [self.alex], "", prov())
        with self.assertRaises(cam.CameraMindError):
            self.m.shot("sc1", "1A", "HUGE", "STATIC", [self.alex], "e", prov())
        with self.assertRaises(cam.CameraMindError):
            self.m.shot("sc1", "1A", "CU", "STATIC", [self.alex], "e", prov(), lens_mm=-50)
        sh = self.m.shot("sc1", "1A", "CU", "STATIC", [self.alex], "sl:1", prov(), lens_mm=50)
        self.assertEqual(sh["material"], "PLANNED")
        self.assertIn("SHOT:" + sh["shot_id"], self.f._load("nodes"))
        self.assertEqual(self.f._load("nodes")["SHOT:" + sh["shot_id"]]["truth"], "OBSERVATION")

    def test_intentions_need_evidence_and_asserted_purpose(self):
        sh = self.m.shot("sc1", "1A", "CU", "STATIC", [self.alex], "sl:1", prov())
        self.assertEqual(self.m.why_shot(sh["shot_id"])["truth"], "UNKNOWN")
        with self.assertRaises(cam.SourceRequired):
            self.m.intend(sh["shot_id"], "SCENE_PURPOSE", "REVEAL", "", prov())
        with self.assertRaises(cam.CameraMindError):
            self.m.intend(sh["shot_id"], "SCENE_PURPOSE", "TENSION", "e", prov())   # not asserted for sc1
        self.assertEqual(len(self.evs("CAMERA_INTENT_PURPOSE_NOT_ASSERTED")), 1)
        with self.assertRaises(cam.CameraMindError):
            self.m.intend(sh["shot_id"], "VIBES", "x", "e", prov())
        i = self.m.intend(sh["shot_id"], "SCENE_PURPOSE", "REVEAL", "dir:note1", prov())
        self.assertEqual(i["truth"], "CREATIVE_JUDGMENT")
        self.m.intend(sh["shot_id"], "EMOTIONAL_RELATION", [self.alex, self.sam], "dir:note2", prov())
        self.assertEqual(len(self.m.why_shot(sh["shot_id"])["intentions"]), 2)


class CoverageTests(_Base):
    def test_coverage_measured_only_against_declared_options(self):
        self.assertEqual(self.m.coverage("sc1")["truth"], "UNKNOWN")   # no options: no conventional-coverage finding
        a = self.m.shot("sc1", "1A", "CU", "STATIC", [self.alex], "sl:1", prov())
        self.m.shot("sc1", "1B", "MS", "STATIC", [self.alex, self.sam], "sl:2", prov())
        with self.assertRaises(cam.CameraMindError):
            self.m.editorial_option("sc1", "bad", [{"subject": self.alex, "size": "GIANT"}], "e", prov())
        with self.assertRaises(cam.SourceRequired):
            self.m.editorial_option("sc1", "x", [], "", prov())
        self.m.editorial_option("sc1", "cut to Alex's reaction", [{"subject": self.alex, "size": "CU"}], "ed:1", prov())
        self.m.editorial_option("sc1", "Sam alone", [{"subject": self.sam, "size": "CU"}], "ed:2", prov())
        cov = self.m.coverage("sc1", material="PLANNED")
        self.assertEqual([o["status"] for o in cov["options"]], ["SUPPORTED", "UNSUPPORTED"])
        self.assertEqual(cov["options"][0]["needs"][0]["supported_by"], [a["shot_id"]])
        # planned material is not available material
        self.assertEqual([o["status"] for o in self.m.coverage("sc1")["options"]], ["UNSUPPORTED", "UNSUPPORTED"])
        with self.assertRaises(cam.SourceRequired):
            self.m.set_material(a["shot_id"], "AVAILABLE", "", prov())
        self.m.set_material(a["shot_id"], "AVAILABLE", "dailies:d1", prov())
        self.assertEqual([o["status"] for o in self.m.coverage("sc1")["options"]], ["SUPPORTED", "UNSUPPORTED"])


class NecessityTests(_Base):
    def test_unique_shared_redundant_nothing_deleted(self):
        a = self.m.shot("sc1", "1A", "CU", "STATIC", [self.alex], "sl:1", prov())
        b = self.m.shot("sc1", "1B", "CU", "DOLLY", [self.alex], "sl:2", prov())
        c = self.m.shot("sc1", "1C", "WS", "STATIC", [self.alex, self.sam], "sl:3", prov())
        self.m.intend(a["shot_id"], "SCENE_PURPOSE", "REVEAL", "n1", prov())
        self.m.intend(b["shot_id"], "SCENE_PURPOSE", "REVEAL", "n2", prov())
        self.m.intend(b["shot_id"], "MOVEMENT", "push in", "n3", prov())
        n = self.m.necessity("sc1")
        v = {x["label"]: x["verdict"] for x in n["shots"]}
        self.assertEqual(v, {"1A": "POSSIBLY_REDUNDANT", "1B": "UNIQUE_VALUE", "1C": "NO_EVIDENCED_INTENTION"})
        self.assertEqual(n["deleted"], [])
        self.assertEqual(len(self.m.shots_of("sc1")), 3)


class GrammarTests(_Base):
    def test_approval_needs_real_founder_statement_and_cloning_refused(self):
        with self.assertRaises(cam.CameraMindError):
            self.m.record_tendency("LENS", "35mm", "sl:1", prov(), style_of="A Famous Director")
        self.assertEqual(len(self.evs("STYLE_CLONING_REFUSED")), 1)
        with self.assertRaises(cam.SourceRequired):
            self.m.record_tendency("LENS", "35mm", "", prov())
        with self.assertRaises(cam.CameraMindError):
            self.m.record_tendency("LENS", "35mm", "sl:1", prov(), founder_statement_id="forged")
        with self.assertRaises(cam.CameraMindError):
            self.m.record_tendency("LENS", "35mm", "sl:1", prov(), founder_statement_id=self.captain())
        t = self.m.record_tendency("LENS", "35mm", "sl:1", prov())
        self.assertEqual((t["approved"], t["truth"]), (False, "INFERENCE"))
        t2 = self.m.record_tendency("LENS", "35mm", "sl:2", prov(), founder_statement_id=self.founder())
        self.assertEqual((t2["approved"], t2["truth"]), (True, "OBSERVATION"))
        g = self.m.grammar()
        self.assertEqual(g["dimensions"]["LENS"]["tendencies"][0]["count"], 2)
        self.assertTrue(g["dimensions"]["LENS"]["tendencies"][0]["approved"])
        self.assertEqual(g["dimensions"]["PALETTE"]["truth"], "UNKNOWN")
        self.assertEqual(g["style_source"], "project material only")


class MotifTests(_Base):
    def test_intentionality_unknown_unless_evidenced(self):
        with self.assertRaises(cam.SourceRequired):
            self.m.motif("OBJECT", "red key", "sc1", "", prov())
        self.m.motif("OBJECT", "red key", "sc1", "fr:12", prov())
        self.assertEqual(self.m.rhymes()["rhymes"], [])          # one occurrence is not a rhyme
        self.m.motif("OBJECT", "red key", "sc2", "fr:40", prov())
        r = self.m.rhymes()
        self.assertEqual(r["rhymes"][0]["intentionality"], "UNKNOWN")
        self.assertEqual([o["scene_ref"] for o in r["rhymes"][0]["occurrences"]], ["sc1", "sc2"])
        with self.assertRaises(cam.SourceRequired):
            self.m.motif_intent("OBJECT", "red key", "", prov())
        with self.assertRaises(cam.CameraMindError):
            self.m.motif_intent("COLOR", "red", "dir:1", prov())
        self.m.motif_intent("OBJECT", "red key", "dir:note", prov())
        self.assertEqual(self.m.rhymes()["rhymes"][0]["intentionality"], "INTENDED")
        c = self.m.contrast("COLOR", "warm", "cold", "sc1", "sc2", "dir:2", prov())
        self.assertEqual(c["intentionality"], "UNKNOWN")
        self.assertEqual(len(self.m.rhymes()["contrasts"]), 1)


class IsolationTests(_Base):
    def test_canon_untouched_and_restart(self):
        fp = own.fingerprint([self.u.store.base])
        sh = self.m.shot("sc1", "1A", "CU", "STATIC", [self.alex], "sl:1", prov())
        self.m.intend(sh["shot_id"], "SCENE_PURPOSE", "REVEAL", "n1", prov())
        self.m.record_tendency("MOVEMENT", "STATIC", "sl:1", prov())
        self.m.coverage("sc1"); self.m.necessity("sc1"); self.m.grammar(); self.m.rhymes()
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base]), "universe canon")
        audit2 = AuditLedger(self.audit.path)
        u = uv.Universe(self.root.path, "u1", audit2); k = kn.KnowledgeEngine(self.root.path, u, audit2)
        f = fm.FilmMind(self.root.path, u, k, audit2); c = cm.CharacterMind(self.root.path, u, k, f, audit2)
        z = cz.WorldCausality(self.root.path, u, audit2, knowledge=k)
        s = sm.StagingMind(self.root.path, u, k, f, c, z, audit2)
        m2 = cam.CameraMind(self.root.path, u, f, c, s, audit2)
        self.assertEqual(len(m2.shots_of("sc1")), 1)
        self.assertEqual(m2.why_shot(sh["shot_id"])["intentions"][0]["target"], "REVEAL")
        self.assertEqual(audit2.verify_chain(), len(audit2.entries()))


if __name__ == "__main__":
    unittest.main()
