"""MIND-ULTRA-01 / S1 — journaled record persistence: durable per-record writes in linear time.

What is proven here (each test names the guarantee; scripts/mu_mutation.py MIND_ULTRA_01_MUTATIONS plants the fault):
durability, atomic appends, fail-closed corruption, the whole-document replacement protocol at every crash point,
cache validity against changes made behind it, private copies, bulk sessions leaving plain documents at rest,
linear cost, unchanged scene rules, and the namespace boundary. SYNTHETIC inputs only; no wall-clock assertions.
"""
import json
import os
import random
import tempfile
import unittest
from unittest import mock

from mind_universe import epistemic as ep
from mind_universe import journal as jr
from mind_universe import ownership
from mind_universe.film_mind import FilmMindError
from mind_universe.ownership import CorruptStore, GovernedStore
from mind_universe.platform import MindPlatform

DOC = "d.json"


class _Audit:
    def __init__(self):
        self.events = []

    def append(self, e):
        self.events.append(e)


def _store():
    return GovernedStore(tempfile.mkdtemp(prefix="mu-ultra-"), "MIND", "u1", _Audit())


def _paths(s, name=DOC):
    p = os.path.join(s.base, name)
    return p, p + jr.JOURNAL_SUFFIX


def _new_process():
    """Drop every cached state: what a freshly started process would know (nothing)."""
    jr._STATES.clear()


def _script(scenes, lines=1, places=5):
    out = []
    for i in range(scenes):
        out.append("%s. PLACE %d - DAY\n\n" % ("INT" if i % 2 else "EXT", i % places))
        for j in range(lines):
            out.append("%s\nLine %d of scene %d.\n\n" % (("MARA", "ELIAS", "NIA")[(i + j) % 3], j, i))
    return "".join(out)


def _value(r, depth=0):
    kind = r.randrange(7 if depth < 2 else 5)
    if kind == 0:
        return r.randrange(-1000, 1000)
    if kind == 1:
        return "".join(r.choice("abc é\n\"\\") for _ in range(r.randrange(0, 9)))
    if kind == 2:
        return r.choice([True, False, None])
    if kind == 3:
        return r.random()
    if kind == 4:
        return []
    if kind == 5:
        return [_value(r, depth + 1) for _ in range(r.randrange(0, 4))]
    return {"k%d" % i: _value(r, depth + 1) for i in range(r.randrange(0, 4))}


