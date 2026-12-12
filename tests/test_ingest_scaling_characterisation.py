"""MU-INGEST-CHARACTERISATION — pin the measured ingest scaling and its cause.

SUPERSEDED IN PART by MIND-ULTRA-01 / S1 (branch mind-ultra-01): platform ingest is now a bulk session whose
per-record writes are durable journal appends, so dialogue and scene records no longer rewrite their documents and
ingest is no longer quadratic in them (tests/test_mind_ultra_01_journaled_store.py). The text below is kept as the
historical finding. What these tests still pin today: the durability property of whole-document writes, and that
creating a NEW entity (one per new location or character) is still one whole-document write -- an open limit.

A confirmed finding (MU-ADVERSARIAL-PASS 2): ingest is O(n^2) in scene count. Measured:
    100 scenes 0.64s | 200 2.16s | 400 7.82s | 800 29.29s   (ratio ~3.7x per doubling; linear would be 2.0x)

ROOT CAUSE (profiled): `OwnedStore.write_json` re-serialises the WHOLE store on every record. A 300-scene
ingest performs 1,204 whole-store writes, and 19.4s of 21.2s is inside json.dump.

WHY IT IS NOT SIMPLY "FIXED" HERE: that per-record write is a deliberate safety property —
    "Durable atomic write: temp file, fsync(file), rename, fsync(directory). A crash at any point leaves
     either the old document or the new one — never a partial one (TEFLON: nothing half-written sticks)."
plus per-namespace locking so concurrent updates are not lost. Both are guarded by existing hardening
mutants. Batching or buffering writes would trade that guarantee for speed, so it requires an explicit
decision, not a unilateral optimisation (STOP -> REPORT -> PROPOSE).

PRACTICAL IMPACT (honest): a typical feature screenplay is ~100-200 scenes => ~0.6-2.2s, which is fine. Only
long/episodic projects (400+ scenes) become slow. No real use is blocked.

These tests are DETERMINISTIC (they count writes, not wall-clock) so they are not flaky. They exist so the
behaviour is visible and cannot silently get worse; if a future authorised pass changes the persistence
design, these tests should be updated deliberately as part of that decision.
"""
import os
import tempfile
import unittest

from mind_universe import ownership
from mind_universe.platform import MindPlatform


def _screenplay(n):
    return "".join("INT. LOC%d - DAY\n\nALEX\nHi.\n\n" % i for i in range(n))


class IngestScalingCharacterisationTests(unittest.TestCase):
    def _count_whole_store_writes(self, n_scenes):
        calls = {"n": 0}
        original = ownership.GovernedStore.write_json

        def counting(self, name, data):
            calls["n"] += 1
            return original(self, name, data)

        ownership.GovernedStore.write_json = counting
        try:
            P = MindPlatform(tempfile.mkdtemp(), "charac-%d" % n_scenes)
            P.ingest(_screenplay(n_scenes), name="c.fountain")
        finally:
            ownership.GovernedStore.write_json = original
        return calls["n"]

    def test_whole_store_writes_grow_with_scene_count(self):
        """Each record triggers a full-store rewrite, so write COUNT grows ~linearly with scenes — and since
        each write is O(store size), total work is quadratic. This pins the documented cause."""
        w20 = self._count_whole_store_writes(20)
        w40 = self._count_whole_store_writes(40)
        self.assertGreater(w20, 20, "expected at least one whole-store write per scene")
        ratio = w40 / float(w20)
        # doubling the scenes should roughly double the number of whole-store writes
        self.assertGreater(ratio, 1.6, "write count did not grow with input (unexpected — update this test "
                                       "deliberately if the persistence design changed)")
        self.assertLess(ratio, 2.6, "write count grew faster than linearly — a regression worth investigating")

    def test_durability_property_is_still_in_place(self):
        """The reason the cost exists. If this ever stops being true, the tradeoff has been changed and the
        scaling characterisation above must be re-decided, not silently kept."""
        import inspect
        src = inspect.getsource(ownership.GovernedStore.write_json)
        self.assertIn("os.replace", src)      # atomic rename
        self.assertIn("fsync", src)           # durable
        self.assertIn(".tmp", src)            # temp-file write, never in place

    def test_realistic_feature_length_ingest_is_usable(self):
        """A typical feature (~120 scenes) must remain practical. Generous bound: this is a regression guard
        against something far worse, not a performance claim."""
        import time
        P = MindPlatform(tempfile.mkdtemp(), "charac-feature")
        t0 = time.perf_counter()
        P.ingest(_screenplay(120), name="f.fountain")
        dt = time.perf_counter() - t0
        self.assertLess(dt, 60.0, "a 120-scene ingest took %.1fs — far beyond the measured ~1s" % dt)
        self.assertEqual(len(P.report("scenes")["scenes"]), 120)


if __name__ == "__main__":
    unittest.main()
