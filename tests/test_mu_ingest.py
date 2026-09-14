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

    def test_document_identity_is_stable_and_version_is_the_hash(self):
        """MU-D17: identity = declared name; version = content hash; a new draft is the same document."""
        a, b = ig.source_of(SAMPLE, "The Harbour Key.fountain"), ig.source_of(SAMPLE + " ", "the-harbour-key.fountain")
        self.assertEqual(a["source_id"], "screenplay:the-harbour-key"); self.assertEqual(a["source_id"], b["source_id"])
        self.assertNotEqual(a["source_version"], b["source_version"])
        self.assertEqual(a["version12"], a["sha256"][:12])
        self.assertEqual(ig.source_of("x", "drafts/Untitled v3.TXT")["source_id"], "screenplay:untitled-v3")


REAL_WORLD = """Title: EDGE CASES
Author: Forge Test

# ACT ONE

= Alex arrives and the argument starts.

INT. HARBOUR OFFICE - NIGHT

/* This whole paragraph is boneyard and must never become action.
ALEX
I am not in the script. */

Rain against the glass. [[Director: consider a wider lens here.]] ALEX shakes out a coat.

!TAKE COVER

> THE END OF THE BEGINNING <

ALEX
I told you.
(MORE)

===

ALEX (CONT'D)
(quietly)
I told you twice.

SAM ^
~Row, row, row your boat.
And then she stops singing.

MIRA
Enough.

CUT TO:

EXT. HARBOUR - CONTINUOUS

Wind.
"""


