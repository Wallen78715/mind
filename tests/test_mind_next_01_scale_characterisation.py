"""MIND-NEXT-01 — §016 FEATURE-FILM SCALE, characterised.

SYNTHETIC. The generator below produces screenplay-SHAPED text from a seed so ingestion can be measured at scale. It is
not a screenplay, not creative material, and not evidence of anything about real screenplays (§005/§017). It exists to
attack one assumption created by REPAIR-02/03 and this programme: that their document-wide parser passes scale.

Measured on the 1-CPU sandbox (evidence/MIND-NEXT-01-SCALE-MEASUREMENT-*.json): ingestion time grows ~quadratically
in lines (exponent ~1.9-2.1 between 60/120/240 scenes). Profiling attributes >85% of it to character_mind.record_line
rewriting its whole JSON store once per dialogue line (durable write per record) — the persistence architecture the
Founder chose to keep (MU-FINAL handoff: "the ingest-persistence decision"). The parser passes total ~0.02s of ~18s.
Those two facts are pinned separately below so neither can drift silently.
"""
import os
import random
import tempfile
import time
import unittest
from unittest import mock

from mind_universe import ingest as ig
from mind_universe import ownership
from mind_universe.platform import MindPlatform

FIRST = ["MARA", "ELIAS", "NIA", "BEN", "SAM", "HALE", "VERA", "TOMAS", "IRIS", "JUNO",
         "KAI", "LENA", "OMAR", "PIA", "RUNE", "SOL", "TARA", "UMA", "VIK", "WREN"]
LAST = ["QUINN", "REED", "VALE", "FINCH", "CHEN", "OSEI", "STONE", "HART", "BLAKE", "CROSS",
        "DUNN", "EVANS", "FROST", "GALE", "HOLT", "IVES", "JONES", "KEEL", "LANE", "MOSS"]


