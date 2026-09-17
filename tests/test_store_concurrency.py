"""MU-CONCURRENCY — the store's lost-update guarantee, verified with REAL processes and a negative control.

Why this exists: MU-ADVERSARIAL-PASS 2 confirmed ingest is O(n^2) because the store rewrites the whole
document per record, and DECLINED to optimise it because that write buys durability AND a cross-process
lost-update guarantee. A justification is only sound if the property is real, and the performance fact pack
admitted "no concurrency testing". These tests close that hole.

They use real OS processes (not threads, which would not exercise flock across processes) and include a
NEGATIVE CONTROL: with the lock neutralised, lost updates must appear. Without that control a green result
would be indistinguishable from lucky timing.

Measured when written: 8x25 -> 200/200 survive; 16x40 -> 640/640 survive; lock removed -> 173/200 LOST.
"""
import contextlib
import unittest

from rehearsal.concurrency_probe import run
import mind_universe.ownership as ownership


class StoreConcurrencyTests(unittest.TestCase):
    def test_concurrent_processes_lose_no_updates(self):
        """The guarantee invoked to justify the per-record write: 'registrations must not lose updates'."""
        r = run(n_workers=6, n_writes=15)
        self.assertTrue(r["parseable"], "the document was left corrupt or partial under concurrency")
        self.assertEqual(r["lost"], 0, "LOST UPDATES under concurrency: %d of %d" % (r["lost"], r["expected"]))
        self.assertEqual(r["errors"], [], "worker errors under concurrency: %s" % (r["errors"],))

    def test_negative_control_without_the_lock_updates_are_lost(self):
        """Proves the lock is what protects the data — so the test above cannot pass vacuously. If this ever
        stops losing updates, the probe has stopped exercising real concurrency and must be re-examined."""
        original = ownership.GovernedStore.locked

        @contextlib.contextmanager
        def _nolock(self):
            yield

        ownership.GovernedStore.locked = _nolock
        try:
            r = run(n_workers=6, n_writes=15)
        finally:
            ownership.GovernedStore.locked = original
        self.assertGreater(r["lost"], 0,
                           "removing the lock did NOT cause lost updates — the concurrency probe is not "
                           "actually exercising contention, so the positive result above proves nothing")

    def test_lock_is_still_present_in_the_store(self):
        """The durability/concurrency tradeoff documented in MU-F-INGEST-QUADRATIC depends on this existing."""
        import inspect
        src = inspect.getsource(ownership.GovernedStore.locked)
        self.assertIn("flock", src)
        self.assertIn("LOCK_EX", src)


if __name__ == "__main__":
    unittest.main()
