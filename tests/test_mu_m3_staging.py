"""M3 — Staging battery: space, blocking, screen geography, beats, performance brief."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import AuthorityModel
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro
from mind_universe import causality as cz
from mind_universe import character_mind as cm
from mind_universe import epistemic as ep
from mind_universe import film_mind as fm
from mind_universe import knowledge as kn
from mind_universe import ownership as own
from mind_universe import runtime_root as rr
from mind_universe import staging_mind as sm
from mind_universe import universe as uv


def prov(uid="u1", src="script:v1"):
    return ep.make_provenance(src, "SCRIPT", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-m3-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        self.authority = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
        self.u = uv.Universe(self.root.path, "u1", self.audit, authority_reader=ro.AuthorityReadAdapter(self.authority, "u1"))
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.z = cz.WorldCausality(self.root.path, self.u, self.audit, knowledge=self.k)
        self.s = sm.StagingMind(self.root.path, self.u, self.k, self.f, self.c, self.z, self.audit)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.sam = self.u.create_entity("CHARACTER", "Sam", prov())["entity_id"]
        self.house = self.u.create_entity("BUILDING", "House", prov())["entity_id"]
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=10)
        self.u.assert_fact(self.alex, "injury", "broken arm", prov(), valid_from=12)
        self.p = kn.KnowledgeEngine.proposition(self.key, "location", "harbour")
        self.f.register_scene("sc1", 1, 5.0, prov(), characters=[self.alex, self.sam])
        self.f.register_scene("sc2", 2, 15.0, prov(), characters=[self.alex, self.sam])
        self.f.register_scene("sc3", 3, None, prov(), characters=[self.alex])
        for zone in ("kitchen", "hall", "attic"):
            self.s.define_zone(self.house, zone, "plan:p1", prov())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def evs(self, event):
        return [e for e in self.audit.entries() if e["event"] == event]


class SpaceTests(_Base):
    def test_unknown_geometry_stays_unknown(self):
        d = self.s.distance("%s/kitchen" % self.house, "%s/attic" % self.house)
        self.assertEqual((d["distance"], d["truth"]), (None, "UNKNOWN"))
        with self.assertRaises(sm.SourceRequired):
            self.s.set_distance("%s/kitchen" % self.house, "%s/hall" % self.house, 4, "m", "", prov())
        with self.assertRaises(sm.StagingError):
            self.s.set_distance("%s/kitchen" % self.house, "%s/hall" % self.house, -1, "m", "e", prov())
        self.s.set_distance("%s/kitchen" % self.house, "%s/hall" % self.house, 4, "m", "plan:p2", prov())
        self.assertEqual(self.s.distance("%s/hall" % self.house, "%s/kitchen" % self.house)["distance"], 4.0)
        sp = self.s.space(self.house)
        self.assertEqual(sorted(sp["zones"]), ["attic", "hall", "kitchen"])
        self.assertEqual(sp["relations"]["VISIBLE_FROM"], [])
        with self.assertRaises(sm.StagingError):
            self.s.define_zone(self.key, "inside", "e", prov())
        with self.assertRaises(sm.SourceRequired):
            self.s.define_zone(self.house, "cellar", "", prov())

    def test_space_reads_u3_relations(self):
        garden = self.u.create_entity("LOCATION", "Garden", prov())["entity_id"]
        self.u.relate(self.house, garden, "ADJACENT_TO", prov())
        self.assertEqual(len(self.s.space(self.house)["relations"]["ADJACENT_TO"]), 1)
        self.assertEqual(self.s.space(garden)["truth"], "OBSERVATION")


class BlockingTests(_Base):
    def test_positions_moves_need_sources_and_known_zones(self):
        with self.assertRaises(sm.SourceRequired):
            self.s.place(self.alex, "sc1", self.house, "kitchen", "", prov())
        with self.assertRaises(sm.StagingError):
            self.s.place(self.alex, "sc1", self.house, "garage", "e", prov())
        with self.assertRaises(sm.StagingError):
            self.s.move(self.alex, "sc1", self.house, "kitchen", "hall", "e", prov(), screen_direction="SIDEWAYS")
        self.assertEqual(self.s.blocking("sc1")["truth"], "UNKNOWN")
        self.s.place(self.alex, "sc1", self.house, "kitchen", "e1", prov())
        self.s.move(self.sam, "sc1", self.house, sm.OFF, "hall", "e2", prov(), beat=1, screen_direction="LEFT")
        self.s.move(self.alex, "sc1", self.house, "kitchen", sm.OFF, "e3", prov(), beat=2)
        b = self.s.blocking("sc1")
        self.assertEqual([m["kind"] for m in b["moves"]], ["ENTRANCE", "EXIT"])
        self.assertEqual(b["entrances"][0]["character"], self.sam); self.assertEqual(b["exits"][0]["character"], self.alex)

    def test_visibility_only_from_evidence(self):
        self.assertEqual(self.s.can_see(self.alex, self.sam, "sc1")["truth"], "UNKNOWN")
        self.s.place(self.alex, "sc1", self.house, "kitchen", "e1", prov())
        self.s.place(self.sam, "sc1", self.house, "attic", "e2", prov())
        v = self.s.can_see(self.alex, self.sam, "sc1")
        self.assertEqual((v["visible"], v["truth"]), (None, "UNKNOWN"))
        self.s.place(self.sam, "sc1", self.house, "kitchen", "e3", prov(), beat=2)
        self.assertEqual(self.s.can_see(self.alex, self.sam, "sc1", beat=1)["visible"], None)
        self.assertEqual(self.s.can_see(self.alex, self.sam, "sc1", beat=2)["visible"], True)
        self.s.place(self.sam, "sc1", self.house, sm.OFF, "e4", prov(), beat=3)
        self.assertEqual(self.s.can_see(self.alex, self.sam, "sc1")["visible"], False)


class ScreenGeographyTests(_Base):
    def test_break_vs_unknown_vs_ok_never_repaired(self):
        self.s.move(self.alex, "sc1", self.house, "kitchen", sm.OFF, "e1", prov())
        self.s.move(self.alex, "sc2", self.house, sm.OFF, "attic", "e2", prov())
        r = self.s.geography_continuity()
        self.assertEqual([f["kind"] for f in r["findings"]], ["SCREEN_GEOGRAPHY_UNKNOWN"])
        self.s.connect_zones(self.house, "kitchen", "attic", False, "plan:p3", prov())
        r = self.s.geography_continuity()
        self.assertEqual(r["findings"][0]["kind"], "SCREEN_GEOGRAPHY_BREAK")
        self.assertEqual(r["findings"][0]["evidence"], ["e1", "e2"]); self.assertFalse(r["findings"][0]["repaired"])
        self.assertEqual(self.s.blocking("sc2")["entrances"][0]["to"], "attic")  # untouched
        self.s.connect_zones(self.house, "kitchen", "attic", True, "plan:p4", prov())
        self.assertEqual(self.s.geography_continuity()["count"], 0)
        with self.assertRaises(sm.SourceRequired):
            self.s.connect_zones(self.house, "kitchen", "hall", True, "", prov())

    def test_same_zone_is_continuous(self):
        self.s.move(self.alex, "sc1", self.house, "hall", sm.OFF, "e1", prov())
        self.s.move(self.alex, "sc2", self.house, sm.OFF, "hall", "e2", prov())
        self.assertEqual(self.s.geography_continuity()["count"], 0)


class BeatTests(_Base):
    def test_beats_never_forced(self):
        b = self.s.beats("sc1")
        self.assertEqual((b["beats"], b["segmented"], b["truth"]), ([], False, "UNKNOWN"))
        with self.assertRaises(sm.SourceRequired):
            self.s.beat("sc1", 1, "Alex hesitates", [self.alex], "", prov())
        self.s.beat("sc1", 2, "Sam enters", [self.sam], "e2", prov())
        self.s.beat("sc1", 1, "Alex hesitates", [self.alex], "e1", prov())
        self.assertEqual([x["index"] for x in self.s.beats("sc1")["beats"]], [1, 2])


class PerformanceBriefTests(_Base):
    def test_brief_is_proposal_and_reads_u2_without_telepathy(self):
        self.c.observe(self.alex, "sc1", "GOAL", "escape", "e1", prov())
        self.c.emotional_state(self.alex, "sc2", "fear", "HIGH", "storm", "e2", prov())
        self.c.observe_relationship(self.alex, self.sam, "sc1", "TRUST", "DOWN", "e3", prov())
        l = self.c.record_line(self.alex, "sc2", "I'm fine.", "e4", prov())
        self.c.assert_subtext(l["line_id"], "terrified", "BEHAVIOR", "e5", prov())
        self.s.place(self.alex, "sc2", self.house, "kitchen", "e6", prov())
        fp = own.fingerprint([self.u.store.base])
        b = self.s.performance_brief(self.alex, "sc2", propositions=[self.p], actions=["runs"])
        self.assertEqual(b["truth"], "PROPOSAL")
        self.assertEqual(b["objective"]["value"], "escape")
        self.assertEqual(b["knowledge"][self.k._pkey(self.p)], "DOES_NOT_KNOW")   # no telepathy
        self.assertEqual(b["physical"]["facts"][0]["value"], "broken arm")
        self.assertEqual(b["emotion"]["state"], "fear")
        self.assertEqual(b["relationships"][self.sam]["TRUST"][0]["direction"], "DOWN")
        self.assertEqual(b["subtext"][0]["truth"], "CREATIVE_JUDGMENT")
        self.assertEqual(b["blocking"]["positions"][0]["zone"], "kitchen")
        self.assertEqual(b["camera"]["truth"], "UNKNOWN")
        self.assertEqual(b["motives"]["runs"]["class"], "UNKNOWN")
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base]), "universe canon")
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 12, "s", prov())
        self.assertEqual(self.s.performance_brief(self.alex, "sc2", propositions=[self.p])["knowledge"][self.k._pkey(self.p)], "KNOWS")

    def test_brief_degrades_without_story_time(self):
        b = self.s.performance_brief(self.alex, "sc3", propositions=[self.p])
        self.assertEqual(b["knowledge"]["truth"], "UNKNOWN"); self.assertEqual(b["physical"]["truth"], "UNKNOWN")
        self.assertEqual(b["objective"]["truth"], "UNKNOWN"); self.assertEqual(b["emotion"]["truth"], "UNKNOWN")


class IsolationTests(_Base):
    def test_cross_universe_and_restart(self):
        u2 = uv.Universe(self.root.path, "u2", self.audit)
        bob = u2.create_entity("CHARACTER", "Bob", prov("u2"))["entity_id"]
        with self.assertRaises(uv.UnknownEntity):
            self.s.place(bob, "sc1", self.house, "kitchen", "e", prov())
        self.s.place(self.alex, "sc1", self.house, "kitchen", "e1", prov())
        self.s.beat("sc1", 1, "x", [self.alex], "e2", prov())
        audit2 = AuditLedger(self.audit.path)
        u = uv.Universe(self.root.path, "u1", audit2); k = kn.KnowledgeEngine(self.root.path, u, audit2)
        f = fm.FilmMind(self.root.path, u, k, audit2); c = cm.CharacterMind(self.root.path, u, k, f, audit2)
        z = cz.WorldCausality(self.root.path, u, audit2, knowledge=k)
        s2 = sm.StagingMind(self.root.path, u, k, f, c, z, audit2)
        self.assertEqual(s2.blocking("sc1")["positions"][0]["zone"], "kitchen")
        self.assertEqual(s2.beats("sc1")["segmented"], True)
        self.assertEqual(audit2.verify_chain(), len(audit2.entries()))


if __name__ == "__main__":
    unittest.main()
