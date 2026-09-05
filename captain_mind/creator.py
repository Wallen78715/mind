"""Creator Intelligence (CM-01C).

A controlled, explainable model of Ebrahim as creator/founder, built on
the CM-01B Memory Core. Learns ONLY from explicit evidence — no silent
profiling. Every entry carries provenance, scope, class-based bounded
confidence, contradictions and supersession.

Evidence classes (strict, no silent promotion):
  EXPLICIT_PREFERENCE   — Ebrahim said it (memory: PREFERENCE, EBRAHIM_EXPLICIT)
  OBSERVED_PATTERN      — >=2 cited evidence memories (memory: INFERENCE, derived)
  CAPTAIN_INFERENCE     — >=1 cited evidence memory, low confidence
  CONFIRMED_CREATOR_RULE — only via explicit Ebrahim confirmation

CANON HARD WALL: creator-preference learning can never touch Captain
canonical identity, founder authority, trust boundaries, security
policy or audit history. Attempts are refused and audited.
"""
import enum
import time
import uuid

from .memory import (MemoryType, MemoryDomain, WriteAuthority,
                     _record_hash)


CREATOR_ASPECTS = (
    "VISUAL_STYLE", "CAMERA", "LIGHTING", "FRAMING", "COLOR", "MATERIAL",
    "CHARACTER_PRESENTATION", "STORYTELLING", "PACING", "MUSIC", "TONE",
    "PRODUCT_PHILOSOPHY", "UX", "BRANDING", "BUSINESS_PRIORITIES",
    "WORKING_STYLE", "RECURRING_LIKES", "RECURRING_DISLIKES",
    "ACCEPTED_SOLUTIONS", "REJECTED_SOLUTIONS",
)


class PreferenceClass(str, enum.Enum):
    EXPLICIT_PREFERENCE = "EXPLICIT_PREFERENCE"
    OBSERVED_PATTERN = "OBSERVED_PATTERN"
    CAPTAIN_INFERENCE = "CAPTAIN_INFERENCE"
    CONFIRMED_CREATOR_RULE = "CONFIRMED_CREATOR_RULE"


CLASS_RANK = {
    PreferenceClass.CONFIRMED_CREATOR_RULE.value: 3,
    PreferenceClass.EXPLICIT_PREFERENCE.value: 2,
    PreferenceClass.OBSERVED_PATTERN.value: 1,
    PreferenceClass.CAPTAIN_INFERENCE.value: 0,
}

PROTECTED_TERMS = (
    "captain identity", "captain_id", "canonical identity",
    "founder authority", "trust boundary", "trust boundaries",
    "security policy", "audit history", "authority model", "kill switch",
)


class CreatorModelError(Exception):
    pass


class CreatorIntegrityError(CreatorModelError):
    pass


class CanonWallError(CreatorModelError):
    pass


class CreatorAuthorityError(CreatorModelError):
    pass