class JournaledStoreTests(unittest.TestCase):
    def _read(self, s, name=DOC):
        try:
            return s.read_json(name, {})
        except CorruptStore as e:
            self.fail("the store became unreadable: %s" % e)

    # -- durability -------------------------------------------------------------------------------------------------
    def test_a_record_is_fsynced_before_put_returns_and_a_new_journal_is_fsynced_into_its_directory(self):
        s = _store()
        p, jp = _paths(s)
        seen, real = [], os.fsync

        def spy(fd):
            st = os.fstat(fd)
            seen.append((st.st_ino, st.st_size))
            return real(fd)
        with mock.patch("os.fsync", spy):
            s.put_record(DOC, "k1", {"a": 1})
        j = os.stat(jp)
        self.assertIn((j.st_ino, j.st_size), seen, "the record line was not fsync'd after it was written")
        self.assertIn(os.stat(s.base).st_ino, [ino for ino, _ in seen], "a newly created journal was not fsync'd into its directory")

    # -- equivalence with a plain document ---------------------------------------------------------------------------
    def test_a_journaled_document_always_reads_as_the_plain_document_it_stands_for(self):
        for seed in (1, 2, 3):
            r = random.Random(seed)
            s, model = _store(), {}
            p, jp = _paths(s)
            for step in range(250):
                op = r.randrange(10)
                key = "key%d" % r.randrange(12)
                if op < 6:
                    v = _value(r)
                    s.put_record(DOC, key, v)
                    model[key] = json.loads(json.dumps(v))
                elif op < 8:
                    model = dict(model)
                    model.pop(key, None)
                    model["w%d" % r.randrange(4)] = _value(r)
                    model = json.loads(json.dumps(model))
                    s.write_json(DOC, model)
                elif op == 8:
                    s.compact(DOC)
                    self.assertFalse(os.path.exists(jp), "compaction left a journal behind")
                if r.randrange(3) == 0:
                    _new_process()
                where = "seed %d step %d" % (seed, step)
                self.assertEqual(self._read(s), model, "whole-document read differs from the model, %s" % where)
                self.assertEqual(s.get_record(DOC, key), model.get(key), "record read differs from the model, %s" % where)
                self.assertEqual(s.has_record(DOC, key), key in model, where)
            s.compact(DOC)
            with open(p, encoding="utf-8") as f:
                self.assertEqual(f.read(), json.dumps(model, indent=2, sort_keys=True), "at rest the document is not the plain form")

    # -- atomic appends ----------------------------------------------------------------------------------------------
    def test_a_torn_append_is_never_applied_and_the_next_writer_repairs_it(self):
        s = _store()
        p, jp = _paths(s)
        s.write_json(DOC, {})
        s.put_record(DOC, "k1", 1)
        s.put_record(DOC, "k2", 2)
        with open(jp, "ab") as f:
            f.write(jr.record_line(3, "k3", {"big": "x" * 50})[:-9])          # a crash mid-append: the newline never landed
        _new_process()
        self.assertEqual(self._read(s), {"k1": 1, "k2": 2}, "a torn (unacknowledged) record was applied")
        self.assertIsNone(s.get_record(DOC, "k3"))
        s.put_record(DOC, "k4", 4)
        _new_process()
        self.assertEqual(self._read(s), {"k1": 1, "k2": 2, "k4": 4}, "writing after a torn tail lost or corrupted records")
        with open(jp, "rb") as f:
            rp = jr.parse(f.read())
        self.assertFalse(rp.torn)
        self.assertEqual(len(rp.records), 3)

    # -- fail closed -------------------------------------------------------------------------------------------------
    def test_a_damaged_reordered_or_foreign_journal_fails_closed(self):
        def build():
            s = _store()
            s.write_json(DOC, {"a": 1})
            for k in ("b", "c", "d"):
                s.put_record(DOC, k, {"is": k})
            return s
        cases = {}

        def damaged(lines, s):
            lines[2] = lines[2].replace(b'"k":"c"', b'"k":"X"')              # still one complete line; no longer what was written
            return lines
        cases["a complete line whose content changed"] = damaged
        cases["a line removed from the middle"] = lambda lines, s: lines[:2] + lines[3:]
        cases["a record after the supersede marker"] = lambda lines, s: lines + [jr.marker_line(4, "0" * 64)[:-1], jr.record_line(5, "z", 1)[:-1]]

        def foreign(lines, s):
            p, _ = _paths(s)
            with open(p + ".x", "w", encoding="utf-8") as f:
                f.write(json.dumps({"someone": "else"}, indent=2, sort_keys=True))
            os.replace(p + ".x", p)                                           # the document was replaced behind the journal's back
            return lines
        cases["a journal that extends a different document"] = foreign
        for what, change in cases.items():
            with self.subTest(what):
                s = build()
                p, jp = _paths(s)
                with open(jp, "rb") as f:
                    lines = f.read().split(b"\n")[:-1]
                lines = change(lines, s)
                with open(jp, "wb") as f:
                    f.write(b"\n".join(lines) + b"\n")
                for name, call in (("read_json", lambda: s.read_json(DOC, {})), ("get_record", lambda: s.get_record(DOC, "b")),
                                   ("put_record", lambda: s.put_record(DOC, "new", 1))):
                    _new_process()
                    with self.assertRaises(CorruptStore, msg="%s accepted %s" % (name, what)):
                        call()

    # -- whole-document replacement ----------------------------------------------------------------------------------
    def test_every_crash_point_of_a_whole_document_write_resolves_to_exactly_old_or_exactly_new(self):
        def fresh():
            s = _store()
            s.write_json(DOC, {"a": 1})
            s.put_record(DOC, "b", 2)
            return s
        old = {"a": 1, "b": 2}
        for new in ({"n": 1}, {"a": 1}):                                      # {"a": 1} is byte-identical to the OLD document
            # crash after the replacement was announced, before the document was replaced
            s = fresh()
            with mock.patch("os.replace", side_effect=RuntimeError("crash")), self.assertRaises(RuntimeError):
                s.write_json(DOC, new)
            _new_process()
            got = self._read(s)
            self.assertIn(got, (old, new), "a crash before the document was replaced left neither the old nor the new state")
            if new != {"a": 1}:
                self.assertEqual(got, old, "the document was not replaced, so the acknowledged records must still stand")
            s.put_record(DOC, "c", 3)
            _new_process()
            self.assertEqual(self._read(s), dict(got, c=3), "the store was not writable after that crash")
            # crash after the document was replaced, before the journal was removed
            s = fresh()
            with mock.patch.object(jr, "finish_replacement", side_effect=RuntimeError("crash")), self.assertRaises(RuntimeError):
                s.write_json(DOC, new)
            _new_process()
            self.assertTrue(os.path.exists(_paths(s)[1]), "control: the journal is still on disk")
            self.assertEqual(self._read(s), new, "after the document was replaced the old journal was replayed over it")
            s.put_record(DOC, "c", 3)
            _new_process()
            self.assertEqual(self._read(s), dict(new, c=3), "the store was not writable after that crash")

    # -- cache validity ----------------------------------------------------------------------------------------------
    def test_record_reads_notice_every_change_made_behind_the_cache(self):
        s = _store()
        p, jp = _paths(s)
        s.write_json(DOC, {"k": {"v": 1}})
        self.assertEqual(s.get_record(DOC, "k"), {"v": 1})
        with open(p + ".x", "w", encoding="utf-8") as f:
            f.write(json.dumps({"k": {"v": 2}}, indent=2, sort_keys=True))
        os.replace(p + ".x", p)                                               # another process replaced the document
        self.assertEqual(s.get_record(DOC, "k"), {"v": 2}, "a document replaced behind the cache was not noticed")
        with mock.patch.object(jr, "RACY_NS", 10 ** 18):                      # inside the timestamp-granularity window
            self.assertEqual(s.get_record(DOC, "k"), {"v": 2})
            st = os.stat(p)
            with open(p, "rb") as f:
                data = f.read().replace(b"2", b"3")
            with open(p, "r+b") as f:
                f.write(data)
            os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
            now = os.stat(p)
            self.assertEqual((now.st_ino, now.st_size, now.st_mtime_ns), (st.st_ino, st.st_size, st.st_mtime_ns), "control: identical stat stamp")
            self.assertEqual(s.get_record(DOC, "k"), {"v": 3}, "an identical stat stamp was trusted inside the granularity window")
        with open(p + ".y", "w", encoding="utf-8") as f:
            f.write(json.dumps({"k": {"v": 4}}, indent=2, sort_keys=True))
        os.utime(p + ".y", ns=(10 ** 18, 10 ** 18))                           # an OLD modification time: only the file's identity shows the change
        os.replace(p + ".y", p)
        self.assertEqual(s.get_record(DOC, "k"), {"v": 4}, "a replaced document with an old timestamp was not noticed")
        s.put_record(DOC, "a", 1)
        self.assertEqual(s.get_record(DOC, "a"), 1)
        with open(jp, "ab") as f:
            f.write(jr.record_line(2, "b", {"z": 9}))                         # another process appended a record
        self.assertEqual(s.get_record(DOC, "b"), {"z": 9}, "a record appended behind the cache was not noticed")
        with mock.patch.object(jr, "RACY_NS", 0), mock.patch.object(jr, "_read", side_effect=AssertionError("re-read")):
            self.assertEqual(s.get_record(DOC, "b"), {"z": 9}, "an unchanged, settled document was re-read instead of validated by stat")

    def test_a_record_is_handed_out_as_a_private_copy(self):
        s = _store()
        s.put_record(DOC, "k", {"list": [1]})
        got = s.get_record(DOC, "k")
        got["list"].append(2)
        got["extra"] = True
        self.assertEqual(s.get_record(DOC, "k"), {"list": [1]}, "changing a returned record changed the store's own copy")

    def test_bad_data_changes_nothing(self):
        s = _store()
        p, jp = _paths(s)
        s.put_record(DOC, "k", 1)
        with open(jp, "rb") as f:
            before = f.read()
        with self.assertRaises(TypeError):
            s.put_record(DOC, "bad", {1, 2})                                  # not JSON
        with self.assertRaises(TypeError):
            s.put_record(DOC, 7, "key is not a string")
        with open(jp, "rb") as f:
            self.assertEqual(f.read(), before, "a refused record still wrote something")
        s.put_record(DOC, "k2", 2)
        _new_process()
        self.assertEqual(self._read(s), {"k": 1, "k2": 2})

    # -- bulk sessions -----------------------------------------------------------------------------------------------
    def _shape(self, P):
        lines = P.character._load("dialogue").values()
        scenes = P.film._load("scenes").values()
        ents = P.universe._load("entities").values()
        return {"lines": sorted((l["screen_order"], l["text"]) for l in lines),
                "scenes": sorted((sc["screen_order"], sc["heading"], sc["branch"], len(sc["characters"])) for sc in scenes),
                "entities": sorted((e["kind"], e["display_name"]) for e in ents),
                "nodes": sorted(n["kind"] for n in P.film._load("nodes").values())}

    def test_a_bulk_ingest_leaves_plain_documents_and_the_same_result_as_the_per_record_path(self):
        text = _script(14, lines=3)
        root = tempfile.mkdtemp(prefix="mu-ultra-")
        P = MindPlatform(os.path.join(root, "bulk"), "f")
        P.ingest(text, name="s.fountain")
        left = [os.path.join(d, f) for d, _dirs, fs in os.walk(root) for f in fs if f.endswith(jr.JOURNAL_SUFFIX)]
        self.assertEqual(left, [], "an ingest left journals at rest")
        for d, _dirs, fs in os.walk(os.path.join(root, "bulk")):
            for f in fs:
                if f.endswith(".json"):
                    with open(os.path.join(d, f), encoding="utf-8") as fh:
                        json.load(fh)
        Q = MindPlatform(os.path.join(root, "plain"), "f")
        Q._ingestors["fountain"]().ingest(text, name="s.fountain")           # the pre-existing per-record path: no bulk session
        self.assertEqual(self._shape(P), self._shape(Q), "the bulk path and the per-record path produced different stores")
        self.assertEqual(len(P.report("scenes")["scenes"]), 14)

    def _durable_bytes(self, text):
        total = {"bytes": 0, "documents": 0}
        real_write, real_append = GovernedStore.write_json, jr._append

        def write(self_, name, data):
            total["bytes"] += len(json.dumps(data, indent=2, sort_keys=True))
            total["documents"] += 1
            return real_write(self_, name, data)

        def append(path, st, line):
            total["bytes"] += len(line)
            return real_append(path, st, line)
        with mock.patch.object(GovernedStore, "write_json", write), mock.patch.object(jr, "_append", append):
            MindPlatform(tempfile.mkdtemp(prefix="mu-ultra-"), "f").ingest(text, name="s.fountain")
        return total

    def test_ingest_cost_grows_with_the_screenplay_and_not_with_its_square(self):
        small, big = self._durable_bytes(_script(40, lines=3)), self._durable_bytes(_script(80, lines=3))
        ratio = big["bytes"] / float(small["bytes"])
        self.assertLess(ratio, 2.6, "doubling the screenplay multiplied the bytes durably written by %.2f (linear is 2.0)" % ratio)
        few, many = self._durable_bytes(_script(10, lines=2)), self._durable_bytes(_script(10, lines=8))
        self.assertEqual(few["documents"], many["documents"],
                         "more dialogue caused more whole-document rewrites (%d -> %d)" % (few["documents"], many["documents"]))

    def test_scene_rules_are_unchanged_inside_a_bulk_session(self):
        P = MindPlatform(tempfile.mkdtemp(prefix="mu-ultra-"), "f")
        pv = ep.make_provenance("src", "NOTES", "f", "v1", "test")
        P.film.register_scene("S0", 5, None, pv)                              # before the session, by the per-record path
        P.film.register_scene("S9", 9, None, pv)
        d = P.film._load_all_scenes()
        d["S9"]["retired"] = True
        P.film._save("scenes", d)
        with P.film.store.bulk(), P.universe.store.bulk():
            P.film.register_scene("S1", 1, None, pv)
            for ref, order, needle in (("S2", 1, "screen_order 1 already used on branch main"),       # used inside this session
                                       ("S3", 5, "screen_order 5 already used on branch main"),       # used before this session
                                       ("S1", 7, "scene ref S1 already exists")):
                with self.assertRaises(FilmMindError, msg="%s/%s was accepted" % (ref, order)) as cm:
                    P.film.register_scene(ref, order, None, pv)
                self.assertIn(needle, str(cm.exception))
            try:
                P.film.register_scene("S4", 9, None, pv)                      # a retired scene no longer holds its screen order
            except FilmMindError as e:
                self.fail("a retired scene still held its screen order: %s" % e)
            self.assertEqual(P.film.scene("S1")["screen_order"], 1)
            with self.assertRaises(FilmMindError) as cm:
                P.film.scene("nope")
            self.assertIn("unknown scene nope", str(cm.exception))
            with self.assertRaises(FilmMindError) as cm:
                P.film.scene("S9")
            self.assertIn("RETIRED", str(cm.exception))
        self.assertEqual(sorted(P.film._load("scenes")), ["S0", "S1", "S4"])
        self.assertIn("SCENE:S4", P.film._load("nodes"))

    # -- boundary ----------------------------------------------------------------------------------------------------
    def test_a_journal_is_part_of_its_document_not_a_document_and_not_an_orphan(self):
        s = _store()
        s.write_json(DOC, {"a": 1})
        s.put_record(DOC, "b", 2)
        self.assertTrue(os.path.exists(_paths(s)[1]), "control: a journal exists")
        self.assertEqual(s.list_names(), [DOC], "a journal was listed as a document")
        self.assertEqual(ownership.census(s.runtime_root)["ORPHAN"], [])

    def test_a_journal_cannot_lead_outside_its_namespace(self):
        s = _store()
        outside = os.path.join(tempfile.mkdtemp(prefix="mu-ultra-"), "outside.txt")
        with open(outside, "w") as f:
            f.write("outside")
        os.symlink(outside, _paths(s)[1])
        for name, call in (("put_record", lambda: s.put_record(DOC, "k", 1)), ("get_record", lambda: s.get_record(DOC, "k")),
                           ("read_json", lambda: s.read_json(DOC, {})), ("write_json", lambda: s.write_json(DOC, {"a": 1}))):
            with self.assertRaises(ownership.OwnershipViolation, msg="%s followed a journal out of the namespace" % name):
                call()
        with open(outside) as f:
            self.assertEqual(f.read(), "outside")


if __name__ == "__main__":
    unittest.main()
