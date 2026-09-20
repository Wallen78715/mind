"""Ownership firewall — explicit storage ownership, universe scoping, and
canonical-state fingerprinting (M0 outcomes 10, 11, 13, 14).

Storage in this base is JSON documents ("tables") under directories.
Ownership is declared, not inferred:

    <runtime root>/captain/...        CAPTAIN     (never written by MU)
  <runtime root>/_audit/...         AUDIT       (MU's own hash-chained ledger)
    <runtime root>/universe/<uid>/... UNIVERSE    (owned per universe_id)
    <runtime root>/mind/<uid>/...     MIND        (owned per universe_id)

A GovernedStore is bound to ONE owner and ONE universe_id and physically
cannot read or write outside that namespace: names are single path
components, targets are realpath-checked (symlink escapes refused), and
every refusal is audited. Cross-universe access is a refusal, not a miss.

Fingerprinting hashes every file under protected roots so a test can prove
that derived analysis did not silently mutate protected canon.
"""
import copy
import hashlib
import contextlib
import fcntl
import json
import os
import re

OWNERS = ("CAPTAIN", "UNIVERSE", "MIND", "AUDIT")
OWNER_DIR = {"CAPTAIN": "captain", "UNIVERSE": "universe", "MIND": "mind", "AUDIT": "_audit"}
MU_WRITABLE_OWNERS = ("UNIVERSE", "MIND")
_UID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class CorruptStore(Exception):
    """MIND-NEXT-02 census item 1: a governed store file exists but cannot be read as JSON. Raised instead of the
    bare JSONDecodeError so that every layer above can refuse with the intended reason ('this store is unreadable')
    rather than a generic server error — and so that 'resolve, else fall back' helpers cannot mistake corruption for
    a merely unknown entity."""
    def __init__(self, name, path, error):
        super().__init__("store %r is unreadable (%s): %s: %s" % (name, path, type(error).__name__, error))
        self.name, self.path, self.error = name, path, error


class OwnershipViolation(Exception):
    pass


def validate_universe_id(uid):
    if not isinstance(uid, str) or not _UID_RE.match(uid) or ".." in uid:
        raise OwnershipViolation("invalid universe_id: %r" % (uid,))
    return uid


def namespace_path(runtime_root, owner, universe_id=None):
    if owner not in OWNERS:
        raise OwnershipViolation("unknown owner: %r" % (owner,))
    base = os.path.join(runtime_root, OWNER_DIR[owner])
    if owner in ("CAPTAIN", "AUDIT"):
        return base
    return os.path.join(base, validate_universe_id(universe_id))


class GovernedStore:
    """JSON document store confined to one owner namespace + universe."""

    def __init__(self, runtime_root, owner, universe_id, audit):
        if owner not in MU_WRITABLE_OWNERS:
            raise OwnershipViolation(
                "MU may not open a writable store for owner %r" % (owner,))
        self.owner = owner
        self.universe_id = validate_universe_id(universe_id)
        self.audit = audit
        self.runtime_root = os.path.realpath(runtime_root)
        self.base = namespace_path(self.runtime_root, owner, self.universe_id)
        os.makedirs(self.base, exist_ok=True)
        self._real_base = os.path.realpath(self.base)

    # -- boundary -----------------------------------------------------------
    def _refuse(self, name, reason):
        self.audit.append({"event": "OWNERSHIP_VIOLATION_BLOCKED",
                           "owner": self.owner, "universe_id": self.universe_id,
                           "name": str(name), "reason": reason})
        raise OwnershipViolation("%s (%s/%s): %r" % (
            reason, self.owner, self.universe_id, name))

    def _target(self, name):
        if not isinstance(name, str) or not _NAME_RE.match(name) or ".." in name:
            self._refuse(name, "name must be a single safe path component")
        p = os.path.join(self.base, name)
        # realpath of the parent + the final component: refuses symlinked
        # escapes even when the leaf does not exist yet.
        parent_real = os.path.realpath(os.path.dirname(p))
        if parent_real != self._real_base:
            self._refuse(name, "path escapes owner namespace")
        real = os.path.realpath(p)
        if os.path.dirname(real) != self._real_base:
            self._refuse(name, "target resolves outside owner namespace")
        return p

    # -- api ----------------------------------------------------------------
    def read_json(self, name, default=None):
        p = self._target(name)
        if not os.path.exists(p):
            return default
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise CorruptStore(name, p, e) from e

    def write_json(self, name, data):
        """Durable atomic write: temp file, fsync(file), rename, fsync(directory).
        A crash at any point leaves either the old document or the new one —
        never a partial one (TEFLON: nothing half-written sticks)."""
        p = self._target(name)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
        dfd = os.open(os.path.dirname(p), os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
        return {"owner": self.owner, "universe_id": self.universe_id,
                "name": name}

    @contextlib.contextmanager
    def locked(self):
        """Exclusive per-namespace lock for read-modify-write sequences across
        processes (registrations must not lose updates: sequentially correct
        but concurrently wrong is wrong)."""
        path = os.path.join(self.base, ".mutate.lock")
        with open(path, "a+", encoding="utf-8") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)

    def mutate(self, name, fn, default=None):
        """Atomic read-modify-write: `fn(document) -> result` runs under the
        namespace lock; the document is re-read inside the lock so no update
        made by another process is lost."""
        with self.locked():
            doc = self.read_json(name, default if default is not None else {})
            result = fn(doc)
            self.write_json(name, doc)
            return result

    def list_names(self):
        return sorted(n for n in os.listdir(self.base)
                      if os.path.isfile(os.path.join(self.base, n))
                      and not n.endswith(".tmp") and not n.startswith("."))