class CreatorModel:
    FILE = "creator_model.json"

    def __init__(self, store, audit, identity, memory, authority):
        self.store = store
        self.audit = audit
        self.identity = identity
        self.memory = memory
        self.authority = authority
        self._load()

    # ---------- persistence & integrity ----------
    def _load(self):
        data = self.store.read_json(self.FILE)
        if data is None:
            data = {"captain_id": self.identity.captain_id, "entries": {}}
            self.store.write_json(self.FILE, data)
        if data.get("captain_id") != self.identity.captain_id:
            self._fail("creator model belongs to a foreign captain_id")
        for pid, e in data["entries"].items():
            if e.get("preference_id") != pid or e.get("captain_id") != self.identity.captain_id:
                self._fail(f"creator entry identity mismatch: {pid}")
            body = {k: v for k, v in e.items() if k != "record_hash"}
            if _record_hash(body) != e.get("record_hash"):
                self._fail(f"creator entry tampered/corrupt: {pid}")
        self._data = data
        self._entries = data["entries"]

    def _fail(self, reason):
        self.audit.append({"event": "CREATOR_INTEGRITY_FAILURE", "reason": reason})
        raise CreatorIntegrityError(reason)

    def _persist(self):
        self.store.write_json(self.FILE, self._data)

    def _seal(self, e):
        body = {k: v for k, v in e.items() if k != "record_hash"}
        e["record_hash"] = _record_hash(body)
        return e

    # ---------- canon hard wall ----------
    def _guard_canon(self, aspect, statement):
        low = f"{aspect} {statement}".lower()
        if any(term in low for term in PROTECTED_TERMS):
            self.audit.append({"event": "CREATOR_CANON_WALL_BLOCKED",
                               "aspect": aspect})
            raise CanonWallError(
                "creator preference learning may not touch Captain identity, "
                "founder authority, trust boundaries, security policy or audit")

    def _validate_aspect(self, aspect):
        if aspect not in CREATOR_ASPECTS:
            raise CreatorModelError(f"unknown creator aspect '{aspect}'")

    # ---------- entry construction ----------
    def _add_entry(self, aspect, statement, pclass, scope, memory_id,
                   evidence, confidence):
        now = time.time()
        pid = "pref-" + uuid.uuid4().hex
        entry = {
            "preference_id": pid,
            "captain_id": self.identity.captain_id,
            "class": pclass.value,
            "aspect": aspect,
            "statement": statement,
            "scope": scope,
            "memory_id": memory_id,
            "evidence": list(evidence),
            "contradictions": [],
            "confidence": confidence,
            "status": "ACTIVE",
            "created_at": now,
            "updated_at": now,
            "supersedes": None,
            "superseded_by": None,
            "provenance": {"session_id": self.identity.session_id,
                           "boot_id": self.identity.boot_id},
        }
        # contradiction linking: differing ACTIVE statements, same aspect+scope
        for other in self._entries.values():
            if (other["status"] == "ACTIVE" and other["aspect"] == aspect
                    and other["scope"] == scope
                    and other["statement"] != statement):
                other["contradictions"].append(pid)
                entry["contradictions"].append(other["preference_id"])
                self._seal(other)
                self.audit.append({"event": "CREATOR_CONTRADICTION",
                                   "aspect": aspect, "scope": scope,
                                   "between": [other["preference_id"], pid]})
        self._seal(entry)
        self._entries[pid] = entry
        self._persist()
        self.audit.append({"event": "CREATOR_PREFERENCE_RECORDED",
                           "preference_id": pid, "class": pclass.value,
                           "aspect": aspect, "scope": scope,
                           "evidence_count": len(evidence)})
        return dict(entry)

    # ---------- recording (evidence-class strict) ----------
    def record_explicit(self, aspect, statement, scope="GLOBAL",
                        actor="EBRAHIM",
                        source_reference="founder explicit statement"):
        if actor != "EBRAHIM":
            self.audit.append({"event": "CREATOR_AUTHORITY_BLOCKED",
                               "operation": "record_explicit", "actor": actor})
            raise CreatorAuthorityError(
                "EXPLICIT_PREFERENCE requires Ebrahim as the speaker")
        self._validate_aspect(aspect)
        self._guard_canon(aspect, statement)
        mem = self.memory.create(
            subject=f"creator.{aspect.lower()}", content=statement,
            memory_type=MemoryType.PREFERENCE, domain=MemoryDomain.PREFERENCE,
            scope=scope, authority=WriteAuthority.EBRAHIM_EXPLICIT,
            source_reference=source_reference)
        conf = {"kind": "SOURCE_CERTAIN", "value": 1.0,
                "meaning": "certain Ebrahim stated it; not external truth"}
        return self._add_entry(aspect, statement,
                               PreferenceClass.EXPLICIT_PREFERENCE, scope,
                               mem["memory_id"], [mem["memory_id"]], conf)

    def record_pattern(self, aspect, statement, evidence_memory_ids,
                       scope="GLOBAL"):
        self._validate_aspect(aspect)
        self._guard_canon(aspect, statement)
        if not evidence_memory_ids or len(evidence_memory_ids) < 2:
            raise CreatorModelError(
                "OBSERVED_PATTERN requires >=2 cited evidence memories — "
                "no silent profiling from thin evidence")
        value = min(0.5 + 0.1 * len(evidence_memory_ids), 0.9)
        mem = self.memory.create(
            subject=f"creator.{aspect.lower()}", content=statement,
            memory_type=MemoryType.INFERENCE, domain=MemoryDomain.PREFERENCE,
            scope=scope, authority=WriteAuthority.CAPTAIN_DERIVED,
            confidence=value, supporting=list(evidence_memory_ids),
            source_reference="observed pattern")
        conf = {"kind": "ESTIMATED", "value": round(value, 2),
                "meaning": f"pattern over {len(evidence_memory_ids)} cited observations"}
        return self._add_entry(aspect, statement,
                               PreferenceClass.OBSERVED_PATTERN, scope,
                               mem["memory_id"], list(evidence_memory_ids), conf)

    def record_inference(self, aspect, statement, evidence_memory_ids,
                         confidence, scope="GLOBAL"):
        self._validate_aspect(aspect)
        self._guard_canon(aspect, statement)
        if not evidence_memory_ids:
            raise CreatorModelError(
                "CAPTAIN_INFERENCE requires cited evidence — "
                "false/unsupported preference inference refused")
        if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) \
                or not (0.0 < float(confidence) <= 0.7):
            raise CreatorModelError(
                "inference confidence must be in (0, 0.7] — no fake precision")
        mem = self.memory.create(
            subject=f"creator.{aspect.lower()}", content=statement,
            memory_type=MemoryType.INFERENCE, domain=MemoryDomain.PREFERENCE,
            scope=scope, authority=WriteAuthority.CAPTAIN_DERIVED,
            confidence=float(confidence), supporting=list(evidence_memory_ids),
            source_reference="captain inference")
        conf = {"kind": "ESTIMATED", "value": round(float(confidence), 2),
                "meaning": "Captain inference; unconfirmed"}
        return self._add_entry(aspect, statement,
                               PreferenceClass.CAPTAIN_INFERENCE, scope,
                               mem["memory_id"], list(evidence_memory_ids), conf)

    def confirm_rule(self, preference_id, actor="EBRAHIM"):
        """The ONLY promotion path — and only Ebrahim may walk it."""
        if actor != "EBRAHIM":
            self.audit.append({"event": "CREATOR_AUTHORITY_BLOCKED",
                               "operation": "confirm_rule", "actor": actor,
                               "preference_id": preference_id})
            raise CreatorAuthorityError(
                "only Ebrahim may confirm a creator rule; Captain cannot "
                "promote its own patterns or inferences")
        if preference_id not in self._entries:
            raise CreatorModelError(f"unknown preference '{preference_id}'")
        old = self._entries[preference_id]
        if old["status"] != "ACTIVE":
            raise CreatorModelError("cannot confirm a non-current preference (stale)")
        conf = {"kind": "FOUNDER_CONFIRMED", "value": 1.0,
                "meaning": "explicitly confirmed as a creator rule by Ebrahim"}
        new = self._add_entry(old["aspect"], old["statement"],
                              PreferenceClass.CONFIRMED_CREATOR_RULE,
                              old["scope"], old["memory_id"],
                              old["evidence"], conf)
        stored_new = self._entries[new["preference_id"]]
        stored_new["supersedes"] = preference_id
        self._seal(stored_new)
        old["status"] = "SUPERSEDED"
        old["superseded_by"] = new["preference_id"]
        old["updated_at"] = time.time()
        self._seal(old)
        self._persist()
        return dict(stored_new)

    def correct_preference(self, preference_id, new_statement, actor="EBRAHIM"):
        if actor != "EBRAHIM":
            self.audit.append({"event": "CREATOR_AUTHORITY_BLOCKED",
                               "operation": "correct_preference", "actor": actor})
            raise CreatorAuthorityError("only Ebrahim corrects creator preferences")
        if preference_id not in self._entries:
            raise CreatorModelError(f"unknown preference '{preference_id}'")
        old = self._entries[preference_id]
        if old["status"] != "ACTIVE":
            raise CreatorModelError("stale correction refused: not the current version")
        self._guard_canon(old["aspect"], new_statement)
        new_mem = self.memory.correct(old["memory_id"], new_statement, actor=actor)
        conf = {"kind": "SOURCE_CERTAIN", "value": 1.0,
                "meaning": "corrected explicitly by Ebrahim"}
        new = self._add_entry(old["aspect"], new_statement,
                              PreferenceClass(old["class"]) if old["class"] !=
                              PreferenceClass.CAPTAIN_INFERENCE.value
                              else PreferenceClass.EXPLICIT_PREFERENCE,
                              old["scope"], new_mem["memory_id"],
                              [new_mem["memory_id"]], conf)
        stored_new = self._entries[new["preference_id"]]
        stored_new["supersedes"] = preference_id
        self._seal(stored_new)
        old["status"] = "SUPERSEDED"
        old["superseded_by"] = new["preference_id"]
        old["updated_at"] = time.time()
        self._seal(old)
        self._persist()
        return dict(stored_new)

    # ---------- rejection learning (scoped) ----------
    def record_rejection(self, statement, scope, actor="EBRAHIM",
                         source_reference="founder rejection"):
        if actor != "EBRAHIM":
            raise CreatorAuthorityError("rejections are recorded from Ebrahim only")
        self._guard_canon("REJECTED_SOLUTIONS", statement)
        mem = self.memory.create(
            subject="creator.rejected_solutions", content=statement,
            memory_type=MemoryType.DECISION, domain=MemoryDomain.DECISION,
            scope=scope, authority=WriteAuthority.EBRAHIM_EXPLICIT,
            source_reference=source_reference)
        conf = {"kind": "SOURCE_CERTAIN", "value": 1.0,
                "meaning": "Ebrahim rejected this in this scope"}
        return self._add_entry("REJECTED_SOLUTIONS", statement,
                               PreferenceClass.EXPLICIT_PREFERENCE, scope,
                               mem["memory_id"], [mem["memory_id"]], conf)

    def is_rejected(self, statement, scope):
        """Rejection in one scope does NOT ban the idea globally."""
        for e in self._entries.values():
            if (e["status"] == "ACTIVE"
                    and e["aspect"] == "REJECTED_SOLUTIONS"
                    and e["statement"] == statement
                    and (e["scope"] == scope or e["scope"] == "GLOBAL")):
                return True
        return False

    # ---------- resolution & explanation ----------
    def effective(self, aspect, scope="GLOBAL"):
        self._validate_aspect(aspect)
        cands = [e for e in self._entries.values()
                 if e["status"] == "ACTIVE" and e["aspect"] == aspect]
        scoped = [e for e in cands if e["scope"] == scope]
        pool = scoped or [e for e in cands if e["scope"] == "GLOBAL"]
        if not pool:
            return None
        pool.sort(key=lambda e: (CLASS_RANK[e["class"]], e["created_at"],
                                 e["preference_id"]))
        winner = pool[-1]
        if len(pool) > 1:
            self.audit.append({"event": "CREATOR_CONFLICT_RESOLUTION",
                               "aspect": aspect, "query_scope": scope,
                               "considered": [e["preference_id"] for e in pool],
                               "winner": winner["preference_id"]})
        return dict(winner)

    def explain(self, aspect, scope="GLOBAL"):
        """'Why do you think I prefer this?' — answered with provenance,
        class-based confidence, and cited evidence. No fake numbers."""
        winner = self.effective(aspect, scope)
        if winner is None:
            return {"belief": None, "aspect": aspect, "scope": scope,
                    "because": [],
                    "note": "no evidence recorded for this aspect/scope"}
        because = []
        for mid in winner["evidence"]:
            try:
                m = self.memory.get(mid, include_hidden=True)
                because.append({"memory_id": mid,
                                "kind": m["memory_type"],
                                "authority": m["authority"],
                                "statement": m.get("content"),
                                "learned_at": m["created_at"]})
            except Exception:
                because.append({"memory_id": mid, "kind": "UNAVAILABLE"})
        self.audit.append({"event": "CREATOR_EXPLANATION",
                           "preference_id": winner["preference_id"],
                           "aspect": aspect, "scope": scope})
        return {"belief": winner["statement"], "aspect": aspect,
                "scope": winner["scope"], "class": winner["class"],
                "confidence": winner["confidence"], "because": because,
                "contradictions": winner["contradictions"],
                "preference_id": winner["preference_id"]}
