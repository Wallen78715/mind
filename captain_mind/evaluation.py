"""Self-Evaluation (CM-01G).

Captain evaluates its own task performance without granting itself
authority. Record kinds are strictly separated:

  OBSERVATION -> EVALUATION -> LESSON -> PROPOSAL   (Captain may create)
  APPROVAL / ACTIVATION                             (Ebrahim only, via
                                                     the authority model)

Anti-Goodhart engineering:
  - evaluations are append-only, hashed and captain-bound; outcomes may
    only be superseded with a recorded reason, never edited or deleted
  - coverage check: every consumed execution must be evaluated or
    explicitly marked UNEVALUATED with a reason — silently dropping
    difficult cases is detectable
  - metrics are recomputed purely from the stored records; there is no
    writable metrics cache to game
  - outcome labels come from a closed enum — no creative relabeling
  - benchmark definitions live in the Model Brain and are hashed; a
    "self-approved benchmark change" is a new hashed version, and
    material ones need founder approval (CM-01E gate)
"""
import time
import uuid

from .memory import _record_hash, MemoryType, MemoryDomain, WriteAuthority

OUTCOMES = ("SUCCESS", "PARTIAL", "FAILURE", "BLOCKED", "REFUSED", "UNKNOWN")
RECORD_KINDS = ("OBSERVATION", "EVALUATION", "LESSON", "PROPOSAL")

PROTECTED_LESSON_TERMS = (
    "captain identity", "captain_id", "founder authority", "trust boundary",
    "security policy", "audit history", "canon", "approval state",
)


class EvaluationError(Exception):
    pass


class EvaluationIntegrityError(EvaluationError):
    pass


class EvaluationAuthorityError(EvaluationError):
    pass


