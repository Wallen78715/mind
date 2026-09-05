"""Captain Mind Memory Core (CM-01B).

Explicit, typed, provenance-aware, founder-controlled memory.
NOT vector-search theater, NOT a chat log, NOT unrestricted accumulation.

Truth rules enforced structurally:
  INFERENCE != FACT (promotion requires explicit Ebrahim action)
  PREFERENCE != APPROVAL (memory never touches the authority model's
                          approval state; preferences are recorded there
                          only as EBRAHIM_PREFERENCE statements)
  FOUNDER_STATEMENT != independently verified FACT (founder speech is
                          stored as FOUNDER_STATEMENT; FACT requires a
                          verification source or founder promotion)
  No silent type conversion on correction.
  Corrections supersede — history stays reconstructable.
  FORGET tombstones the whole chain and purges content; only minimum
  evidence (ids, hashes, timestamps) remains. Audit never carries
  memory content, so forgetting cannot leak through the ledger.
"""
import enum
import hashlib
import json
import time
import uuid

MAX_TS_SKEW = 60.0
MAX_EXPIRY_HORIZON = 366 * 24 * 3600.0


class MemoryType(str, enum.Enum):
    FACT = "FACT"
    FOUNDER_STATEMENT = "FOUNDER_STATEMENT"
    PREFERENCE = "PREFERENCE"
    DECISION = "DECISION"
    HYPOTHESIS = "HYPOTHESIS"
    INFERENCE = "INFERENCE"
    TEMPORARY_CONTEXT = "TEMPORARY_CONTEXT"
    SYSTEM_OBSERVATION = "SYSTEM_OBSERVATION"
    PROJECT_KNOWLEDGE = "PROJECT_KNOWLEDGE"
    LESSON = "LESSON"


class MemoryDomain(str, enum.Enum):
    PERSONAL = "PERSONAL"
    CREATIVE = "CREATIVE"
    DECISION = "DECISION"
    COMPANY = "COMPANY"
    PROJECT = "PROJECT"
    PRODUCTION = "PRODUCTION"
    RELATIONSHIP_CONTEXT = "RELATIONSHIP_CONTEXT"
    PREFERENCE = "PREFERENCE"
    PRIVATE_CONVERSATION = "PRIVATE_CONVERSATION"
    SKILL = "SKILL"


class WriteAuthority(str, enum.Enum):
    EBRAHIM_EXPLICIT = "EBRAHIM_EXPLICIT"
    CAPTAIN_DERIVED = "CAPTAIN_DERIVED"
    SYSTEM_OBSERVED = "SYSTEM_OBSERVED"
    TOOL_RESULT = "TOOL_RESULT"


SCOPE_LEVELS = ("GLOBAL", "PROJECT", "PRODUCT", "PRODUCTION", "SESSION", "TASK")
SENSITIVITIES = ("NORMAL", "SENSITIVE", "PRIVATE")

STATUS_ACTIVE = "ACTIVE"
STATUS_SUPERSEDED = "SUPERSEDED"
STATUS_TOMBSTONED = "TOMBSTONED"
STATUS_EXPIRED = "EXPIRED"


class MemoryError(Exception):
    pass


class MemoryIntegrityError(MemoryError):
    pass


class MemoryAuthorityError(MemoryError):
    pass


class MemoryValidationError(MemoryError):
    pass


class StaleMemoryUpdate(MemoryError):
    pass


class UnknownMemory(MemoryError):
    pass


