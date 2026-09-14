"""Fountain ingestion battery — the first real source path (original sample text)."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from mind_universe import character_mind as cm, cross_checks as xc, epistemic as ep, film_mind as fm, ingest as ig
from mind_universe import knowledge as kn, meta_mind as mm, ownership as own, runtime_root as rr, universe as uv

SAMPLE = """Title: THE HARBOUR KEY
Author: Forge Test
Draft date: 2026-09-14

INT. HARBOUR OFFICE - NIGHT

Rain against the glass. ALEX MERCER (40s, soaked) shakes out a coat.

ALEX
Where is it?

SAM (O.S.)
Where you left it.

Sam steps out of the dark, a brass key in her hand.

ALEX
(quietly)
That isn't mine.

CUT TO:

EXT. HARBOUR - CONTINUOUS

Wind. The key catches the light.

MIRA
You two done?

SAM
Not even close.

INT. HARBOUR OFFICE - LATER

The desk lamp is off.

ALEX
Give it back.

THUNDER
"""


class ParserTests(unittest.TestCase):
    def test_conservative_parse(self):
        p = ig.parse_fountain(SAMPLE)
        self.assertEqual(p["title_page"]["title"], "THE HARBOUR KEY")
        self.assertEqual([s["heading"] for s in p["scenes"]], ["INT. HARBOUR OFFICE - NIGHT", "EXT. HARBOUR - CONTINUOUS", "INT. HARBOUR OFFICE - LATER"])
        self.assertEqual((p["scenes"][0]["location"], p["scenes"][0]["time_of_day"], p["scenes"][0]["int_ext"]), ("HARBOUR OFFICE", "NIGHT", "INT"))
        self.assertEqual(p["scenes"][0]["characters"], ["ALEX", "SAM"])
        cue = [e for e in p["scenes"][0]["elements"] if e["kind"] == "CUE"][1]
        self.assertEqual((cue["character"], cue["extension"]), ("SAM", "O.S."))
        third = [e for e in p["scenes"][0]["elements"] if e["kind"] == "CUE"][2]
        self.assertEqual([b["kind"] for b in third["block"]], ["PARENTHETICAL", "DIALOGUE"])
        self.assertEqual(p["transitions"][0]["text"], "CUT TO:")
        self.assertEqual(sorted(p["characters"]), ["ALEX", "MIRA", "SAM"])
        self.assertEqual(len(p["unparsed"]), 1)           # THUNDER: cue or shouted action? not guessed
        self.assertIn("not guessed", p["unparsed"][0]["reason"])

    def test_no_heading_no_guess_and_forced_heading(self):
        p = ig.parse_fountain("Some prose before anything.\n\n.THE VOID\n\nALEX\nHello.\n")
        self.assertEqual(p["unparsed"][0]["reason"], "text before the first scene heading")
        self.assertEqual((p["scenes"][0]["int_ext"], p["scenes"][0]["location"], p["scenes"][0]["time_of_day"]), ("FORCED", "THE VOID", None))
        self.assertEqual(p["scenes"][0]["characters"], ["ALEX"])

    def test_source_identity_is_the_content_hash(self):
        a, b = ig.source_of(SAMPLE), ig.source_of(SAMPLE + " ")
        self.assertNotEqual(a["source_version"], b["source_version"])
        self.assertEqual(a["source_id"], "fountain:" + a["sha256"][:12])


class IngestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-ing-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        self.u = uv.Universe(self.root.path, "film1", self.audit)
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.f = fm.FilmMind(self.root.path, self.u, self.k, self.audit)
        self.c = cm.CharacterMind(self.root.path, self.u, self.k, self.f, self.audit)
        self.ing = ig.FountainIngestor(self.u, self.f, self.c, self.audit)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_ingest_registers_screen_order_with_unknown_story_time(self):
        rep = self.ing.ingest(SAMPLE, name="harbour.fountain")
        self.assertEqual((rep["scenes"], rep["lines"], rep["truth"], rep["promoted"]), (3, 6, "OBSERVATION", []))
        self.assertEqual(sorted(rep["characters_created"]), ["ALEX", "MIRA", "SAM"])
        self.assertEqual(rep["locations_created"], ["HARBOUR OFFICE", "HARBOUR"])
        for ref, order in (("S1", 1), ("S2", 2), ("S3", 3)):
            sc = self.f.scene(ref)
            self.assertEqual((sc["screen_order"], sc["story_time"]), (order, None))
            self.assertEqual(sc["provenance"]["source_version"], rep["source"]["sha256"])
        alex = self.u.resolve_name("ALEX")["candidates"][0]
        lines = [l for l in self.c._load("dialogue").values() if l["character"] == alex]
        self.assertEqual(len(lines), 3)
        self.assertTrue(all(l["evidence_ids"][0].startswith(rep["source"]["source_id"] + "#S") for l in lines))
        self.assertEqual(len(rep["unparsed"]), 1)
        # no telepathy, no invented time: the Mind cannot place knowledge and says so
        P = kn.KnowledgeEngine.proposition(alex, "has", "key")
        self.assertEqual(self.k.state_of(alex, P, 0)["state"], "DOES_NOT_KNOW")
        brief = xc.CrossChecks(self.u, self.k, self.f, self.c).audience_lead(alex, "S2")
        self.assertEqual(brief["truth"], "UNKNOWN")

    def test_same_version_is_idempotent_and_new_draft_is_refused_not_guessed(self):
        rep = self.ing.ingest(SAMPLE)
        rep2 = self.ing.ingest(SAMPLE)
        self.assertTrue(rep2["already_ingested"]); self.assertEqual(rep2["existing_scenes"], ["S1", "S2", "S3"])
        self.assertEqual(len(self.f._load("scenes")), 3)
        with self.assertRaises(ig.IngestError):
            self.ing.ingest(SAMPLE + "\nALEX\nOne more line.\n")
        self.assertEqual(len(self.f._load("scenes")), 3)
        self.assertEqual(len([e for e in self.audit.entries() if e["event"] == "INGEST_REFUSED"]), 1)
        self.assertEqual(sum(1 for e in self.u._load("entities").values() if e["kind"] == "CHARACTER"), 3)

    def test_entities_resolved_across_universe_bible(self):
        self.u.create_entity("CHARACTER", "Alex Mercer", ep.make_provenance("bible:v1", "BIBLE", "film1", "v1", "read"), aliases=("ALEX",))
        rep = self.ing.ingest(SAMPLE)
        self.assertEqual(rep["characters_resolved"], ["ALEX"]); self.assertEqual(sorted(rep["characters_created"]), ["MIRA", "SAM"])

    def test_ambiguous_name_never_silently_resolved(self):
        self.u.create_entity("CHARACTER", "Sam", ep.make_provenance("bible:v1", "BIBLE", "film1", "v1", "read"), aliases=("SAM",))
        self.u.create_entity("CHARACTER", "Samantha", ep.make_provenance("bible:v1", "BIBLE", "film1", "v1", "read"), aliases=("SAM",))
        rep = self.ing.ingest(SAMPLE)
        self.assertEqual(rep["ambiguous_names"][0]["name"], "SAM")
        self.assertEqual(len(rep["ambiguous_names"][0]["candidates"]), 2)
        self.assertNotIn("SAM", rep["characters_created"])
        sam_lines = [l for l in self.c._load("dialogue").values() if l["text"] == "Where you left it."]
        self.assertEqual(sam_lines, [])                   # not attributed to a guess

    def test_source_change_makes_everything_stale(self):
        rep = self.ing.ingest(SAMPLE)
        meta = mm.MetaMind(self.root.path, self.u, self.audit)
        self.assertEqual(meta.stale_records()["count"], 0)
        meta.advance_source(rep["source"]["source_id"], "different", "delivery:v2")
        self.assertGreaterEqual(meta.stale_records()["count"], 9)   # 3 scenes + 6 lines (+ entities are UNIVERSE)

    def test_story_time_anchors_need_evidence_and_never_overwrite(self):
        rep = self.ing.ingest(SAMPLE)
        alex = self.u.resolve_name("ALEX")["candidates"][0]
        pv = ep.make_provenance("director:notes-v1", "NOTES", "film1", "v1", "read")
        with self.assertRaises(fm.EvidenceRequired):
            self.f.anchor_story_time("S1", 10.0, "", pv)
        with self.assertRaises(fm.FilmMindError):
            self.f.anchor_story_time("S1", "night", "notes:1", pv)
        self.f.anchor_story_time("S1", 10.0, "notes:1", pv)
        self.f.anchor_story_time("S2", 11.0, "notes:1", pv)
        with self.assertRaises(fm.FilmMindError):
            self.f.anchor_story_time("S1", 99.0, "notes:2", pv)              # overwrite refused
        self.assertEqual(self.f.scene("S1")["story_time"], 10.0)
        self.f.anchor_story_time("S1", 9.0, "notes:2", pv, supersede=True, reason="revised timeline")
        self.assertEqual([h["to"] for h in self.f.scene("S1")["story_time_history"]], [10.0, 9.0])
        # now the story clock exists for S1/S2: knowledge can be placed, S3 stays UNKNOWN
        P = kn.KnowledgeEngine.proposition(alex, "has", "key")
        self.f.audience_learns(P, "S1", pv)
        cc = xc.CrossChecks(self.u, self.k, self.f, self.c)
        self.assertEqual(cc.audience_lead(alex, "S2")["truth"], "DERIVED_VIEW")
        self.assertEqual(cc.audience_lead(alex, "S3")["truth"], "UNKNOWN")
        self.assertEqual(len([e for e in self.audit.entries() if e["event"] == "STORY_TIME_ANCHORED"]), 3)

    def test_heading_clock_consistency_x2(self):
        self.ing.ingest(SAMPLE)
        pv = ep.make_provenance("director:notes-v1", "NOTES", "film1", "v1", "read")
        cc = xc.CrossChecks(self.u, self.k, self.f, self.c)
        r = cc.heading_clock_consistency()
        self.assertEqual(r["truth"], "DERIVED_VIEW")
        self.assertEqual([x["status"] for x in r["checked"]], ["UNKNOWN", "UNKNOWN"])   # S2 CONTINUOUS, S3 LATER; nothing anchored
        self.f.anchor_story_time("S1", 10.0, "notes:1", pv)
        self.f.anchor_story_time("S2", 10.0, "notes:1", pv)
        self.f.anchor_story_time("S3", 8.0, "notes:1", pv)                  # LATER anchored earlier: contradiction
        r = cc.heading_clock_consistency()
        self.assertEqual([x["status"] for x in r["checked"]], ["CONSISTENT", "CONTRADICTION"])
        self.assertEqual(r["findings"][0]["kind"], "HEADING_VS_ANCHOR"); self.assertFalse(r["findings"][0]["repaired"])
        self.assertIn("notes:1", r["findings"][0]["evidence"])
        self.assertEqual(self.f.scene("S3")["story_time"], 8.0)              # nothing repaired

    def test_canon_untouched_by_ingestion_except_entities_and_audited(self):
        before = set(self.u._load("entities"))
        fp = own.fingerprint([os.path.join(self.u.store.base, "facts.json")])
        self.ing.ingest(SAMPLE)
        own.assert_unchanged(fp, own.fingerprint([os.path.join(self.u.store.base, "facts.json")]), "facts")
        self.assertEqual(len(set(self.u._load("entities")) - before), 5)   # 3 characters + 2 locations, all OBSERVATION provenance
        self.assertEqual([e for e in self.audit.entries() if e["event"] == "SOURCE_INGESTED"][0]["scenes"], 3)
        self.assertEqual(self.audit.verify_chain(), len(self.audit.entries()))


if __name__ == "__main__":
    unittest.main()