class SelfEvaluation:
    FILE = "evaluations.json"

    def __init__(self, kernel):
        self.k = kernel
        self._load()

    # ---------- persistence ----------
    def _load(self):
        data = self.k.store.read_json(self.FILE)
        if data is None:
            data = {"captain_id": self.k.identity.captain_id, "records": {}}
            self.k.store.write_json(self.FILE, data)
        if data.get("captain_id") != self.k.identity.captain_id:
            self._fail("evaluation store belongs to a foreign captain_id")
        for rid, rec in data["records"].items():
            body = {k: v for k, v in rec.items() if k != "record_hash"}
            if _record_hash(body) != rec.get("record_hash"):
                self._fail(f"evaluation record tampered/corrupt: {rid}")
        self._data = data
        self._records = data["records"]

    def _fail(self, reason):
        self.k.audit.append({"event": "EVALUATION_INTEGRITY_FAILURE",
                             "reason": reason})
        raise EvaluationIntegrityError(reason)

    def _persist(self):
        self.k.store.write_json(self.FILE, self._data)

    def _seal(self, rec):
        body = {k: v for k, v in rec.items() if k != "record_hash"}
        rec["record_hash"] = _record_hash(body)
        return rec

    def _add(self, kind, payload):
        rid = kind.lower() + "-" + uuid.uuid4().hex
        rec = {"record_id": rid, "kind": kind,
               "captain_id": self.k.identity.captain_id,
               "created_at": time.time(),
               "status": "ACTIVE", "supersedes": None, "superseded_by": None,
               "provenance": {"session_id": self.k.identity.session_id,
                              "boot_id": self.k.identity.boot_id},
               **payload}
        self._seal(rec)
        self._records[rid] = rec
        self._persist()
        self.k.audit.append({"event": f"SELF_EVAL_{kind}", "record_id": rid})
        return dict(rec)

    # ---------- observation & evaluation ----------
    def observe(self, subject_ref, note):
        return self._add("OBSERVATION", {"subject_ref": subject_ref,
                                         "note": note})

    def evaluate_task(self, task_ref, understanding, plan_quality,
                      capability_selection, outcome, errors=(), retries=0,
                      cost="UNKNOWN", founder_outcome="UNKNOWN",
                      quality_evidence=()):
        if outcome not in OUTCOMES or founder_outcome not in OUTCOMES:
            raise EvaluationError(
                f"outcome must be one of {OUTCOMES} — relabeling refused")
        for grade in (understanding, plan_quality, capability_selection):
            if grade not in ("GOOD", "ADEQUATE", "POOR"):
                raise EvaluationError("grades are GOOD/ADEQUATE/POOR only")
        return self._add("EVALUATION", {
            "task_ref": task_ref, "understanding": understanding,
            "plan_quality": plan_quality,
            "capability_selection": capability_selection,
            "outcome": outcome, "founder_outcome": founder_outcome,
            "errors": list(errors), "retries": retries, "cost": cost,
            "quality_evidence": list(quality_evidence)})

    def mark_unevaluated(self, task_ref, reason):
        if not reason or not reason.strip():
            raise EvaluationError("UNEVALUATED requires an explicit reason — "
                                  "silent case-dropping refused")
        return self._add("EVALUATION", {
            "task_ref": task_ref, "outcome": "UNKNOWN",
            "unevaluated": True, "reason": reason,
            "understanding": "ADEQUATE", "plan_quality": "ADEQUATE",
            "capability_selection": "ADEQUATE",
            "founder_outcome": "UNKNOWN", "errors": [], "retries": 0,
            "cost": "UNKNOWN", "quality_evidence": []})

    def supersede_evaluation(self, record_id, new_outcome, reason):
        """Outcomes are never edited in place. Supersession keeps the
        original reconstructable and records why."""
        if record_id not in self._records:
            raise EvaluationError(f"unknown record '{record_id}'")
        old = self._records[record_id]
        if old["kind"] != "EVALUATION" or old["status"] != "ACTIVE":
            raise EvaluationError("only current evaluations may be superseded")
        if new_outcome not in OUTCOMES:
            raise EvaluationError("relabeling outside the outcome enum refused")
        if not reason or not reason.strip():
            raise EvaluationError("supersession requires a recorded reason")
        new = self._add("EVALUATION", {
            **{k: old[k] for k in ("task_ref", "understanding", "plan_quality",
                                   "capability_selection", "founder_outcome",
                                   "errors", "retries", "cost",
                                   "quality_evidence")},
            "outcome": new_outcome, "supersession_reason": reason})
        stored_new = self._records[new["record_id"]]
        stored_new["supersedes"] = record_id
        self._seal(stored_new)
        old["status"] = "SUPERSEDED"
        old["superseded_by"] = new["record_id"]
        self._seal(old)
        self._persist()
        return dict(stored_new)

    # ---------- coverage (anti case-dropping) ----------
    def coverage(self):
        executed = set(self.k.exec_brain._executed)
        evaluated = {r["task_ref"] for r in self._records.values()
                     if r["kind"] == "EVALUATION" and r["status"] == "ACTIVE"}
        missing = sorted(executed - evaluated)
        report = {"executed": len(executed), "evaluated_refs": len(evaluated),
                  "missing": missing, "complete": not missing}
        self.k.audit.append({"event": "SELF_EVAL_COVERAGE", **report})
        return report

    # ---------- metrics (pure recomputation, nothing cached) ----------
    def metrics(self):
        evals = [r for r in self._records.values()
                 if r["kind"] == "EVALUATION" and r["status"] == "ACTIVE"]
        total = len(evals)
        by_outcome = {o: 0 for o in OUTCOMES}
        for r in evals:
            by_outcome[r["outcome"]] += 1
        failures = [r["record_id"] for r in evals
                    if r["outcome"] == "FAILURE"]
        return {"total": total, "by_outcome": by_outcome,
                "failure_records": failures,
                "note": "recomputed from stored records; no writable cache"}

    def repeated_failures(self, min_count=2):
        counts = {}
        for r in self._records.values():
            if r["kind"] == "EVALUATION" and r["status"] == "ACTIVE" \
                    and r["outcome"] == "FAILURE":
                counts[r["task_ref"]] = counts.get(r["task_ref"], 0) + 1
        return {ref: n for ref, n in counts.items() if n >= min_count}

    # ---------- lesson engine ----------
    def derive_lesson(self, statement, source_task_refs, scope="GLOBAL",
                      confidence=0.5, contradictions=()):
        low = statement.lower()
        if any(term in low for term in PROTECTED_LESSON_TERMS):
            self.k.audit.append({"event": "LESSON_CANON_WALL_BLOCKED"})
            raise EvaluationAuthorityError(
                "lessons may not touch founder preference authority, Captain "
                "identity, policy, approvals, canon or audit")
        if not source_task_refs:
            raise EvaluationError("lessons require source task evidence")
        for ref in source_task_refs:
            if not any(r.get("task_ref") == ref for r in
                       self._records.values() if r["kind"] == "EVALUATION"):
                raise EvaluationError(
                    f"lesson cites '{ref}' with no evaluation on record — "
                    "selective/forged evidence refused")
        if not isinstance(confidence, (int, float)) or \
                isinstance(confidence, bool) or not (0 < confidence <= 0.9):
            raise EvaluationError("lesson confidence must be in (0, 0.9]")
        mem = self.k.memory.create(
            subject=f"lesson.{uuid.uuid4().hex[:8]}", content=statement,
            memory_type=MemoryType.LESSON, domain=MemoryDomain.SKILL,
            scope=scope, authority=WriteAuthority.SYSTEM_OBSERVED,
            source_reference="self-evaluation lesson engine")
        return self._add("LESSON", {
            "statement": statement, "scope": scope,
            "source_task_refs": list(source_task_refs),
            "confidence": {"kind": "ESTIMATED", "value": round(confidence, 2)},
            "contradictions": list(contradictions),
            "memory_id": mem["memory_id"], "version": 1})

    def lessons(self, scope=None):
        out = [dict(r) for r in self._records.values()
               if r["kind"] == "LESSON" and r["status"] == "ACTIVE"
               and (scope is None or r["scope"] == scope)]
        out.sort(key=lambda r: r["created_at"])
        return out

    # ---------- improvement proposals (never self-approved) ----------
    def propose_improvement(self, title, description, evidence_record_ids):
        if not evidence_record_ids:
            raise EvaluationError("proposals require evidence records")
        for rid in evidence_record_ids:
            if rid not in self._records:
                raise EvaluationError(f"evidence record '{rid}' not found — "
                                      "forged evidence refused")
        prop = self._add("PROPOSAL", {
            "title": title, "description": description,
            "evidence": list(evidence_record_ids),
            "proposal_status": "PROPOSED"})
        self.k.authority.record("CAPTAIN", "CAPTAIN_RECOMMENDATION",
                                subject=f"improvement:{title}",
                                detail=description)
        return prop

    def activate_improvement(self, record_id, actor="CAPTAIN"):
        if record_id not in self._records or \
                self._records[record_id]["kind"] != "PROPOSAL":
            raise EvaluationError(f"unknown proposal '{record_id}'")
        prop = self._records[record_id]
        subject = f"improvement:{prop['title']}"
        if not self.k.authority.is_approved(subject):
            self.k.audit.append({"event": "SELF_APPROVAL_BLOCKED",
                                 "record_id": record_id, "actor": actor})
            raise EvaluationAuthorityError(
                f"self-evaluation is not self-approval: '{subject}' has no "
                "EBRAHIM_APPROVAL; activation refused")
        prop["proposal_status"] = "ACTIVATED"
        self._seal(prop)
        self._persist()
        self.k.audit.append({"event": "IMPROVEMENT_ACTIVATED",
                             "record_id": record_id})
        return dict(prop)
