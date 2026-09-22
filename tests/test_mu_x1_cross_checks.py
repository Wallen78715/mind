"""X1 — cross-engine intelligence battery (emergent capabilities)."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from mind_universe import character_mind as cm, cross_checks as xc, epistemic as ep, film_mind as fm
from mind_universe import knowledge as kn, ownership as own, runtime_root as rr, universe as uv


def prov(uid="u1"):
    return ep.make_provenance("script:v1", "SCRIPT", uid, "v1", "read")


class CrossCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-x1-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        self.u = uv.Universe(self.root.path, "u1", self.audit)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.x = xc.CrossChecks(self.u, self.k, self.f, self.c)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=10)
        self.u.assert_fact(self.key, "owner", "Sam", prov(), valid_from=0)
        self.p = kn.KnowledgeEngine.proposition(self.key, "location", "harbour")
        self.q = kn.KnowledgeEngine.proposition(self.key, "owner", "Sam")
        self.f.register_scene("sc1", 1, 5.0, prov(), characters=[self.alex])
        self.f.register_scene("sc2", 2, 15.0, prov(), characters=[self.alex])
        self.f.register_scene("sc3", 3, 25.0, prov(), characters=[self.alex])
        self.f.register_scene("sc4", 4, None, prov(), characters=[self.alex])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_audience_lead_two_clocks(self):
        self.f.audience_learns(self.p, "sc2", prov())
        self.f.audience_learns(self.q, "sc1", prov())
        self.assertEqual(self.x.audience_lead(self.alex, "sc1")["lead"], [{"proposition": self.q, "character_state": "DOES_NOT_KNOW", "world": "KNOWN",
            # FINAL CLOSURE: lead rows now carry the one irony predicate's verdict (additive); pinned exactly, not loosened
            "irony_established": True, "irony_reason": None}])
        r = self.x.audience_lead(self.alex, "sc2")
        self.assertEqual(len(r["lead"]), 2); self.assertEqual(r["shared"], [])
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 12, "s", prov())
        r = self.x.audience_lead(self.alex, "sc2")
        self.assertEqual([x["proposition"] for x in r["lead"]], [self.q])
        self.assertEqual([x["proposition"] for x in r["shared"]], [self.p])
        self.assertEqual(self.x.audience_lead(self.alex, "sc4")["truth"], "UNKNOWN")

    def test_information_load_counts_first_exposure_only(self):
        self.f.audience_learns(self.q, "sc1", prov()); self.f.audience_learns(self.q, "sc2", prov())
        self.f.audience_learns(self.p, "sc2", prov())
        il = self.x.information_load()
        self.assertEqual([s["count"] for s in il["scenes"]], [1, 1, 0, 0]); self.assertEqual(il["total"], 2)

    def test_scene_knowledge_audit_sweeps_claims(self):
        self.c.record_line(self.alex, "sc2", "The key's in the harbour.", "e1", prov(), claims=[self.p])
        self.c.record_line(self.alex, "sc2", "Sam owns it.", "e2", prov(), claims=[self.q])
        a = self.x.scene_knowledge_audit("sc2")
        self.assertEqual(len(a["checked"]), 2); self.assertEqual(len(a["flagged"]), 2)
        self.k.acquire(self.alex, self.q, "KNOWS", "DOCUMENT", 1, "deed", prov())
        a = self.x.scene_knowledge_audit("sc2")
        self.assertEqual([r["verdict"] for r in a["checked"]], ["UNSUPPORTED_CLAIM", "CONSISTENT"])
        self.c.record_line(self.alex, "sc4", "x", "e3", prov(), claims=[self.p])
        self.assertEqual(self.x.scene_knowledge_audit("sc4")["truth"], "UNKNOWN")

    def test_emotion_cause_check(self):
        self.c.emotional_state(self.alex, "sc2", "dread", "HIGH", "learns where the key is", "e1", prov(), cause_proposition=self.p)
        r = self.x.emotion_cause_check(self.alex)
        self.assertEqual(r["findings"][0]["finding"], "EMOTION_CAUSED_BY_UNHELD_KNOWLEDGE")
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 12, "s", prov())
        self.assertEqual(self.x.emotion_cause_check(self.alex)["findings"], [])

    def test_never_writes(self):
        fp = own.fingerprint([self.u.store.base, self.k.store.base, self.f.store.base if self.f.store.base != self.k.store.base else self.u.store.base])
        self.f.audience_learns(self.p, "sc2", prov())
        fp = own.fingerprint([self.u.store.base, self.k.store.base])
        self.x.audience_lead(self.alex, "sc2"); self.x.information_load(); self.x.scene_knowledge_audit("sc2"); self.x.emotion_cause_check(self.alex)
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base, self.k.store.base]))


if __name__ == "__main__":
    unittest.main()