# -- fingerprinting ---------------------------------------------------------

def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(paths):
    """Map of every regular file under the given files/dirs -> sha256.
    Missing paths are recorded as ABSENT (absence is data, not silence)."""
    out = {}
    for p in paths:
        if os.path.isfile(p):
            out[os.path.realpath(p)] = _sha256_file(p)
        elif os.path.isdir(p):
            for dirpath, _dirs, files in os.walk(p):
                for fn in files:
                    fp = os.path.join(dirpath, fn)
                    if os.path.isfile(fp):
                        out[os.path.realpath(fp)] = _sha256_file(fp)
        else:
            out[os.path.realpath(p)] = "ABSENT"
    return out


def diff_fingerprint(before, after):
    changed = sorted(k for k in before if k in after and before[k] != after[k])
    removed = sorted(k for k in before if k not in after)
    added = sorted(k for k in after if k not in before)
    return {"changed": changed, "removed": removed, "added": added}


def assert_unchanged(before, after, label="protected canon"):
    d = diff_fingerprint(before, after)
    if d["changed"] or d["removed"] or d["added"]:
        raise OwnershipViolation("%s mutated: %s" % (label, json.dumps(d)))
    return d


# -- census -----------------------------------------------------------------

def census(runtime_root):
    """Classify every file under a runtime root by declared owner.
    Unclassifiable files are ORPHANS and are reported, never adopted."""
    runtime_root = os.path.realpath(runtime_root)
    result = {"CAPTAIN": [], "AUDIT": [], "UNIVERSE": {}, "MIND": {}, "ORPHAN": []}
    for dirpath, _dirs, files in os.walk(runtime_root):
        for fn in files:
            fp = os.path.join(dirpath, fn)
            rel = os.path.relpath(fp, runtime_root)
            parts = rel.split(os.sep)
            if parts[0] == OWNER_DIR["CAPTAIN"] and len(parts) >= 2:
                result["CAPTAIN"].append(rel)
            elif parts[0] == OWNER_DIR["AUDIT"] and len(parts) >= 2:
                result["AUDIT"].append(rel)
            elif parts[0] in (OWNER_DIR["UNIVERSE"], OWNER_DIR["MIND"]) \
                    and len(parts) >= 3 and _UID_RE.match(parts[1]):
                owner = "UNIVERSE" if parts[0] == OWNER_DIR["UNIVERSE"] else "MIND"
                result[owner].setdefault(parts[1], []).append(rel)
            else:
                result["ORPHAN"].append(rel)
    for k in ("CAPTAIN", "AUDIT", "ORPHAN"):
        result[k].sort()
    return result


def deep_copy(obj):
    return copy.deepcopy(obj)