class RealWorldElementsTests(unittest.TestCase):
    def test_non_story_elements_never_become_action(self):
        p = ig.parse_fountain(REAL_WORLD)
        self.assertEqual(p["title_page"]["title"], "EDGE CASES")
        self.assertEqual([x["kind"] for x in p["structure"]], ["SECTION", "SYNOPSIS"])
        self.assertEqual(p["structure"][0]["text"], "ACT ONE"); self.assertEqual(p["structure"][1]["after_scene"], 0)
        self.assertEqual(len(p["boneyard"]), 1); self.assertIn("not in the script", p["boneyard"][0]["text"])
        self.assertEqual(len(p["notes"]), 1); self.assertIn("wider lens", p["notes"][0]["text"])
        self.assertEqual(p["page_breaks"], [24])
        sc1 = p["scenes"][0]
        actions = [e for e in sc1["elements"] if e["kind"] == "ACTION"]
        texts = " ".join(a["text"] for a in actions)
        self.assertNotIn("boneyard", texts); self.assertNotIn("wider lens", texts); self.assertNotIn("THE END", texts)
        self.assertIn("Rain against the glass.", texts); self.assertIn("ALEX shakes out a coat.", texts)
        forced = [a for a in actions if a.get("forced")]
        self.assertEqual(forced[0]["text"], "TAKE COVER")
        self.assertEqual([e["text"] for e in sc1["elements"] if e["kind"] == "CENTERED"], ["THE END OF THE BEGINNING"])
        self.assertEqual(sc1["characters"], ["ALEX", "SAM", "MIRA"])       # the boneyard ALEX cue did not count
        cues = [e for e in sc1["elements"] if e["kind"] == "CUE"]
        self.assertEqual([c["character"] for c in cues], ["ALEX", "ALEX", "SAM", "MIRA"])
        self.assertEqual([b["kind"] for b in cues[0]["block"]], ["DIALOGUE", "CONTINUATION"])
        self.assertEqual((cues[1]["extension"], [b["kind"] for b in cues[1]["block"]]), ("CONT'D", ["PARENTHETICAL", "DIALOGUE"]))
        self.assertTrue(cues[2]["dual"]); self.assertFalse(cues[1]["dual"])
        self.assertEqual([b["kind"] for b in cues[2]["block"]], ["LYRIC", "DIALOGUE"])
        self.assertEqual(cues[2]["block"][0]["text"], "Row, row, row your boat.")
        self.assertEqual(p["transitions"][0]["text"], "CUT TO:")
        self.assertEqual(p["unparsed"], [])

    def test_line_numbers_survive_stripping(self):
        p = ig.parse_fountain(REAL_WORLD)
        self.assertEqual(p["scenes"][0]["source_line"], 8)
        self.assertEqual(p["notes"][0]["line"], 14); self.assertEqual(p["boneyard"][0]["line"], 10)

    def test_ingest_records_only_dialogue_as_lines(self):
        tmp = tempfile.mkdtemp(prefix="mu-ing2-")
        try:
            root = rr.IsolatedRuntimeRoot(os.path.join(tmp, "runtime"))
            audit = AuditLedger(os.path.join(root.subdir("_audit"), "audit.jsonl"))
            u = uv.Universe(root.path, "film1", audit); k = kn.KnowledgeEngine(root.path, u, audit)
            f = fm.FilmMind(root.path, u, k, audit); c = cm.CharacterMind(root.path, u, k, f, audit)
            rep = ig.FountainIngestor(u, f, c, audit).ingest(REAL_WORLD, name="edge.fountain")
            self.assertEqual(rep["lines"], 4)                                  # told you / told you twice / stops singing / Enough
            self.assertEqual(sorted(rep["characters_created"]), ["ALEX", "MIRA", "SAM"])
            texts = sorted(l["text"] for l in c._load("dialogue").values())
            self.assertNotIn("Row, row, row your boat.", texts)                # a lyric is not a spoken claim
            self.assertNotIn("(MORE)", texts)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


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
        rep = self.ing.ingest(SAMPLE, "harbour.fountain")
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
        self.assertTrue(all(l["evidence_ids"][0].startswith(rep["source"]["source_id"] + "@" + rep["source"]["version12"] + "#S") for l in lines))
        self.assertEqual(len(rep["unparsed"]), 1)
        # no telepathy, no invented time: the Mind cannot place knowledge and says so
        P = kn.KnowledgeEngine.proposition(alex, "has", "key")
        self.assertEqual(self.k.state_of(alex, P, 0)["state"], "DOES_NOT_KNOW")
        brief = xc.CrossChecks(self.u, self.k, self.f, self.c).audience_lead(alex, "S2")
        self.assertEqual(brief["truth"], "UNKNOWN")

    def test_same_version_is_idempotent_and_other_document_is_refused(self):
        rep = self.ing.ingest(SAMPLE, "harbour.fountain")
        rep2 = self.ing.ingest(SAMPLE, "harbour.fountain")
        self.assertTrue(rep2["already_ingested"]); self.assertEqual(rep2["existing_scenes"], ["S1", "S2", "S3"])
        self.assertEqual(len(self.f._load("scenes")), 3)
        with self.assertRaises(ig.IngestError):
            self.ing.ingest(SAMPLE, "another-film.fountain")          # a different document: not built, not guessed
        self.assertEqual(len(self.f._load("scenes")), 3)
        self.assertEqual(len([e for e in self.audit.entries() if e["event"] == "INGEST_REFUSED"]), 1)
        self.assertEqual(sum(1 for e in self.u._load("entities").values() if e["kind"] == "CHARACTER"), 3)

    def test_draft_supersession_retires_old_scenes_and_marks_derived_records_stale(self):
        meta = mm.MetaMind(self.root.path, self.u, self.audit)
        ing = ig.FountainIngestor(self.u, self.f, self.c, self.audit, meta=meta)
        rep1 = ing.ingest(SAMPLE, "harbour.fountain")
        pv = ep.make_provenance("director:notes-v1", "NOTES", "film1", "v1", "read")
        self.f.anchor_story_time("S1", 10.0, "notes:1", pv)
        alex = self.u.resolve_name("ALEX")["candidates"][0]
        old_line_ids = set(self.c._load("dialogue"))
        # draft 2: scene 1 line changed, the LATER scene removed, a new scene added at the end
        v2 = SAMPLE.replace("Where is it?", "Where did you put it?").replace(
            "INT. HARBOUR OFFICE - LATER\n\nThe desk lamp is off.\n\nALEX\nGive it back.\n\nTHUNDER\n",
            "EXT. CLIFF - DAWN\n\nGulls. Nothing else.\n\nMIRA\nIt's over.\n")
        rep2 = ing.ingest(v2, "harbour.fountain")
        sup = rep2["supersession"]
        self.assertEqual(sup["from_version"], rep1["source"]["source_version"]); self.assertEqual(sup["to_version"], rep2["source"]["source_version"])
        self.assertEqual(sup["retired_scenes"], ["S1", "S2", "S3"]); self.assertTrue(sup["staleness_recorded"])
        d = sup["diff"]
        self.assertEqual([x["heading"] for x in d["changed"]], ["INT. HARBOUR OFFICE - NIGHT"])
        self.assertEqual([x["heading"] for x in d["removed"]], ["INT. HARBOUR OFFICE - LATER"])
        self.assertEqual([x["heading"] for x in d["added"]], ["EXT. CLIFF - DAWN"]); self.assertEqual(d["unchanged"], 1)
        # live scenes are the new draft only; retired ones are kept under versioned keys
        live = self.f._load("scenes"); self.assertEqual(sorted(live), ["S1", "S2", "S3"])
        self.assertEqual(live["S3"]["heading"], "EXT. CLIFF - DAWN"); self.assertIsNone(live["S1"]["story_time"])
        allsc = self.f._load_all_scenes(); old_key = "S1@" + rep1["source"]["version12"]
        self.assertTrue(allsc[old_key]["retired"]); self.assertEqual(allsc[old_key]["story_time"], 10.0)
        self.assertEqual(allsc[old_key]["truth"], "STALE")
        with self.assertRaises(fm.FilmMindError):
            self.f.scene(old_key)
        # engines see only live scenes; old-draft lines are STALE and refused for publication
        cc = xc.CrossChecks(self.u, self.k, self.f, self.c)
        self.assertEqual([x["scene_ref"] for x in cc.information_load()["scenes"]], ["S1", "S2", "S3"])
        stale = meta.stale_records()
        self.assertGreaterEqual(stale["count"], len(old_line_ids))
        some_old = next(iter(old_line_ids))
        self.assertFalse(meta.publish_gate("dialogue_lines.json", some_old)["publishable"])
        new_line = [k for k in self.c._load("dialogue") if k not in old_line_ids][0]
        self.assertTrue(meta.publish_gate("dialogue_lines.json", new_line)["publishable"])
        self.assertEqual(ing.draft_history("screenplay:harbour")["current_version"], rep2["source"]["source_version"])
        self.assertEqual(len(ing.draft_history("screenplay:harbour")["history"]), 1)
        self.assertEqual(len([e for e in self.audit.entries() if e["event"] == "SCENES_RETIRED"]), 1)
        self.assertEqual(sum(1 for e in self.u._load("entities").values() if e["kind"] == "CHARACTER"), 3)   # resolved, not duplicated

    def test_supersession_without_meta_says_so(self):
        self.ing.ingest(SAMPLE, "harbour.fountain")
        rep2 = self.ing.ingest(SAMPLE.replace("Where is it?", "Where?"), "harbour.fountain")
        self.assertFalse(rep2["supersession"]["staleness_recorded"]); self.assertIn("advance_source", rep2["supersession"]["note"])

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
