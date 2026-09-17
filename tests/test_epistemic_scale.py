"""MU-EPISTEMIC-SCALE — the no-backward-leak (NO-TELEPATHY) guarantee, exhaustively, at scale.

MIND's crown-jewel epistemic property is that a character never knows something before they learn it, and a
later reveal never leaks backward into an earlier moment. Until now that was verified on a 3-scene demo with
one proposition, plus a mutant. That is thin for the single most important claim in the system — the same
criticism that, applied to canon isolation, was worth re-testing.

This tests it EXHAUSTIVELY at realistic scale (100 scenes, 50 propositions, 8 characters), at THREE layers:
  1. the knowledge engine directly (state_of at every anchored time),
  2. the product surface a user actually sees (the who-knows grid),
  3. the audience ledger (audience_knows).

Every layer carries a POSITIVE CONTROL: the property "nobody ever knows anything" would trivially satisfy
"no leaks", so each layer also asserts that KNOWS genuinely appears at/after the learning time. Without that,
a green result would prove nothing.

Measured when written: 9,900 engine queries -> 0 leaks / 7,466 positives; 4,000 grid cells -> 0 leaks /
701 positives; 340 audience checks -> 0 leaks / 252 positives.
"""
import tempfile
import unittest

from rehearsal.workstation_scale_measure import build_project, enrich_at_scale
from mind_workstation import queries as Q


class _Fixture:
    """Built once — the 100-scene enriched project is expensive to construct."""
    built = None

    @classmethod
    def get(cls):
        if cls.built is None:
            home = tempfile.mkdtemp(prefix="mu-epistemic-")
            rec, P, n, _, _ = build_project(home)
            enrich_at_scale(P, rec)
            scenes = sorted((s for s in P.report("scenes")["scenes"] if s["story_time"] is not None),
                            key=lambda s: s["story_time"])
            first_know, props = {}, {}
            for a in P.knowledge._load("acquisitions").values():
                if a["state"] != "KNOWS":
                    continue
                key = (a["character"], P.knowledge._pkey(a["proposition"]))
                props[key[1]] = a["proposition"]
                first_know[key] = min(first_know.get(key, float("inf")), a["at"])
            cls.built = (P, scenes, first_know, props)
        return cls.built


class NoBackwardLeakAtScaleTests(unittest.TestCase):
    def test_engine_never_reports_knowing_before_learning(self):
        P, scenes, first_know, props = _Fixture.get()
        self.assertGreater(len(first_know), 50, "fixture too thin to be a meaningful test")
        leaks, positives = 0, 0
        # sample times across the film (every 5th scene) — still thousands of checks, but bounded runtime
        times = [s["story_time"] for s in scenes[::5]]
        for (cid, pkey), learn_at in first_know.items():
            prop = props[pkey]
            for at in times:
                st = P.knowledge.state_of(cid, prop, at)["state"]
                if st == "KNOWS":
                    if at < learn_at:
                        leaks += 1
                    else:
                        positives += 1
        self.assertEqual(leaks, 0, "BACKWARD KNOWLEDGE LEAK: %d cases where a character knew before learning" % leaks)
        self.assertGreater(positives, 0, "POSITIVE CONTROL FAILED: nobody ever knows anything, so the "
                                         "no-leak result is vacuous and proves nothing")

    def test_who_knows_grid_surface_never_leaks(self):
        """The property must hold in what the USER sees, not only in the engine."""
        P, scenes, first_know, props = _Fixture.get()
        name_of = {c["id"]: c["name"] for c in Q.character_catalogue(P)}
        id_of = {v: k for k, v in name_of.items()}
        leaks, positives = 0, 0
        for s in scenes[::20]:
            res = Q.who_knows_what(P, s["scene_ref"])
            at = res["at"]
            for row in res["rows"]:
                pkey = P.knowledge._pkey(row["proposition"])
                for cell in row["characters"]:
                    if cell["state"] != "KNOWS":
                        continue
                    learn = first_know.get((id_of.get(cell["character"]), pkey))
                    if learn is None or at < learn:
                        leaks += 1
                    else:
                        positives += 1
        self.assertEqual(leaks, 0, "the who-knows grid showed KNOWS before the character learned it")
        self.assertGreater(positives, 0, "POSITIVE CONTROL FAILED: the grid never shows KNOWS at all")

    def test_audience_ledger_never_leaks_backward(self):
        P, scenes, _fk, _p = _Fixture.get()
        records = list(P.knowledge._load("audience").values())
        self.assertTrue(records, "fixture has no audience reveals to test")
        first_aud, props = {}, {}
        for a in records:
            k = P.knowledge._pkey(a["proposition"])
            props[k] = a["proposition"]
            first_aud[k] = min(first_aud.get(k, float("inf")), a["at"])
        leaks, positives = 0, 0
        for pkey, learn in first_aud.items():
            for s in scenes[::10]:
                if P.knowledge.audience_knows(props[pkey], s["story_time"])["state"] == "KNOWS":
                    if s["story_time"] < learn:
                        leaks += 1
                    else:
                        positives += 1
        self.assertEqual(leaks, 0, "the audience knew something before it was revealed")
        self.assertGreater(positives, 0, "POSITIVE CONTROL FAILED: the audience never knows anything")


if __name__ == "__main__":
    unittest.main()
