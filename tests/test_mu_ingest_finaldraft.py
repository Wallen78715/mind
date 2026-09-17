"""Final Draft (FDX) ingestion battery — a second real screenplay format, sharing the one-screenplay-per-universe
invariant with Fountain; XML parsed defensively (DTD/entities/external refs forbidden); nothing guessed."""
import os
import shutil
import tempfile
import unittest

from mind_universe import ingest_finaldraft as fd
from mind_universe import ownership as own
from mind_universe.platform import MindPlatform

FDX = """<?xml version="1.0" encoding="UTF-8"?>
<FinalDraft DocumentType="Script" Version="1">
<Content>
<Paragraph Type="Scene Heading"><Text>INT. HARBOUR OFFICE - NIGHT</Text></Paragraph>
<Paragraph Type="Action"><Text>ALEX searches the drawer.</Text></Paragraph>
<Paragraph Type="Character"><Text>ALEX</Text></Paragraph>
<Paragraph Type="Dialogue"><Text>Where </Text><Text>is it?</Text></Paragraph>
<Paragraph Type="Character"><Text>SAM (O.S.)</Text></Paragraph>
<Paragraph Type="Dialogue"><Text>Where you left it.</Text></Paragraph>
<Paragraph Type="Scene Heading"><Text>EXT. HARBOUR - CONTINUOUS</Text></Paragraph>
<Paragraph Type="Character"><Text>MIRA</Text></Paragraph>
<Paragraph Type="Dialogue"><Text>You two done?</Text></Paragraph>
</Content>
</FinalDraft>
"""


class FinalDraftIngestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-fdx-")
        self.P = MindPlatform(os.path.join(self.tmp, "runtime"), "film1")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_builtin_ingestor_and_full_pipeline(self):
        self.assertIn("finaldraft", self.P.doctor()["ingestors"])
        rep = self.P.ingest(FDX, fmt="finaldraft", name="harbour.fdx")
        self.assertEqual((rep["scenes"], rep["lines"], rep["unparsed"], rep["promoted"], rep["truth"]), (2, 3, [], [], "OBSERVATION"))
        self.assertIn("supersession", rep)       # MU-DRAFT-01 Step 4: supersession is now built, at Fountain parity
        self.assertIsNone(rep["supersession"])   # ...and is None for a FIRST draft
        scenes = self.P.report("scenes")["scenes"]
        self.assertEqual([s["story_time"] for s in scenes], [None, None])                # UNKNOWN, exactly like Fountain
        self.assertEqual(scenes[0]["heading"], "INT. HARBOUR OFFICE - NIGHT")
        self.assertEqual(len(scenes[0]["characters"]), 2); self.assertEqual(len(scenes[1]["characters"]), 1)
        alex = self.P.universe.resolve_name("ALEX")["candidates"][0]
        sam = self.P.universe.resolve_name("SAM")["candidates"][0]                       # extension (O.S.) stripped from the name
        self.assertNotEqual(alex, sam)
        lines = list(self.P.character._load("dialogue").values())
        self.assertEqual({l["text"] for l in lines}, {"Where is it?", "Where you left it.", "You two done?"})   # split <Text> runs joined
        ev = lines[0]["evidence_ids"][0]
        self.assertEqual(self.P.resolve_evidence(ev)["status"], "RESOLVED")
        self.assertEqual(self.P.report("evidence-audit")["count"], 0)
        self.assertEqual(self.P.report("epistemic-audit")["count"], 0)

    def test_reingest_identical_bytes_is_a_noop_not_a_second_document(self):
        self.P.ingest(FDX, fmt="finaldraft", name="harbour.fdx")
        rep2 = self.P.ingest(FDX, fmt="finaldraft", name="harbour.fdx")
        self.assertTrue(rep2["already_ingested"]); self.assertEqual(rep2["scenes"], 0)

    def test_changed_version_of_same_document_supersedes_safely(self):
        """MU-DRAFT-01 Step 4. A changed version of the SAME document now supersedes instead of being refused.
        The safety property is NOT that it is refused — it is that superseding is EXPLICIT: old scenes are
        retired, a supersession record is produced, and the change is never silently merged."""
        P = self.P
        P.ingest(FDX, fmt="finaldraft", name="harbour.fdx")
        before = len(P.report("scenes")["scenes"])
        changed = FDX.replace("Where you left it.", "Where you left it, obviously.")
        self.assertNotEqual(changed, FDX, "fixture did not actually change")
        rep = P.ingest(changed, fmt="finaldraft", name="harbour.fdx")
        sup = rep["supersession"]
        self.assertIsNotNone(sup, "a changed Final Draft version did not produce a supersession record")
        self.assertNotEqual(sup["from_version"], sup["to_version"])
        self.assertTrue(sup["retired_scenes"], "superseded scenes were not retired — the change was merged silently")
        self.assertTrue(sup["staleness_recorded"], "the Meta-Mind source version was not advanced; derived "
                                                   "records from the old draft would not read STALE")
        self.assertEqual(len(P.report("scenes")["scenes"]), before, "live scene count changed unexpectedly")

    def test_a_different_document_is_still_refused(self):
        """Supersession must NOT have weakened the one-document invariant."""
        P = self.P
        P.ingest(FDX, fmt="finaldraft", name="harbour.fdx")
        with self.assertRaises(Exception):
            P.ingest(FDX, fmt="finaldraft", name="a-different-movie.fdx")

    def test_cross_format_sharing_one_screenplay_per_universe(self):
        self.P.ingest("INT. X - DAY\n\nALEX\nHi.\n", name="a.fountain")   # Fountain first
        with self.assertRaises(fd.FinalDraftIngestError) as ctx:
            self.P.ingest(FDX, fmt="finaldraft", name="b.fdx")
        self.assertIn("already ingested", str(ctx.exception))
        P2 = MindPlatform(os.path.join(self.tmp, "runtime2"), "film2")
        P2.ingest(FDX, fmt="finaldraft", name="b.fdx")                    # Final Draft first, then Fountain refused
        with self.assertRaises(ig_import_error()):
            P2.ingest("INT. X - DAY\n\nALEX\nHi.\n", name="a.fountain")

    def test_hostile_and_malformed_xml_refused_never_partially_ingested(self):
        cases = {
            "not well-formed": "not xml at all",
            "unclosed tag": '<FinalDraft><Content><Paragraph Type="Scene Heading"><Text>X</Text></Paragraph></Content>',
            "wrong root": "<Root/>",
            "xxe attempt": '<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><FinalDraft><Content/></FinalDraft>',
            "entity expansion": '<!DOCTYPE foo [<!ENTITY a "AAAA"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]><FinalDraft><Content/></FinalDraft>',
            "external dtd": '<!DOCTYPE foo SYSTEM "http://example.com/evil.dtd"><FinalDraft><Content/></FinalDraft>',
        }
        for label, xml in cases.items():
            P = MindPlatform(os.path.join(self.tmp, "run-" + label.replace(" ", "-")), "film1")
            with self.assertRaises(fd.FinalDraftIngestError, msg=label):
                P.ingest(xml, fmt="finaldraft", name="x.fdx")
            self.assertEqual(P.report("scenes")["scenes"], [], label)     # nothing partially landed

    def test_oversized_and_non_str_bytes_refused(self):
        with self.assertRaises(fd.FinalDraftIngestError):
            self.P.ingest(12345, fmt="finaldraft")
        with self.assertRaises(fd.FinalDraftIngestError):
            self.P.ingest("x" * (fd.MAX_SOURCE_BYTES + 1), fmt="finaldraft")

    def test_character_cue_never_guessed_from_lowercase_or_malformed(self):
        bad = FDX.replace('<Text>MIRA</Text>', '<Text>mira, quietly</Text>')
        rep = self.P.ingest(bad, fmt="finaldraft", name="c.fdx")
        self.assertTrue(any("not guessed" in u["reason"] for u in rep["unparsed"]))
        self.assertEqual(rep["lines"], 2)                                 # MIRA's line is dropped, not attributed to a guess

    def test_empty_document_ingests_cleanly_with_zero_scenes(self):
        rep = self.P.ingest("<FinalDraft><Content></Content></FinalDraft>", fmt="finaldraft", name="empty.fdx")
        self.assertEqual((rep["scenes"], rep["lines"]), (0, 0))

    def test_canon_and_captain_untouched(self):
        cap = os.path.join(self.P.root.path, "captain")
        fp_cap, fp_canon = own.fingerprint([cap]), own.fingerprint([self.P.universe.store.base])
        self.P.ingest(FDX, fmt="finaldraft", name="harbour.fdx")
        own.assert_unchanged(fp_cap, own.fingerprint([cap]), "captain namespace")
        diff = own.diff_fingerprint(fp_canon, own.fingerprint([self.P.universe.store.base]))
        self.assertEqual(sorted(os.path.basename(p) for p in diff["changed"] + diff["added"]), ["entities.json"])


def ig_import_error():
    from mind_universe.ingest import IngestError
    return IngestError


if __name__ == "__main__":
    unittest.main()
