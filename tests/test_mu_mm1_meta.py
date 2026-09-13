"""Meta-Mind package 1 battery (§5.1-§5.10)."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from mind_universe import character_mind as cm, epistemic as ep, film_mind as fm, knowledge as kn, meta_mind as mm
from mind_universe import ownership as own, runtime_root as rr, universe as uv


def prov(uid="u1", src="script:v1", ver="v1"):
    return ep.make_provenance(src, "SCRIPT", uid, ver, "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-mm1-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        self.u = uv.Universe(self.root.path, "u1", self.audit)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.mm = mm.MetaMind(self.root.path, self.u, self.audit)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.f.register_scene("sc1", 1, 5.0, prov(), characters=[self.alex])
        self.c.observe(self.alex, "sc1", "GOAL", "escape", "e1", prov())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class AuditorTests(_Base):
    def test_audit_finds_planted_violations_without_modifying(self):
        self.assertEqual(self.mm.epistemic_audit()["count"], 0)
        # plant violations directly in a derived store (simulating a bug elsewhere)
        arc = self.c._load("arc")
        oid = list(arc)[0]
        arc[oid]["truth"] = "FACT"
        arc["planted1"] = {"truth": "INFERENCE", "provenance": None, "confidence": {"kind": "ESTIMATED", "value": 0.9}}
        arc["planted2"] = {"truth": "VERIFIED"}
        self.c._save("arc", arc)
        fp = own.fingerprint([os.path.join(self.c.store.base, "arc_observations.json")])
        r = self.mm.epistemic_audit(current_source_versions={"script:v1": "v2"})
        kinds = sorted(f["kind"] for f in r["findings"])
        self.assertEqual(kinds, ["DERIVED_RECORD_CLAIMS_FACT", "MISSING_PROVENANCE", "OUTLIVED_SOURCE",
                                 "OUTLIVED_SOURCE", "UNKNOWN_TRUTH_LABEL", "UNSUPPORTED_CONFIDENCE"])  # scene + arc obs
        own.assert_unchanged(fp, own.fingerprint([os.path.join(self.c.store.base, "arc_observations.json")]), "records")
        self.assertEqual(len(self.mm._load("audits")), 2)

    def test_meta_files_are_not_audited_as_layer_one(self):
        self.mm.lineage_start("q")
        self.assertEqual(self.mm.epistemic_audit()["count"], 0)


class LineageAndCircularityTests(_Base):
    def test_lineage_typed_steps_and_no_fact_conclusion(self):
        L = self.mm.lineage_start("Does Sc2 depend on Sc1?")
        lid = L["lineage_id"]
        self.mm.lineage_step(lid, "INPUT", "scene records", truth="OBSERVATION", evidence_ids=["scenes.json"])
        self.mm.lineage_step(lid, "RULE", "REVEALS edge implies dependency", supported_by=["s1"])
        with self.assertRaises(mm.MetaMindError):
            self.mm.lineage_step(lid, "CONCLUSION", "Sc2 depends on Sc1", truth="FACT", supported_by=["s2"])
        with self.assertRaises(mm.MetaMindError):
            self.mm.lineage_step(lid, "CONCLUSION", "x", supported_by=["s9"])
        with self.assertRaises(mm.MetaMindError):
            self.mm.lineage_step(lid, "GUESS", "x")
        self.mm.lineage_step(lid, "CONCLUSION", "Sc2 depends on Sc1", supported_by=["s2"])
        self.mm.lineage_step(lid, "RESULT", "yes, via REVEALS", supported_by=["s3"])
        L = self.mm.lineage(lid)
        self.assertEqual(L["result"], "s4"); self.assertEqual(len(L["edges"]), 3)
        self.assertFalse(self.mm.circularity(lid)["circular"])

    def test_circularity_and_mutual_support(self):
        r = self.mm.circularity(extra_edges=[("A", "B"), ("B", "C"), ("C", "A"), ("C", "D")])
        self.assertTrue(r["circular"]); self.assertEqual(r["cycles"], [["A", "B", "C"]])
        self.assertEqual(r["unsupported_cycles"][0]["finding"], "MUTUAL_SUPPORT_WITHOUT_INDEPENDENT_EVIDENCE")
        L = self.mm.lineage_start("q"); lid = L["lineage_id"]
        self.mm.lineage_step(lid, "INPUT", "src", truth="OBSERVATION", evidence_ids=["doc:1"])
        self.mm.lineage_step(lid, "CONCLUSION", "c", supported_by=["s1"])
        self.assertEqual(self.mm.circularity(lid)["cycles"], [])
        self.assertFalse(self.mm.circularity(extra_edges=[("A", "B")])["circular"])


class DiversityAndContradictionTests(_Base):
    def test_single_source_corroboration_flagged(self):
        self.c.observe(self.alex, "sc1", "BELIEF", "safe", "e2", prov())
        d = self.mm.evidence_diversity("arc_observations.json")
        self.assertTrue(d["single_source_corroboration"]); self.assertEqual(d["independent_families"], 1)
        self.c.observe(self.alex, "sc1", "BEHAVIOR", "runs", "e3", prov(src="interview:1"))
        d = self.mm.evidence_diversity("arc_observations.json")
        self.assertFalse(d["single_source_corroboration"]); self.assertEqual(d["independent_families"], 2)

    def test_contradiction_core_distinguishes_kinds(self):
        claims = [
            {"id": "a", "subject": "key", "predicate": "location", "value": "harbour", "version": "v1"},
            {"id": "b", "subject": "key", "predicate": "location", "value": "attic", "version": "v2"},
            {"id": "c", "subject": "key", "predicate": "colour", "value": "red", "at": 5},
            {"id": "d", "subject": "key", "predicate": "colour", "value": "blue", "at": 50},
            {"id": "e", "subject": "key", "predicate": "owner", "value": "Sam", "scope": "main"},
            {"id": "f", "subject": "key", "predicate": "owner", "value": "Mira", "scope": "alt"},
            {"id": "g", "subject": "key", "predicate": "material", "value": "iron"},
            {"id": "h", "subject": "key", "predicate": "material", "value": "brass"},
        ]
        r = self.mm.contradiction_core(claims)
        verdicts = sorted(p["verdict"] for p in r["pairs"])
        self.assertEqual(verdicts, ["SCOPE_DIFFERENCE", "TIME_DIFFERENCE", "TRUE_CONTRADICTION", "VERSION_DIFFERENCE"])
        self.assertEqual(r["true_contradictions"][0]["predicate"], "material")


class DissentAndCouncilTests(_Base):
    def test_minority_report_preserved_and_majority_never_promotes(self):
        with self.assertRaises(mm.MetaMindError):
            self.mm.synthesis("q", [])
        r = self.mm.synthesis("Is the twist earned?", [
            {"agent": "m1", "position": "yes", "evidence_ids": ["n1"]},
            {"agent": "m2", "position": "yes", "evidence_ids": []},
            {"agent": "m3", "position": "no", "evidence_ids": ["n2", "n3"]}])
        self.assertEqual((r["majority"], r["truth"], r["dissent_count"]), ("yes", "PROPOSAL", 1))
        self.assertEqual(r["strongest_dissent"]["agent"], "m3")
        with self.assertRaises(mm.MetaMindError):
            self.mm.promote_by_majority(r["dissent_id"])
        self.assertFalse(self.mm._load("dissent")[r["dissent_id"]]["promoted"])

    def test_critic_council_rotation_and_evidence(self):
        with self.assertRaises(mm.MetaMindError):
            self.mm.critique("SCENE:sc1", "CONTINUITY", "x", [])
        with self.assertRaises(mm.MetaMindError):
            self.mm.critique("SCENE:sc1", "VIBES", "x", ["e"])
        self.mm.critique("SCENE:sc1", "RIGHTS", "song not cleared", ["cue:1"], severity="BLOCKER")
        self.mm.critique("SCENE:sc1", "ANTI_CLICHE", "rain at the funeral", ["sc1"])
        c = self.mm.council("SCENE:sc1", rotation_seed=3)
        self.assertEqual(c["reviewed"], ["ANTI_CLICHE", "RIGHTS"]); self.assertEqual(len(c["pending"]), 9)
        self.assertEqual(c["rotation"][0], mm.CRITICS[3]); self.assertEqual(len(c["blockers"]), 1)
        self.assertEqual(self.mm.council("SCENE:sc1", rotation_seed=0)["rotation"][0], "CONTINUITY")
        self.assertTrue(all(not f["repaired"] for f in c["findings"]))


class CalibrationErrorStalenessTests(_Base):
    def test_calibration_flags_overconfidence(self):
        with self.assertRaises(mm.MetaMindError):
            self.mm.predict("WORLD", "x", 0.9, ["e"])
        ids = [self.mm.predict("PRODUCTION", "harbour available", "HIGH", ["e"])["prediction_id"] for _ in range(3)]
        self.assertEqual(self.mm.calibration()["truth"], "UNKNOWN")
        for i, ok in zip(ids, (False, False, True)):
            self.mm.record_outcome(i, ok, "sched:%s" % i)
        r = self.mm.calibration()
        self.assertEqual(r["by_domain"]["PRODUCTION"]["HIGH"]["hit_rate"], 0.33)
        self.assertEqual(r["flags"][0]["finding"], "OVERCONFIDENT_HIGH_BAND")
        with self.assertRaises(mm.MetaMindError):
            self.mm.record_outcome(ids[0], True, "")

    def test_error_memory_probes_and_recurrence(self):
        with self.assertRaises(mm.MetaMindError):
            self.mm.record_error("KNOWLEDGE_LEAKAGE", "x", "founder", ["e"], "")
        e = self.mm.record_error("KNOWLEDGE_LEAKAGE", "audience knowledge reached a character", "founder", ["audit:1"],
                                 "state_of(character) must equal DOES_NOT_KNOW without acquisition")
        self.assertEqual(self.mm.error_memory()["recurring"], [])
        self.mm.recurrence(e["error_id"], "audit:2")
        self.assertEqual(self.mm.error_memory()["recurring"], [e["error_id"]])
        self.assertEqual(len(self.mm.error_memory()["probes"]), 1)

    def test_staleness_engine_refuses_stale_publish(self):
        arc = self.c._load("arc"); oid = list(arc)[0]
        self.assertTrue(self.mm.publish_gate("arc_observations.json", oid)["publishable"])
        with self.assertRaises(mm.MetaMindError):
            self.mm.advance_source("script:v1", "v2", "")
        self.mm.advance_source("script:v1", "v2", "delivery:2")
        g = self.mm.publish_gate("arc_observations.json", oid)
        self.assertEqual((g["publishable"], g["truth"]), (False, "STALE"))
        st = self.mm.stale_records()
        self.assertEqual(st["count"], 2)   # the scene and the arc observation both derive from script:v1
        self.assertEqual(st["publishable"], [])
        self.assertEqual(len([e for e in self.audit.entries() if e["event"] == "STALE_PUBLISH_REFUSED"]), 1)
        self.c.observe(self.alex, "sc1", "GOAL", "escape", "e9", prov(ver="v2"))
        new = [k for k in self.c._load("arc") if k != oid][0]
        self.assertTrue(self.mm.publish_gate("arc_observations.json", new)["publishable"])

    def test_canon_untouched(self):
        fp = own.fingerprint([self.u.store.base])
        self.mm.epistemic_audit(); self.mm.evidence_diversity(); self.mm.stale_records()
        self.mm.synthesis("q", [{"agent": "a", "position": "x", "evidence_ids": []}])
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base]), "universe canon")


if __name__ == "__main__":
    unittest.main()
