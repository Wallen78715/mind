"""MIND-ULTRA-01 / S1 — journaled record persistence: durable per-record writes in linear time.

WHY THIS EXISTS. MU-INGEST-CHARACTERISATION pinned ingest as O(n^2): every record rewrote its whole JSON
document. That write was kept on purpose because it is DURABLE and ATOMIC. This module keeps both properties
and removes the quadratic cost: inside a bulk session a record is appended to a journal beside its document
as ONE checksummed, fsync'd line; the document itself is rewritten once, when the session ends.

GUARANTEES (each pinned by tests/test_mind_ultra_01_journaled_store.py and its planted faults)
  durable    put() returns only after the line is fsync'd (and the directory, when the journal is created).
  atomic     a crash during an append leaves an unterminated tail, which is never applied: old state or new.
  ordered    lines carry consecutive sequence numbers and a checksum; anything else fails CLOSED (corrupt).
  owned      a journal names the SHA-256 of the document it extends; a journal for another document is corrupt.
  replaced   a whole-document write first appends a marker naming the new document's hash, then replaces the
             document, then removes the journal — every crash point resolves to exactly old or exactly new.
  exact      whole-document reads never use the cache; record reads use a cache that is re-validated against
             the files on every call (stat identity, content inside the timestamp-granularity window).

LIMITS (stated, not hidden): records are set-only (no record delete; whole-document writes cover the rest);
a store holding journals must be compacted (or opened by this version) before a pre-ULTRA build reads it;
an in-place, same-size edit that also resets the modification time is tampering and is out of scope.
"""
import hashlib
import json
import os
import threading
import time
import types

JOURNAL_SUFFIX = ".journal"
ABSENT = "ABSENT"
RACY_NS = 50_000_000          # a stat match is trusted only once the file is older than any timestamp granularity
_LOCK = threading.RLock()
_STATES = {}                  # document real path -> _State (record reads only)
_BULK = {}                    # namespace real path -> nesting depth


class JournalCorrupt(ValueError):
    pass


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _crc(n, kind, a, b=None):
    return _sha(json.dumps([n, kind, a, b], sort_keys=True, separators=(",", ":")).encode("utf-8"))[:16]


