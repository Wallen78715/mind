"""Captain Identity Kernel.

Captain Commander is the ONE Master Lion, above the 16 specialist Lions
(8 Commander HQ Lions + 8 Hollywood Zero Lions). This module gives him a
persistent machine identity that survives restarts, with integrity checks.

Immutable core: captain_id, mind_version, created_at, provenance.
Per-boot: boot_id. Per-session: session_id. boot_count persists.
"""
import hashlib
import json
import time
import uuid

MIND_VERSION = "0.1.0-CM01A"


class IdentityIntegrityError(Exception):
    pass


def _fingerprint(core: dict) -> str:
    blob = json.dumps(core, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


class IdentityKernel:
    FILE = "identity.json"

    def __init__(self, store):
        self.store = store
        data = store.read_json(self.FILE)
        if data is None:
            core = {
                "captain_id": "captain-" + uuid.uuid4().hex,
                "role": "MASTER_INTELLIGENCE",
                "mind_version": MIND_VERSION,
                "created_at": time.time(),
                "provenance": {
                    "creator": "Ebrahim",
                    "owner": "Lion Brand Studios, Inc.",
                    "program": "CAPTAIN MIND",
                    "sprint": "CM-01A",
                    "trust_domain": "CAPTAIN_MIND",
                },
                "subordinate_structure": {
                    "commander_hq_lions": 8,
                    "hollywood_zero_lions": 8,
                },
            }
            data = {
                "core": core,
                "fingerprint": _fingerprint(core),
                "boot_count": 0,
            }
            store.write_json(self.FILE, data)
        self._data = data
        self.verify_integrity()
        self._data["boot_count"] = int(self._data["boot_count"]) + 1
        self.boot_id = "boot-" + uuid.uuid4().hex
        self.session_id = "session-" + uuid.uuid4().hex
        store.write_json(self.FILE, self._data)

    # ---- immutable core ----
    @property
    def captain_id(self) -> str:
        return self._data["core"]["captain_id"]

    @property
    def mind_version(self) -> str:
        return self._data["core"]["mind_version"]

    @property
    def created_at(self) -> float:
        return self._data["core"]["created_at"]

    @property
    def provenance(self) -> dict:
        return dict(self._data["core"]["provenance"])

    @property
    def boot_count(self) -> int:
        return self._data["boot_count"]

    def verify_integrity(self) -> bool:
        current = self.store.read_json(self.FILE)
        if current is None:
            raise IdentityIntegrityError("identity file missing")
        if _fingerprint(current["core"]) != current.get("fingerprint"):
            raise IdentityIntegrityError("identity core fingerprint mismatch")
        if current["core"]["captain_id"] != self._data["core"]["captain_id"]:
            raise IdentityIntegrityError("captain_id drift detected")
        return True

    def summary(self) -> dict:
        return {
            "captain_id": self.captain_id,
            "mind_version": self.mind_version,
            "boot_id": self.boot_id,
            "session_id": self.session_id,
            "boot_count": self.boot_count,
            "created_at": self.created_at,
            "provenance": self.provenance,
        }
