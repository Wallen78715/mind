"""Append-only audit ledger with a SHA-256 hash chain.

Every entry links to the previous entry's hash. Tampering with any line
(or reordering / deleting lines) breaks the chain and is detectable by
verify_chain(). There is deliberately no update or delete API.
"""
import hashlib
import json
import os
import time

GENESIS = "0" * 64


class AuditIntegrityError(Exception):
    pass


def _entry_hash(entry_without_hash: dict) -> str:
    blob = json.dumps(entry_without_hash, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


class AuditLedger:
    def __init__(self, path: str):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self._last = GENESIS
        self._count = 0
        self._size = 0
        if os.path.exists(path):
            self._resync()

    def _resync(self):
        """Re-read chain tail from disk. Needed when another kernel
        instance on the same store has appended since our last write
        (D10): the disk, not our cache, is the source of truth."""
        self._last = GENESIS
        self._count = 0
        for entry in self.entries():
            self._last = entry["hash"]
            self._count += 1
        self._size = os.path.getsize(self.path) if os.path.exists(self.path) else 0

    def append(self, record: dict) -> dict:
        if os.path.exists(self.path) and os.path.getsize(self.path) != self._size:
            self._resync()
        if "hash" in record or "prev" in record or "seq" in record:
            raise AuditIntegrityError("reserved audit fields supplied by caller")
        entry = dict(record)
        entry["ts"] = time.time()
        entry["seq"] = self._count
        entry["prev"] = self._last
        entry["hash"] = _entry_hash({k: v for k, v in entry.items() if k != "hash"})
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True) + "\n")
        self._last = entry["hash"]
        self._count += 1
        self._size = os.path.getsize(self.path)
        return entry

    def entries(self):
        out = []
        if not os.path.exists(self.path):
            return out
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def verify_chain(self) -> int:
        prev = GENESIS
        n = 0
        for entry in self.entries():
            body = {k: v for k, v in entry.items() if k != "hash"}
            if entry.get("prev") != prev:
                raise AuditIntegrityError(f"chain break at seq {entry.get('seq')}")
            if entry.get("seq") != n:
                raise AuditIntegrityError(f"sequence gap at seq {entry.get('seq')}")
            if _entry_hash(body) != entry.get("hash"):
                raise AuditIntegrityError(f"hash mismatch at seq {entry.get('seq')}")
            prev = entry["hash"]
            n += 1
        return n