def _line(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def header_line(base):
    return _line({"journal": 1, "base": base})


def record_line(n, key, value):
    return _line({"n": n, "k": key, "v": value, "c": _crc(n, "k", key, value)})


def marker_line(n, new_hash):
    return _line({"n": n, "x": new_hash, "c": _crc(n, "x", new_hash)})


class Replay:
    __slots__ = ("base", "records", "marker", "marker_offset", "good_offset", "torn", "seq")


def parse(data):
    """Replay a journal's bytes. None = no usable journal (empty, or its header never completed: nothing in it
    was ever acknowledged). Raises JournalCorrupt for anything that is not a clean journal plus a torn tail."""
    if not data:
        return None
    nl = data.find(b"\n")
    if nl < 0:
        return None
    try:
        head = json.loads(data[:nl].decode("utf-8"))
    except ValueError as e:
        raise JournalCorrupt("journal header unreadable: %s" % e)
    if not isinstance(head, dict) or head.get("journal") != 1 or not isinstance(head.get("base"), str):
        raise JournalCorrupt("journal header is not a version-1 header")
    r = Replay()
    r.base, r.records, r.marker, r.marker_offset, r.torn, r.seq = head["base"], [], None, None, False, 0
    pos = nl + 1
    while pos < len(data):
        nl = data.find(b"\n", pos)
        if nl < 0:
            r.torn = True                                  # an append that never completed: not acknowledged, not applied
            break
        try:
            obj = json.loads(data[pos:nl].decode("utf-8"))
        except ValueError as e:
            raise JournalCorrupt("journal line %d unreadable: %s" % (r.seq + 1, e))
        if r.marker is not None:
            raise JournalCorrupt("journal continues after its supersede marker")
        if not isinstance(obj, dict) or obj.get("n") != r.seq + 1:
            raise JournalCorrupt("journal sequence broken at line %d" % (r.seq + 1))
        if "x" in obj:
            if obj.get("c") != _crc(obj["n"], "x", obj["x"]):
                raise JournalCorrupt("journal marker checksum mismatch at line %d" % obj["n"])
            r.marker, r.marker_offset = obj["x"], pos
        elif "k" in obj and "v" in obj:
            if obj.get("c") != _crc(obj["n"], "k", obj["k"], obj["v"]):
                raise JournalCorrupt("journal record checksum mismatch at line %d" % obj["n"])
            r.records.append((obj["k"], obj["v"]))
        else:
            raise JournalCorrupt("journal line %d is neither a record nor a marker" % obj["n"])
        r.seq = obj["n"]
        pos = nl + 1
    r.good_offset = pos
    return r


def _read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return None


def _stamp(path):
    try:
        s = os.stat(path)
    except FileNotFoundError:
        return None
    return (s.st_ino, s.st_size, s.st_mtime_ns)


def _fsync_dir(path):
    dfd = os.open(os.path.dirname(path), os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)


def _write_all(fd, data):
    view = memoryview(data)
    while view:
        view = view[os.write(fd, view):]


class _State:
    __slots__ = ("doc", "applied", "snap_stamp", "snap_hash", "verified_ns", "j_stamp", "j_len", "j_cut", "j_clean",
                 "j_stale", "j_usable", "seq", "indexes")


def _cold(path):
    """Read document + journal from disk into a fresh state. Raises JournalCorrupt / ValueError (unreadable JSON)."""
    jp = path + JOURNAL_SUFFIX
    for _ in range(16):
        s1, j1 = _stamp(path), _stamp(jp)
        snap, jdata = _read(path), _read(jp)
        if _stamp(path) == s1 and _stamp(jp) == j1 and (snap is None) == (s1 is None) and (jdata is None) == (j1 is None):
            break
    else:
        raise JournalCorrupt("the store kept changing while it was being read")
    st = _State()
    st.snap_stamp, st.verified_ns = s1, time.time_ns()
    st.snap_hash = _sha(snap) if snap is not None else ABSENT
    st.doc = json.loads(snap.decode("utf-8")) if snap is not None else {}
    st.applied, st.indexes = 0, {}
    st.j_stamp, st.j_len = j1, (len(jdata) if jdata is not None else 0)
    st.j_usable = st.j_stale = False
    st.j_cut, st.seq, st.j_clean = 0, 0, jdata is None
    rp = parse(jdata) if jdata is not None else None
    if rp is not None:
        st.j_usable = True
        if rp.marker is not None and rp.marker == st.snap_hash:
            st.j_stale = True                              # the whole-document write it announced has completed
        else:
            if rp.base != st.snap_hash:
                raise JournalCorrupt("journal extends document %s but the document on disk is %s" % (rp.base[:12], st.snap_hash[:12]))
            if not isinstance(st.doc, dict):
                raise JournalCorrupt("a journaled document must be a JSON object")
            for k, v in rp.records:
                st.doc[k] = v
            st.applied = len(rp.records)
            st.seq = rp.seq if rp.marker is None else rp.seq - 1
            st.j_cut = rp.marker_offset if rp.marker is not None else rp.good_offset
            st.j_clean = (rp.marker is None and not rp.torn)
    return st


def materialize(path, default):
    """Whole-document read through a journal. Never touches the cache: exactly what the files say, every time."""
    st = _cold(path)
    if st.snap_stamp is None and st.applied == 0:
        return default
    return st.doc


def _valid(path, st):
    s = _stamp(path)
    if s != st.snap_stamp:
        return False
    if s is not None and s[2] + RACY_NS >= st.verified_ns:     # too fresh for a stat match to prove anything: check content
        data = _read(path)
        if data is None or _sha(data) != st.snap_hash or _stamp(path) != s:
            return False
        st.verified_ns = time.time_ns()
    j = _stamp(path + JOURNAL_SUFFIX)
    if j is None:
        return st.j_stamp is None
    return st.j_stamp is not None and st.j_clean and (j[0], j[1]) == (st.j_stamp[0], st.j_stamp[1])


def state(path):
    with _LOCK:
        st = _STATES.get(path)
        if st is None or not _valid(path, st):
            st = _STATES[path] = _cold(path)
        return st


def forget(path):
    with _LOCK:
        _STATES.pop(path, None)


def _ready_for_append(path, st):
    """Leave the journal a clean, header-led file that extends the current document; returns nothing."""
    jp = path + JOURNAL_SUFFIX
    if st.j_stamp is not None and st.j_usable and not st.j_stale:
        if st.j_len != st.j_cut:                           # a torn tail, or a marker whose write never completed
            fd = os.open(jp, os.O_WRONLY)
            try:
                os.ftruncate(fd, st.j_cut)
                os.fsync(fd)
            finally:
                os.close(fd)
            st.j_len = st.j_cut
        return
    if st.j_stamp is not None:                             # stale, or never got a header: it holds nothing acknowledged
        os.remove(jp)
        _fsync_dir(jp)
    head = header_line(st.snap_hash)
    fd = os.open(jp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        _write_all(fd, head)
        os.fsync(fd)
    finally:
        os.close(fd)
    _fsync_dir(jp)
    st.j_usable, st.j_stale, st.j_len, st.j_cut, st.seq = True, False, len(head), len(head), 0


def _append(path, st, line):
    jp = path + JOURNAL_SUFFIX
    fd = os.open(jp, os.O_WRONLY | os.O_APPEND)
    try:
        _write_all(fd, line)
        os.fsync(fd)                                       # DURABLE before put() returns
    finally:
        os.close(fd)
    st.j_len += len(line)
    st.j_cut = st.j_len
    st.j_stamp, st.j_clean = _stamp(jp), True


def put(path, key, value):
    if not isinstance(key, str):
        raise TypeError("a record key must be a string (JSON object keys are strings), not %s" % type(key).__name__)
    with _LOCK:
        st = state(path)
        if not isinstance(st.doc, dict):
            raise JournalCorrupt("records can only be put into a JSON object document")
        line = record_line(st.seq + 1, key, value)         # serialised BEFORE anything is written: bad data changes nothing
        try:
            _ready_for_append(path, st)
            _append(path, st, line)
        except BaseException:
            _STATES.pop(path, None)                        # outcome unknown: the next access re-reads the files
            raise
        st.seq += 1
        st.applied += 1
        stored = json.loads(line.decode("utf-8"))["v"]     # exactly what any later reader will parse
        old = st.doc.get(key, _MISSING)
        st.doc[key] = stored
        for fn, counts in st.indexes.values():
            if old is not _MISSING:
                _count(counts, _ikey(fn, old), -1)
            _count(counts, _ikey(fn, stored), +1)


_MISSING = object()


def _ikey(fn, rec):
    try:
        k = fn(rec)
        hash(k)
        return k
    except Exception:
        return None


def _count(counts, k, d):
    if k is None:
        return
    n = counts.get(k, 0) + d
    if n > 0:
        counts[k] = n
    else:
        counts.pop(k, None)


def index(path, index_name, keyfn):
    """A DERIVED membership index over one document: index key -> how many records carry it. Rebuilt from the
    document whenever the cached state is, maintained on put(), never stored, never authoritative."""
    with _LOCK:
        st = state(path)
        hit = st.indexes.get(index_name)
        if hit is None:
            counts = {}
            for rec in st.doc.values():
                _count(counts, _ikey(keyfn, rec), +1)
            hit = st.indexes[index_name] = (keyfn, counts)
        return types.MappingProxyType(hit[1])


def announce_replacement(path, new_bytes):
    """Step 1 of a whole-document write when a journal exists: durably name the document that is about to replace
    the journal's. After this, 'document hash == marker' means the journal is void."""
    with _LOCK:
        _STATES.pop(path, None)
        st = _cold(path)
        if st.j_stamp is None:
            return
        if not st.j_usable or st.j_stale:                  # holds nothing that is still in force
            os.remove(path + JOURNAL_SUFFIX)
            _fsync_dir(path)
            return
        _ready_for_append(path, st)
        _append(path, st, marker_line(st.seq + 1, _sha(new_bytes)))


def finish_replacement(path):
    """Step 3 (after the document itself was replaced): the journal is void; remove it."""
    with _LOCK:
        _STATES.pop(path, None)
        jp = path + JOURNAL_SUFFIX
        if os.path.exists(jp):
            os.remove(jp)
            _fsync_dir(jp)


def bulk_enter(base):
    with _LOCK:
        _BULK[base] = _BULK.get(base, 0) + 1


def bulk_exit(base):
    with _LOCK:
        n = _BULK.get(base, 0) - 1
        if n <= 0:
            _BULK.pop(base, None)
            return 0
        _BULK[base] = n
        return n


def bulk_active(base):
    return _BULK.get(base, 0) > 0
