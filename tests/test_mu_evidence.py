"""Evidence registry battery — evidence ids must resolve; dangling evidence is found, never repaired."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from mind_universe import character_mind as cm, epistemic as ep, evidence as ev, film_mind as fm, ingest as ig
from mind_universe import knowledge as kn, meta_mind as mm, ownership as own, runtime_root as rr, universe as uv


def prov(uid="u1"):
    return ep.make_provenance("script:v1", "SCRIPT", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-evr-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        self.u = uv.Universe(self.root.path, "u1", self.audit)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.r = ev.EvidenceRegistry(self.root.path, self.u, self.audit)
        self.meta = mm.MetaMind(self.root.path, self.u, self.audit)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.f.register_scene("sc1", 1, 5.0, prov(), characters=[self.alex])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class RegistryTests(_Base):
    def test_register_needs_kind_version_supplier_and_refuses_version_overwrite(self):
        with self.assertRaises(ev.EvidenceError):
            self.r.register_source("dir:", "VIBES", "1", "director", family_prefix=True)
        for bad in (("", "NOTES", "1", "director"), ("dir:", "NOTES", "", "director"), ("dir:", "NOTES", "1", "")):
            with self.assertRaises(ev.EvidenceError):
                self.r.register_source(*bad, family_prefix=True)
        self.r.register_source("dir:", "NOTES", "1", "director", family_prefix=True)
        self.r.register_source("dir:", "NOTES", "1", "director", family_prefix=True)   # same version: fine
        with self.assertRaises(ev.EvidenceError):
            self.r.register_source("dir:", "NOTES", "2", "director", family_prefix=True)
        self.assertEqual(len([e for e in self.audit.entries() if e["event"] == "EVIDENCE_SOURCE_REFUSED"]), 4)

    def test_resolution_exact_family_locator_and_dangling(self):
        self.r.register_source("dir:", "NOTES", "1", "director", family_prefix=True)
        self.r.register_source("screenplay:harbour@1f3a9b2c7e4d", "SCREENPLAY", "sha", "ingest", sha256="x")
        self.r.register_source("dir:special", "NOTES", "3", "director")          # exact id inside the family
        r = self.r.resolve("dir:note5")
        self.assertEqual((r["status"], r["source_id"], r["locator"], r["family"]), ("RESOLVED", "dir:", "note5", True))
        r = self.r.resolve("dir:special")
        self.assertEqual((r["status"], r["source_id"], r["locator"], r["version"]), ("RESOLVED", "dir:special", None, "3"))
        r = self.r.resolve("screenplay:harbour@1f3a9b2c7e4d#S3:L12")
        self.assertEqual((r["status"], r["locator"]), ("RESOLVED", "S3:L12"))
        for bad in ("dir:", "sched:9", "", None, "screenplay:harbour@ffffffffffff#S1:L1"):
            self.assertEqual(self.r.resolve(bad)["status"], "DANGLING", bad)

    def test_audit_finds_dangling_evidence_and_repairs_nothing(self):
        self.c.observe(self.alex, "sc1", "GOAL", "escape", "dir:note1", prov())
        self.c.observe(self.alex, "sc1", "BELIEF", "safe", "sched:9", prov())
        a = self.r.audit_records(self.meta._iter_records())
        kinds = {(f["store"], f["evidence_id"]) for f in a["findings"]}
        self.assertIn(("arc_observations.json", "dir:note1"), kinds); self.assertIn(("arc_observations.json", "sched:9"), kinds)
        self.r.register_source("dir:", "NOTES", "1", "director", family_prefix=True)
        fp = own.fingerprint([os.path.join(self.c.store.base, "arc_observations.json")])
        a = self.r.audit_records(self.meta._iter_records())
        self.assertEqual([f["evidence_id"] for f in a["findings"]], ["sched:9"])
        own.assert_unchanged(fp, own.fingerprint([os.path.join(self.c.store.base, "arc_observations.json")]), "records")
        # the epistemic auditor folds it in only when a registry is supplied
        self.assertEqual([f["kind"] for f in self.meta.epistemic_audit()["findings"]], [])
        au = self.meta.epistemic_audit(evidence_registry=self.r)
        self.assertEqual([f["kind"] for f in au["findings"]], ["DANGLING_EVIDENCE"])

    def test_ingestion_registers_its_versioned_source(self):
        text = "INT. ROOM - DAY\n\nALEX\nHello.\n"
        u2 = uv.Universe(self.root.path, "u2", self.audit); k2 = kn.KnowledgeEngine(self.root.path, u2, self.audit)
        f2 = fm.FilmMind(self.root.path, u2, k2, self.audit); c2 = cm.CharacterMind(self.root.path, u2, k2, f2, self.audit)
        r2 = ev.EvidenceRegistry(self.root.path, u2, self.audit); m2 = mm.MetaMind(self.root.path, u2, self.audit)
        ing = ig.FountainIngestor(u2, f2, c2, self.audit, evidence_registry=r2)
        rep = ing.ingest(text, name="room.fountain")
        lines = [l for l in c2._load("dialogue").values()]
        self.assertEqual(len(lines), 1)
        r = r2.resolve(lines[0]["evidence_ids"][0])
        self.assertEqual((r["status"], r["kind"], r["version"]), ("RESOLVED", "SCREENPLAY", rep["source"]["sha256"]))
        self.assertEqual(r2.audit_records(m2._iter_records())["count"], 0)
        self.assertEqual(m2.epistemic_audit(evidence_registry=r2)["count"], 0)

    def test_audit_ignores_internal_cross_reference_ids_not_evidence_citations(self):
        """MU-REHEARSAL-02 finding: causality.detect_contradictions() findings carry an 'evidence' dict of
        INTERNAL record cross-references (fact/event/relation ids, e.g. 'fct_xxx') substantiating the
        finding — record-to-record provenance within the Mind's own graph, not a source citation. Every
        real evidence-source id in this project contains ':' (family:slug[@version][#locator]); an internal
        id never does. Only ':'-bearing strings should be swept as evidence-source citations."""
        synthetic = [("contradictions.json", "ctr_1", {"kind": "INCOMPATIBLE_LOCATIONS", "evidence": {"facts": ["fct_aaa111", "fct_bbb222"]}})]
        a = self.r.audit_records(synthetic)
        self.assertEqual((a["checked"], a["count"], a["findings"]), (0, 0, []))
        # a genuine evidence citation living in the SAME shape of field is still checked and still dangles
        mixed = [("contradictions.json", "ctr_2", {"kind": "X", "evidence": {"facts": ["fct_ccc333"], "source": "sched:9"}})]
        a = self.r.audit_records(mixed)
        self.assertEqual((a["checked"], [f["evidence_id"] for f in a["findings"]]), (1, ["sched:9"]))


        fp = own.fingerprint([self.u.store.base])
        self.r.register_source("dir:", "NOTES", "1", "director", family_prefix=True); self.r.resolve("dir:1"); self.r.sources()
        self.r.audit_records(self.meta._iter_records())
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base]), "universe canon")


if __name__ == "__main__":
    unittest.main()