def synthetic_feature(scenes, cast=40, seed=7):
    """SYNTHETIC. Every first name and every surname is shared by exactly two people in the cast (i and i+20), so
    every bare cue is ambiguous by construction — this deliberately stresses the conservative alias rule."""
    r = random.Random(seed)
    people = [(FIRST[i % 20] + " " + LAST[(i // 20 + i) % 20], FIRST[i % 20] if i % 3 else LAST[(i // 20 + i) % 20]) for i in range(cast)]
    out = ["Title: SYNTHETIC SCALE FIXTURE", "Author: generator", ""]
    for s in range(1, scenes + 1):
        out += ["%s. LOCATION %d - %s" % ("INT" if s % 2 else "EXT", s % 17, "DAY" if s % 3 else "NIGHT"), ""]
        if s <= cast:
            full = people[s - 1][0]
            out += [{0: "%s, %ds, a sailor, waits." % (full, 20 + s % 50), 1: "%s (%ds) leans on the rail." % (full, 20 + s % 50),
                     2: "%s -- a weathered clerk -- waits." % full, 3: "A tired sailor, %s, enters." % full}[s % 4], ""]
        if s % 9 == 0:
            out += ["A painted sign points toward the door:", "", "WELCOME TO LOCATION %d" % (s % 17), "SINCE 19%02d" % (s % 100), ""]
        if s % 11 == 0:
            out += ["Silence.", "", "THUD THUD", "THUD.", ""]
        for k in range(4):
            cue = people[r.randrange(0, min(s, cast))][1]
            out += [cue, "%s line %d in scene %d." % (["Yes", "No", "Go", "Wait"][k], k, s), ""]
    return "\n".join(out) + "\n"


def ingest(scenes):
    root = tempfile.mkdtemp(prefix="mu-scale-")
    P = MindPlatform(os.path.join(root, "rt"), "f")
    rep = P.ingest(synthetic_feature(scenes), fmt="fountain", name="synthetic.fountain")
    ents = [e for e in P.universe._load("entities").values() if e["kind"] == "CHARACTER" and not e["retired"]]
    return P, rep, ents


class ScaleCharacterisationTests(unittest.TestCase):

    def test_generator_is_deterministic_and_labelled_synthetic(self):
        self.assertEqual(synthetic_feature(30), synthetic_feature(30))
        self.assertIn("SYNTHETIC SCALE FIXTURE", synthetic_feature(5))

    def test_ingest_of_a_synthetic_feature_is_deterministic(self):
        _, _, a = ingest(60)
        _, _, b = ingest(60)
        self.assertEqual(sorted(e["display_name"] for e in a), sorted(e["display_name"] for e in b))
        self.assertEqual(sorted(tuple(sorted(e["aliases"])) for e in a), sorted(tuple(sorted(e["aliases"])) for e in b))

    def test_cast_is_safe_under_total_name_collision(self):
        # 40 introduced people, every first name and surname shared by two of them: the conservative rule must produce
        # zero false merges. Bare cues that cannot be resolved become their own entities — visible, never merged wrongly.
        _, rep, ents = ingest(60)
        full = [e for e in ents if " " in e["display_name"]]
        bare = [e for e in ents if " " not in e["display_name"]]
        self.assertEqual(len(full), 40)
        self.assertTrue(all(e["aliases"] == [] for e in full), "a full-name entity acquired an alias despite the collision")
        self.assertTrue(all(e["aliases"] == [] for e in bare))
        self.assertEqual(rep["name_aliases_applied"], [])
        self.assertEqual(rep["ambiguous_names"], [])   # the rule leaves them out of the map; nothing is silently picked

    def test_the_parser_passes_added_since_repair_02_scale_linearly(self):
        # parse_fountain alone (cue detection, display context, introductions, alias map, demotion — no persistence):
        # doubling the text must not much more than double the time. Generous bound for a 1-CPU sandbox.
        t60 = synthetic_feature(60); t240 = synthetic_feature(240)
        for _ in range(2):   # warm
            ig.parse_fountain(t60)
        a = time.perf_counter(); ig.parse_fountain(t60); a = time.perf_counter() - a
        b = time.perf_counter(); ig.parse_fountain(t240); b = time.perf_counter() - b
        ratio_text = len(t240) / len(t60)
        self.assertLess(b / max(a, 1e-6), ratio_text * 2.0, "parser passes are no longer ~linear: %.3fs -> %.3fs for x%.2f text" % (a, b, ratio_text))

    def test_persistence_writes_the_character_store_once_per_dialogue_line_RESIDUAL(self):
        """UPDATED DELIBERATELY by MIND-ULTRA-01 / S1 -- the recorded act this pin asked for. The persistence GRANULARITY
        is unchanged: every dialogue line is still one durable write. What changed is its size: inside an ingest the
        write is one fsync'd journal line (mind_universe/journal.py), not a rewrite of the whole store, so the quadratic
        cost this pin used to explain is gone (tests/test_mind_ultra_01_journaled_store.py). The pin therefore counts
        durable writes of BOTH kinds. Original wording: 'character_mind.record_line durably rewrites its whole store
        per line ... If this pin fires, the persistence granularity changed — make that a recorded act.'"""
        text = synthetic_feature(30)
        root = tempfile.mkdtemp(prefix="mu-scale-")
        P = MindPlatform(os.path.join(root, "rt"), "f")
        real = ownership.GovernedStore.write_json
        calls = {"n": 0}

        def counting(self_, *a, **k):
            calls["n"] += 1
            return real(self_, *a, **k)
        from mind_universe import journal
        real_append = journal._append

        def counting_append(*a, **k):
            calls["n"] += 1
            return real_append(*a, **k)
        with mock.patch.object(ownership.GovernedStore, "write_json", counting), mock.patch.object(journal, "_append", counting_append):
            rep = P.ingest(text, fmt="fountain", name="synthetic.fountain")
        self.assertGreaterEqual(calls["n"], rep["lines"], "fewer durable writes than dialogue lines: persistence granularity changed")


if __name__ == "__main__":
    unittest.main()
