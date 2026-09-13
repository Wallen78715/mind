"""M5 — Editorial / rhythm / sound / music battery."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from mind_universe import camera_mind as cam, causality as cz, character_mind as cm, editorial_mind as em
from mind_universe import epistemic as ep, film_mind as fm, knowledge as kn, ownership as own
from mind_universe import runtime_root as rr, staging_mind as sm, universe as uv


def prov(uid="u1"):
    return ep.make_provenance("edl:v1", "EDL", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-m5-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        self.u = uv.Universe(self.root.path, "u1", self.audit)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.z = cz.WorldCausality(self.root.path, self.u, self.audit, knowledge=self.k)
        self.s = sm.StagingMind(self.root.path, self.u, self.k, self.f, self.c, self.z, self.audit)
        self.m = cam.CameraMind(self.root.path, self.u, self.f, self.c, self.s, self.audit)
        self.e = em.EditorialMind(self.root.path, self.u, self.f, self.m, self.audit)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        for i, t in ((1, 5.0), (2, 15.0), (3, 25.0)):
            self.f.register_scene("sc%d" % i, i, t, prov(), characters=[self.alex])
        self.a = self.m.shot("sc1", "1A", "CU", "STATIC", [self.alex], "sl:1", prov())
        self.b = self.m.shot("sc1", "1B", "WS", "STATIC", [self.alex], "sl:2", prov())
        self.m.set_material(self.a["shot_id"], "AVAILABLE", "dailies:1", prov())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def evs(self, event):
        return [e for e in self.audit.entries() if e["event"] == event]


class EditorialOptionSpaceTests(_Base):
    def test_assemblies_only_from_available_material_and_stay_simulations(self):
        with self.assertRaises(em.SimulationLaw):
            self.e.assemble("sc1", "v1", [self.a["shot_id"], self.b["shot_id"]], "cut:1", prov())   # 1B is PLANNED
        self.assertEqual(len(self.evs("ASSEMBLY_FROM_UNAVAILABLE_MATERIAL_REFUSED")), 1)
        with self.assertRaises(em.EditorialMindError):
            self.e.assemble("sc2", "v1", [self.a["shot_id"]], "cut:1", prov())   # wrong scene
        with self.assertRaises(em.EditorialMindError):
            self.e.assemble("sc1", "v1", [], "cut:1", prov())
        with self.assertRaises(em.SourceRequired):
            self.e.assemble("sc1", "v1", [self.a["shot_id"]], "", prov())
        asm = self.e.assemble("sc1", "v1", [self.a["shot_id"]], "cut:1", prov())
        self.assertEqual((asm["status"], asm["truth"]), ("SIMULATION", "PROPOSAL"))
        with self.assertRaises(em.SimulationLaw):
            self.e.mark_picture(asm["assembly_id"])
        self.assertEqual(self.e._load("assemblies")[asm["assembly_id"]]["status"], "SIMULATION")
        os_ = self.e.option_space("sc1")
        self.assertEqual(os_["available_shots"], [self.a["shot_id"]]); self.assertEqual(len(os_["assemblies"]), 1)
        self.assertEqual(self.e.option_space("sc2")["truth"], "UNKNOWN")


class RhythmTests(_Base):
    def test_transitions_consecutive_only_axes_unknown_by_default_no_norm(self):
        with self.assertRaises(em.EditorialMindError):
            self.e.transition("sc1", "sc3", "CUT", {}, "e", prov())
        with self.assertRaises(em.EditorialMindError):
            self.e.transition("sc1", "sc2", "CUT", {"VIBE": "x"}, "e", prov())
        with self.assertRaises(em.SourceRequired):
            self.e.transition("sc1", "sc2", "CUT", {}, "", prov())
        r = self.e.rhythm()
        self.assertEqual([t["kind"] for t in r["transitions"]], ["UNKNOWN", "UNKNOWN"]); self.assertIsNone(r["norm"])
        self.e.transition("sc1", "sc2", "MATCH_CUT", {"PICTURE": "key to keyhole", "EMOTION": "dread carries"}, "edl:12", prov())
        r = self.e.rhythm()
        t = r["transitions"][0]
        self.assertEqual(t["kind"], "MATCH_CUT")
        self.assertEqual((t["axes"]["PICTURE"], t["axes"]["EMOTION"], t["axes"]["SOUND"]), ("EVIDENCED", "EVIDENCED", "UNKNOWN"))
        self.assertEqual(r["transitions"][1]["truth"], "UNKNOWN")


class SoundTests(_Base):
    def test_sound_story_graph(self):
        with self.assertRaises(em.EditorialMindError):
            self.e.sound("sc1", "NOISE", "x", "e", prov())
        with self.assertRaises(em.SourceRequired):
            self.e.sound("sc1", "AMBIENCE", "harbour wind", "", prov())
        s = self.e.sound("sc1", "AMBIENCE", "harbour wind", "sfx:1", prov())
        self.assertIn("SOUND_ELEMENT:" + s["sound_id"], self.f._load("nodes"))
        self.assertEqual(self.e.sound_story("sc1")["elements"][0]["function"], "UNKNOWN")
        with self.assertRaises(uv.UnknownEntity):
            self.e.sound_link(s["sound_id"], "POV", "ent_000000000000", "e", prov())
        with self.assertRaises(em.EditorialMindError):
            self.e.sound_link(s["sound_id"], "MOOD", "x", "e", prov())
        self.e.sound_link(s["sound_id"], "POV", self.alex, "dir:1", prov())
        self.e.sound_link(s["sound_id"], "STORY_FUNCTION", "isolation", "dir:2", prov())
        st = self.e.sound_story("sc1")
        self.assertEqual(st["elements"][0]["function"], "LINKED"); self.assertEqual(len(st["elements"][0]["links"]), 2)
        self.assertEqual(st["elements"][0]["truth"], "CREATIVE_JUDGMENT")
        self.assertEqual(self.e.sound_story("sc3")["truth"], "UNKNOWN")


class MusicTests(_Base):
    def test_temp_is_not_cleared_and_temp_love_flagged(self):
        with self.assertRaises(em.EditorialMindError):
            self.e.cue("sc1", "tempA", ["MOOD"], "e", prov())
        with self.assertRaises(em.EditorialMindError):
            self.e.cue("sc1", "tempA", ["EMOTIONAL"], "e", prov(), clearance="LICENSED")
        c = self.e.cue("sc1", "tempA", ["EMOTIONAL", "TENSION"], "temp:1", prov(), clearance="TEMP", subjectivity=self.alex)
        r = self.e.music_report("sc1")
        self.assertEqual(r["cues"][0]["flags"], ["NOT_CLEARED"]); self.assertFalse(r["cues"][0]["usable_as_final"])
        self.e.approve_cue(c["cue_id"], "director", "screening:1", prov())
        self.e.approve_cue(c["cue_id"], "producer", "screening:2", prov())
        r = self.e.music_report("sc1")
        self.assertEqual(r["cues"][0]["flags"], ["TEMP_LOVE_BIAS_RISK", "NOT_CLEARED"])
        self.assertEqual(r["cues"][0]["clearance"], "TEMP")     # approvals never clear
        with self.assertRaises(em.SourceRequired):
            self.e.set_clearance(c["cue_id"], "CLEARED", "", prov())
        self.assertEqual(len(self.evs("CLEARANCE_EVIDENCE_REQUIRED")), 1)
        self.e.set_clearance(c["cue_id"], "CLEARED", "rights:license-77", prov())
        r = self.e.music_report("sc1")
        self.assertEqual(r["cues"][0]["flags"], []); self.assertTrue(r["cues"][0]["usable_as_final"])
        self.assertEqual(self.e.music_report("sc2")["truth"], "UNKNOWN")


class IsolationTests(_Base):
    def test_canon_untouched_and_restart(self):
        fp = own.fingerprint([self.u.store.base])
        asm = self.e.assemble("sc1", "v1", [self.a["shot_id"]], "cut:1", prov())
        self.e.transition("sc1", "sc2", "CUT", {"TIME": "next day"}, "edl:1", prov())
        c = self.e.cue("sc1", "t", ["THEME"], "temp:1", prov(), clearance="TEMP")
        self.e.option_space("sc1"); self.e.rhythm(); self.e.music_report()
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base]), "universe canon")
        audit2 = AuditLedger(self.audit.path)
        u = uv.Universe(self.root.path, "u1", audit2); k = kn.KnowledgeEngine(self.root.path, u, audit2)
        f = fm.FilmMind(self.root.path, u, k, audit2); cc = cm.CharacterMind(self.root.path, u, k, f, audit2)
        z = cz.WorldCausality(self.root.path, u, audit2, knowledge=k); s = sm.StagingMind(self.root.path, u, k, f, cc, z, audit2)
        m = cam.CameraMind(self.root.path, u, f, cc, s, audit2); e2 = em.EditorialMind(self.root.path, u, f, m, audit2)
        self.assertEqual(e2.option_space("sc1")["assemblies"][0]["assembly_id"], asm["assembly_id"])
        self.assertEqual(e2.music_report()["cues"][0]["cue_id"], c["cue_id"])
        self.assertEqual(audit2.verify_chain(), len(audit2.entries()))


if __name__ == "__main__":
    unittest.main()