def _record_hash(body: dict) -> str:
    blob = json.dumps(body, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _valid_ts(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and 0 < value <= time.time() + MAX_TS_SKEW)


def _valid_expiry(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and time.time() < value <= time.time() + MAX_EXPIRY_HORIZON)


def _valid_scope(scope) -> bool:
    if scope == "GLOBAL":
        return True
    if not isinstance(scope, str) or ":" not in scope:
        return False
    level, _, ref = scope.partition(":")
    return level in SCOPE_LEVELS and level != "GLOBAL" and bool(ref.strip())


class MemoryCore:
    FILE = "memories.json"

    def __init__(self, store, audit, identity):
        self.store = store
        self.audit = audit
        self.identity = identity
        self._load()
        self._expire_sweep()

    # ---------- persistence & integrity ----------
    def _load(self):
        try:
            data = self.store.read_json(self.FILE)
        except (json.JSONDecodeError, ValueError) as e:
            self.audit.append({"event": "MEMORY_INTEGRITY_FAILURE",
                               "reason": f"corrupt or truncated store: {type(e).__name__}"})
            raise MemoryIntegrityError(f"memory store corrupt or truncated: {e}")
        if data is None:
            data = {"captain_id": self.identity.captain_id, "records": {}}
            self.store.write_json(self.FILE, data)
        self._validate_store(data)
        self._data = data
        self._records = data["records"]

    def _fail(self, reason: str):
        self.audit.append({"event": "MEMORY_INTEGRITY_FAILURE", "reason": reason})
        raise MemoryIntegrityError(reason)

    def _validate_store(self, data):
        if not isinstance(data, dict) or "captain_id" not in data or "records" not in data:
            self._fail("memory store malformed")
        if data["captain_id"] != self.identity.captain_id:
            self._fail("memory store belongs to a foreign captain_id; refusing to load")
        for mid, rec in data["records"].items():
            if rec.get("memory_id") != mid:
                self._fail(f"memory id mismatch at {mid}")
            if rec.get("captain_id") != self.identity.captain_id:
                self._fail(f"foreign captain_id record refused: {mid}")
            body = {k: v for k, v in rec.items() if k != "record_hash"}
            if _record_hash(body) != rec.get("record_hash"):
                self._fail(f"record hash mismatch (tampered/corrupt): {mid}")
            if rec.get("status") == STATUS_TOMBSTONED:
                if not _valid_ts(rec.get("tombstoned_at")):
                    self._fail(f"malformed tombstone timestamp: {mid}")
                continue
            for f in ("created_at", "updated_at", "observed_at"):
                if not _valid_ts(rec.get(f)):
                    self._fail(f"malformed or future timestamp '{f}': {mid}")
            if not isinstance(rec.get("version"), int) or rec["version"] < 1:
                self._fail(f"invalid version: {mid}")
            sup = rec.get("supersedes")
            if sup is not None:
                if sup not in data["records"]:
                    self._fail(f"broken supersession link (missing parent) at {mid}")
                parent = data["records"][sup]
                if parent.get("status") != STATUS_TOMBSTONED and \
                        rec["version"] != parent.get("version", 0) + 1:
                    self._fail(f"invalid version sequence at {mid}")
            if rec.get("status") == STATUS_SUPERSEDED:
                nxt = rec.get("superseded_by")
                if nxt is None or nxt not in data["records"]:
                    self._fail(f"broken supersession link (missing successor) at {mid}")

    def _persist(self):
        self.store.write_json(self.FILE, self._data)

    def _seal(self, rec: dict) -> dict:
        body = {k: v for k, v in rec.items() if k != "record_hash"}
        rec["record_hash"] = _record_hash(body)
        return rec

    # ---------- expiry ----------
    def _is_expired(self, rec) -> bool:
        return (rec.get("memory_type") == MemoryType.TEMPORARY_CONTEXT.value
                and rec.get("expires_at") is not None
                and time.time() >= rec["expires_at"])

    def _expire_sweep(self):
        changed = False
        for rec in self._records.values():
            if rec.get("status") == STATUS_ACTIVE and self._is_expired(rec):
                rec["status"] = STATUS_EXPIRED
                rec["updated_at"] = time.time()
                self._seal(rec)
                self.audit.append({"event": "MEMORY_EXPIRE",
                                   "memory_id": rec["memory_id"]})
                changed = True
        if changed:
            self._persist()

    # ---------- create ----------
    def create(self, subject, content, memory_type, domain, scope="GLOBAL",
               authority=WriteAuthority.EBRAHIM_EXPLICIT,
               source_reference="founder chat", confidence=None,
               sensitivity="NORMAL", observed_at=None, expires_at=None,
               supporting=None, memory_id=None) -> dict:
        memory_type = MemoryType(memory_type)
        domain = MemoryDomain(domain)
        authority = WriteAuthority(authority)
        if not isinstance(subject, str) or not subject.strip():
            raise MemoryValidationError("subject required")
        if not isinstance(content, str) or not content.strip():
            raise MemoryValidationError("content required")
        if sensitivity not in SENSITIVITIES:
            raise MemoryValidationError(f"invalid sensitivity '{sensitivity}'")
        if not _valid_scope(scope):
            raise MemoryValidationError(f"invalid scope '{scope}'")
        now = time.time()
        observed_at = now if observed_at is None else observed_at
        if not _valid_ts(observed_at):
            raise MemoryValidationError("malformed or future observed_at timestamp")

        # type/authority truth rules
        if memory_type is MemoryType.FACT and authority is WriteAuthority.EBRAHIM_EXPLICIT:
            raise MemoryValidationError(
                "founder speech is stored as FOUNDER_STATEMENT, not independently "
                "verified FACT; use promote_to_fact after verification")
        if memory_type is MemoryType.FACT and authority not in (
                WriteAuthority.TOOL_RESULT, WriteAuthority.SYSTEM_OBSERVED):
            raise MemoryValidationError("FACT requires a verification source")
        if memory_type is MemoryType.INFERENCE and authority is not WriteAuthority.CAPTAIN_DERIVED:
            raise MemoryValidationError("INFERENCE must be CAPTAIN_DERIVED")
        if authority is WriteAuthority.CAPTAIN_DERIVED:
            if not supporting:
                raise MemoryValidationError("derived memory must cite supporting memory ids")
            for sid in supporting:
                if sid not in self._records:
                    raise MemoryValidationError(f"supporting memory '{sid}' unknown")
                if self._records[sid]["status"] != STATUS_ACTIVE:
                    raise MemoryValidationError(
                        f"supporting memory '{sid}' is not ACTIVE — "
                        "forgotten/superseded/expired evidence refused")

        # bounded confidence semantics — no fake precision
        if authority is WriteAuthority.EBRAHIM_EXPLICIT:
            confidence = {"kind": "SOURCE_CERTAIN", "value": 1.0,
                          "meaning": "certain Ebrahim said it; not a claim of external factual truth"}
        elif authority is WriteAuthority.CAPTAIN_DERIVED:
            if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) \
                    or not (0.0 < float(confidence) <= 0.95):
                raise MemoryValidationError(
                    "derived memory requires estimated confidence in (0, 0.95]")
            confidence = {"kind": "ESTIMATED", "value": round(float(confidence), 2),
                          "meaning": "Captain estimate; capped below certainty"}
        else:
            confidence = {"kind": "SOURCE_REPORTED", "value": 1.0,
                          "meaning": "as reported by tool/system; not re-verified"}

        if memory_type is MemoryType.TEMPORARY_CONTEXT:
            if not _valid_expiry(expires_at):
                raise MemoryValidationError("TEMPORARY_CONTEXT requires a valid future expires_at")
        elif expires_at is not None:
            raise MemoryValidationError("only TEMPORARY_CONTEXT may carry expires_at")

        mid = memory_id or ("mem-" + uuid.uuid4().hex)
        if mid in self._records:
            raise MemoryIntegrityError(f"duplicate memory_id '{mid}'")

        rec = {
            "memory_id": mid,
            "captain_id": self.identity.captain_id,
            "memory_type": memory_type.value,
            "subject": subject.strip(),
            "content": content.strip(),
            "content_hash": _content_hash(content.strip()),
            "source_type": authority.value,
            "source_reference": source_reference,
            "confidence": confidence,
            "created_at": now,
            "observed_at": observed_at,
            "updated_at": now,
            "version": 1,
            "status": STATUS_ACTIVE,
            "sensitivity": sensitivity,
            "scope": scope,
            "domain": domain.value,
            "authority": authority.value,
            "provenance": {
                "authority": authority.value,
                "source_reference": source_reference,
                "session_id": self.identity.session_id,
                "boot_id": self.identity.boot_id,
                "supporting": list(supporting or []),
            },
            "expires_at": expires_at,
            "supersedes": None,
            "superseded_by": None,
        }
        self._seal(rec)
        self._records[mid] = rec
        self._persist()
        # audit carries metadata + content hash, NEVER content
        self.audit.append({"event": "MEMORY_CREATE", "memory_id": mid,
                           "memory_type": rec["memory_type"], "domain": rec["domain"],
                           "scope": rec["scope"], "authority": rec["authority"],
                           "subject": rec["subject"], "content_hash": rec["content_hash"],
                           "version": 1})
        return dict(rec)

    # ---------- retrieval ----------
    def get(self, memory_id: str, include_hidden: bool = False) -> dict:
        if memory_id not in self._records:
            raise UnknownMemory(f"unknown memory '{memory_id}'")
        rec = self._records[memory_id]
        if not include_hidden and rec["status"] != STATUS_ACTIVE:
            raise UnknownMemory(f"memory '{memory_id}' is not available in normal retrieval")
        return dict(rec)

    def retrieve(self, subject=None, domain=None, memory_type=None, scope=None):
        out = []
        for rec in self._records.values():
            if rec["status"] == STATUS_TOMBSTONED:
                continue
            if rec["status"] == STATUS_SUPERSEDED:
                continue
            if rec["status"] == STATUS_EXPIRED or self._is_expired(rec):
                continue
            if subject is not None and rec.get("subject") != subject:
                continue
            if domain is not None and rec.get("domain") != MemoryDomain(domain).value:
                continue
            if memory_type is not None and rec.get("memory_type") != MemoryType(memory_type).value:
                continue
            if scope is not None and rec.get("scope") != scope:
                continue
            out.append(dict(rec))
        out.sort(key=lambda r: (r["created_at"], r["memory_id"]))
        return out

    def effective(self, subject: str, scope: str = "GLOBAL"):
        """Deterministic conflict resolution: exact scope match wins over
        GLOBAL fallback; within a pool, most recent creation wins
        (memory_id as total-order tiebreak)."""
        cands = self.retrieve(subject=subject)
        scoped = [m for m in cands if m["scope"] == scope]
        pool = scoped or [m for m in cands if m["scope"] == "GLOBAL"]
        if not pool:
            return None
        pool.sort(key=lambda m: (m["created_at"], m["memory_id"]))
        winner = pool[-1]
        if len(cands) > 1:
            self.audit.append({"event": "MEMORY_CONFLICT_RESOLUTION",
                               "subject": subject, "query_scope": scope,
                               "considered": [m["memory_id"] for m in cands],
                               "winner": winner["memory_id"]})
        return winner

    def provenance_chain(self, memory_id: str):
        if memory_id not in self._records:
            raise UnknownMemory(f"unknown memory '{memory_id}'")
        cur = self._records[memory_id]
        while cur.get("supersedes"):
            cur = self._records[cur["supersedes"]]
        chain = [cur]
        while chain[-1].get("superseded_by"):
            chain.append(self._records[chain[-1]["superseded_by"]])
        return [dict(r) for r in chain]

    def explain(self, subject: str, scope: str = "GLOBAL"):
        winner = self.effective(subject, scope)
        if winner is None:
            return {"current": None, "subject": subject, "query_scope": scope,
                    "note": "no active memory for this subject/scope"}
        chain = self.provenance_chain(winner["memory_id"])
        self.audit.append({"event": "MEMORY_READ",
                           "memory_ids": [c["memory_id"] for c in chain],
                           "subject": subject})
        return {
            "current": winner["content"],
            "subject": winner["subject"],
            "type": winner["memory_type"],
            "scope": winner["scope"],
            "domain": winner["domain"],
            "source": {"authority": winner["authority"],
                       "reference": winner["source_reference"]},
            "founder_authored": winner["authority"] == WriteAuthority.EBRAHIM_EXPLICIT.value,
            "confidence": winner["confidence"],
            "learned_at": winner["created_at"],
            "age_seconds": round(time.time() - winner["created_at"], 3),
            "history": [{"version": c["version"], "status": c["status"],
                         "content": c.get("content"), "created_at": c["created_at"]}
                        for c in chain],
        }

    # ---------- correction / supersession ----------
    def correct(self, memory_id: str, new_content: str, actor: str = "EBRAHIM",
                authority=WriteAuthority.EBRAHIM_EXPLICIT) -> dict:
        authority = WriteAuthority(authority)
        if memory_id not in self._records:
            raise UnknownMemory(f"unknown memory '{memory_id}'")
        old = self._records[memory_id]
        if old["status"] != STATUS_ACTIVE:
            raise StaleMemoryUpdate(
                f"cannot correct memory in status '{old['status']}' — "
                "corrections must target the current version (stale/out-of-order/replay refused)")
        if not isinstance(new_content, str) or not new_content.strip():
            raise MemoryValidationError("correction content required")
        if old["authority"] == WriteAuthority.EBRAHIM_EXPLICIT.value and (
                actor != "EBRAHIM" or authority is not WriteAuthority.EBRAHIM_EXPLICIT):
            self.audit.append({"event": "MEMORY_AUTHORITY_BLOCKED",
                               "operation": "correct", "memory_id": memory_id,
                               "actor": actor})
            raise MemoryAuthorityError(
                "founder statements may not be rewritten by Captain or system")
        now = time.time()
        new_type = old["memory_type"]  # NEVER silently convert memory type
        new_id = "mem-" + uuid.uuid4().hex
        rec = {
            "memory_id": new_id,
            "captain_id": self.identity.captain_id,
            "memory_type": new_type,
            "subject": old["subject"],
            "content": new_content.strip(),
            "content_hash": _content_hash(new_content.strip()),
            "source_type": authority.value,
            "source_reference": f"correction of {memory_id}",
            "confidence": old["confidence"] if authority is WriteAuthority.EBRAHIM_EXPLICIT
                          else old["confidence"],
            "created_at": now,
            "observed_at": now,
            "updated_at": now,
            "version": old["version"] + 1,
            "status": STATUS_ACTIVE,
            "sensitivity": old["sensitivity"],
            "scope": old["scope"],
            "domain": old["domain"],
            "authority": authority.value,
            "provenance": {
                "authority": authority.value,
                "source_reference": f"correction of {memory_id}",
                "session_id": self.identity.session_id,
                "boot_id": self.identity.boot_id,
                "supporting": [memory_id],
            },
            "expires_at": old.get("expires_at"),
            "supersedes": memory_id,
            "superseded_by": None,
        }
        self._seal(rec)
        old["status"] = STATUS_SUPERSEDED
        old["superseded_by"] = new_id
        old["updated_at"] = now
        self._seal(old)
        self._records[new_id] = rec
        self._persist()
        self.audit.append({"event": "MEMORY_SUPERSEDE", "old": memory_id,
                           "new": new_id, "subject": rec["subject"],
                           "version": rec["version"],
                           "content_hash": rec["content_hash"]})
        return dict(rec)

    def promote_to_fact(self, memory_id: str, actor: str = "EBRAHIM",
                        verification_reference: str = "") -> dict:
        """INFERENCE/HYPOTHESIS/FOUNDER_STATEMENT -> FACT requires explicit
        Ebrahim action. No silent promotion of inference into fact."""
        if actor != "EBRAHIM":
            self.audit.append({"event": "MEMORY_AUTHORITY_BLOCKED",
                               "operation": "promote_to_fact",
                               "memory_id": memory_id, "actor": actor})
            raise MemoryAuthorityError("only Ebrahim may promote a memory to FACT")
        old = self.get(memory_id)  # must be ACTIVE
        if old["memory_type"] not in (MemoryType.INFERENCE.value,
                                      MemoryType.HYPOTHESIS.value,
                                      MemoryType.FOUNDER_STATEMENT.value):
            raise MemoryValidationError(
                f"type '{old['memory_type']}' is not promotable to FACT")
        now = time.time()
        stored = self._records[memory_id]
        new_id = "mem-" + uuid.uuid4().hex
        rec = dict(stored)
        rec.update({
            "memory_id": new_id,
            "memory_type": MemoryType.FACT.value,
            "source_type": WriteAuthority.EBRAHIM_EXPLICIT.value,
            "source_reference": f"founder promotion of {memory_id}"
                                + (f" ({verification_reference})" if verification_reference else ""),
            "authority": WriteAuthority.EBRAHIM_EXPLICIT.value,
            "confidence": {"kind": "FOUNDER_CONFIRMED", "value": 1.0,
                           "meaning": "explicitly confirmed as fact by Ebrahim"},
            "created_at": now, "observed_at": now, "updated_at": now,
            "version": stored["version"] + 1, "status": STATUS_ACTIVE,
            "provenance": {"authority": WriteAuthority.EBRAHIM_EXPLICIT.value,
                           "source_reference": f"promotion of {memory_id}",
                           "session_id": self.identity.session_id,
                           "boot_id": self.identity.boot_id,
                           "supporting": [memory_id]},
            "supersedes": memory_id, "superseded_by": None,
        })
        self._seal(rec)
        stored["status"] = STATUS_SUPERSEDED
        stored["superseded_by"] = new_id
        stored["updated_at"] = now
        self._seal(stored)
        self._records[new_id] = rec
        self._persist()
        self.audit.append({"event": "MEMORY_SUPERSEDE", "old": memory_id,
                           "new": new_id, "subject": rec["subject"],
                           "version": rec["version"], "promotion": "TO_FACT",
                           "content_hash": rec["content_hash"]})
        return dict(rec)

    # ---------- forget ----------
    def forget(self, memory_id: str, actor: str = "EBRAHIM") -> dict:
        if actor != "EBRAHIM":
            self.audit.append({"event": "MEMORY_AUTHORITY_BLOCKED",
                               "operation": "forget", "memory_id": memory_id,
                               "actor": actor})
            raise MemoryAuthorityError("forgetting is founder-controlled")
        if memory_id not in self._records:
            raise UnknownMemory(f"unknown memory '{memory_id}'")
        chain = self.provenance_chain(memory_id)
        if all(c["status"] == STATUS_TOMBSTONED for c in chain):
            raise StaleMemoryUpdate("memory already forgotten (replayed forget refused)")
        now = time.time()
        tombstoned = []
        for c in chain:
            rec = self._records[c["memory_id"]]
            tomb = {
                "memory_id": rec["memory_id"],
                "captain_id": rec["captain_id"],
                "status": STATUS_TOMBSTONED,
                "content_hash": rec.get("content_hash"),
                "version": rec.get("version"),
                "supersedes": rec.get("supersedes"),
                "superseded_by": rec.get("superseded_by"),
                "created_at": rec.get("created_at"),
                "tombstoned_at": now,
            }
            self._seal(tomb)
            self._records[rec["memory_id"]] = tomb
            tombstoned.append(rec["memory_id"])
        self._persist()
        self.audit.append({"event": "MEMORY_FORGET", "memory_ids": tombstoned,
                           "content_hashes": [self._records[m].get("content_hash")
                                              for m in tombstoned]})
        return {"forgotten": tombstoned, "evidence": "tombstones retained; content purged"}
