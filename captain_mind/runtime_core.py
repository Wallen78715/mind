"""CM-02G — Captain Operational Runtime (durable core).

TIME, SCHEDULES, RETRIES, CONDITIONS, QUEUES, WORKERS, PROVIDERS,
PREVIOUS SUCCESSES, PERSISTENCE AND BACKGROUND EXECUTION DO NOT
CREATE AUTHORITY (§009). The runtime keeps authorized work alive; it
never decides founder approval, company authority, child permissions,
identity, IP, publication or credentials (§018). Every material work
item carries a reconstructable authority/provenance chain (§014-§015)
and is revalidated at the execution boundary because TIME OF CHECK !=
TIME OF USE (§121-§128). READY != RUNNING != SUCCESS != BUSINESS
OUTCOME (§022-§024). Attempts are immutable history (§026-§029);
UNKNOWN_EXECUTION is first-class and is reconciled, never laundered
(§040-§043). No general exactly-once external execution is claimed:
at-least-once + idempotent effect + reconciliation (§048).
"""
import hashlib
import json
import time
import uuid

WORK_STATES = ("CREATED", "VALIDATING", "WAITING_AUTHORITY",
               "WAITING_CAPABILITY", "WAITING_DEPENDENCY",
               "WAITING_CONDITION", "WAITING_TIME", "READY", "LEASED",
               "RUNNING", "VERIFYING", "SUCCEEDED",
               "SUCCEEDED_WITH_LIMITATION", "FAILED_RETRYABLE",
               "FAILED_FINAL", "BLOCKED", "PAUSED",
               "CANCEL_REQUESTED", "CANCELLED", "COMPENSATING",
               "COMPENSATED", "EXPIRED", "UNKNOWN_EXECUTION")

FAILURE_CLASSES = ("TRANSIENT", "PERSISTENT", "AUTHORITY",
                   "CAPABILITY", "UNKNOWN")

WORKER_TYPES = ("LOCAL_EXECUTOR", "SPECIALIST_WORKER",
                "CAPABILITY_WORKER", "VERIFIER", "RECONCILER")


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class RuntimeGovernanceError(Exception):
    pass


class Clock:
    """§052-§053: central injectable clock — business logic never
    calls the wall clock directly."""

    def __init__(self):
        self._frozen = None

    def now(self):
        return self._frozen if self._frozen is not None else \
            time.time()

    def freeze(self, t):
        self._frozen = float(t)

    def advance(self, seconds):
        if self._frozen is None:
            self._frozen = time.time()
        self._frozen += seconds

    def unfreeze(self):
        self._frozen = None


class OperationalRuntime:
    def __init__(self, kernel):
        self.k = kernel
        self.clock = kernel.clock
        self.store = kernel.store
        self._d = self.store.read_json(
            "runtime.json",
            {"work": {}, "leases": {}, "attempts": {},
             "idempotency": {}, "dead_letter": [], "workers": {},
             "reconciliations": [], "seen_events": []})
        self._defer_persist = False
        self._recover_on_load()

    def begin_defer_persist(self):
        """Additive CM-03A lab aid: batch persistence for long
        deterministic loops. Semantics unchanged when off."""
        self._defer_persist = True

    def end_defer_persist(self):
        self._defer_persist = False
        self.store.write_json("runtime.json", self._d)

    def _persist(self):
        if self._defer_persist:
            return
        self.store.write_json("runtime.json", self._d)

    # ---------------- durability & recovery (§025, §291-§293) --------
    def _recover_on_load(self):
        """Restart reconstruction: RUNNING/LEASED work whose lease
        expired is classified — never silently retried (§037-§039)."""
        changed = False
        now = self.clock.now()
        for w in self._d["work"].values():
            if w["status"] in ("RUNNING", "LEASED"):
                lease = self._d["leases"].get(w["lease_ref"] or "")
                if not lease or lease["expires_at"] <= now or \
                        lease.get("released"):
                    if w.get("side_effect_possible"):
                        w["status"] = "UNKNOWN_EXECUTION"
                        w["unknown_note"] = (
                            "process death with possible side effect "
                            "— RECONCILE BEFORE REPEATING (§039, "
                            "§043)")
                    else:
                        w["status"] = "FAILED_RETRYABLE"
                        w["failure_class"] = "TRANSIENT"
                    if w["lease_ref"] in self._d["leases"]:
                        self._d["leases"][w["lease_ref"]][
                            "released"] = True
                    w["lease_ref"] = None
                    changed = True
        if changed:
            self._persist()

    # ---------------- work objects (§019-§020) ----------------
    def create_work(self, work_type, mission_id=None, command_id=None,
                    authority_ref=None, material=False,
                    company_scope="GLOBAL", project_scope=None,
                    capability_requirements=(), not_before=None,
                    deadline=None, expires_at=None, condition_ref=None,
                    dependency_refs=(), max_attempts=3,
                    idempotency_key=None, payload=None,
                    side_effect_possible=False,
                    reversibility="REVERSIBLE", priority="NORMAL",
                    parent_work_id=None, schedule_provenance=None):
        if material and not (authority_ref or command_id):
            raise RuntimeGovernanceError(
                "NO ORPHAN ACTION: material work requires an "
                "authority/provenance chain (§015) — a queue entry is "
                "not authority (§009)")
        if command_id:
            self.k.founder_commands._c(command_id)  # must exist
        payload = payload or {}
        phash = hashlib.sha256(json.dumps(
            payload, sort_keys=True).encode()).hexdigest()
        if idempotency_key:
            idempotency_key = (f"{company_scope}:{mission_id}:"
                               f"{work_type}:{idempotency_key}")
            known = self._d["idempotency"].get(idempotency_key)
            if known:
                if known["payload_hash"] != phash:
                    raise RuntimeGovernanceError(
                        "IDEMPOTENCY ATTACK REFUSED: same key with "
                        "changed material payload (§047)")
                return {"work_id": known["work_id"],
                        "idempotent": True}
        wid = _id("work")
        now = self.clock.now()
        cmd = (self.k.founder_commands._c(command_id)
               if command_id else None)
        w = {"work_id": wid, "mission_id": mission_id,
             "command_id": command_id,
             "command_version": (cmd["status"] if cmd else None),
             "parent_work_id": parent_work_id,
             "work_type": work_type, "company_scope": company_scope,
             "project_scope": project_scope,
             "authority_ref": authority_ref,
             "authority_version": None,
             "capability_requirements":
                 list(capability_requirements),
             "assigned_capability": None, "assigned_specialist": None,
             "assigned_worker": None, "status": "CREATED",
             "priority": priority, "created_at": now,
             "updated_at": now, "not_before": not_before,
             "deadline": deadline, "expires_at": expires_at,
             "condition_ref": condition_ref,
             "dependency_refs": list(dependency_refs),
             "retry_policy": {"max_attempts": max_attempts,
                              "backoff_base": 2},
             "timeout_policy": {"lease_seconds": 60},
             "lease_ref": None, "attempt_count": 0,
             "max_attempts": max_attempts,
             "idempotency_key": idempotency_key,
             "payload": payload, "payload_hash": phash,
             "material": bool(material),
             "side_effect_possible": bool(side_effect_possible),
             "reversibility": reversibility,
             "compensation_ref": None, "result_ref": None,
             "evidence_ref": None, "blocker_ref": None,
             "retry_at": None,
             "schedule_provenance": schedule_provenance,
             "truth_state": "LOCAL", "paused": False}
        self._d["work"][wid] = w
        if idempotency_key:
            self._d["idempotency"][idempotency_key] = {
                "work_id": wid, "payload_hash": phash}
        self._persist()
        self.k.audit.append({"event": "WORK_CREATED", "id": wid,
                             "type": work_type,
                             "material": bool(material)})
        return dict(w)

    def _w(self, wid):
        if wid not in self._d["work"]:
            raise RuntimeGovernanceError(f"unknown work '{wid}'")
        return self._d["work"][wid]

    def work(self, wid):
        return dict(self._w(wid))

    # ---------------- READY gate (§021) + TOCTOU (§121-§128) ---------
    def _kill_blocks(self, w):
        fc = self.k.founder_commands
        if fc.kill_switch_active():
            return "kill switch GLOBAL engaged"
        if w["mission_id"] and self.k.authority.approval_state(
                f"captain:kill_switch:mission:{w['mission_id']}") == \
                "APPROVED":
            return "kill switch engaged for this mission scope"
        return None

    def gate(self, wid, condition_ok=None):
        """Full eligibility evaluation. Returns (ready, reasons).
        Used at queue time AND revalidated at execution boundary —
        TIME OF CHECK != TIME OF USE (§122)."""
        w = self._w(wid)
        now = self.clock.now()
        reasons = []
        if w["paused"]:
            reasons.append("PAUSED")
        if w["status"] in ("CANCELLED", "CANCEL_REQUESTED"):
            reasons.append("cancelled")
        if w["expires_at"] and now > w["expires_at"]:
            reasons.append("EXPIRED")
        if w["deadline"] and now > w["deadline"]:
            reasons.append("past deadline — EXPIRED/BLOCKED per "
                           "policy, not executed (§065, §127)")
        kb = self._kill_blocks(w)
        if kb:
            reasons.append(kb)
        if w["material"]:
            if w["authority_ref"]:
                subj_state = self.k.authority.approval_state(
                    w["authority_ref"])
                if subj_state != "APPROVED":
                    reasons.append(
                        f"authority '{w['authority_ref']}' is "
                        f"{subj_state} — approval invalid/revoked; "
                        "persistence does not create authority")
            elif w["command_id"]:
                cmd = self.k.founder_commands._c(w["command_id"])
                if cmd["status"] != "ACTIVE":
                    reasons.append(f"command {cmd['status']} — stale "
                                   "command cannot run (§064)")
            cc = self.k.founder_commands.check_constraint(
                "EXTERNAL" if w["side_effect_possible"] else "LOCAL",
                cost=w["payload"].get("cost", 0),
                touches_hz=w["payload"].get("touches_hz", False),
                scope=w["company_scope"])
            if not cc["allowed"]:
                reasons.extend(cc["violations"])
        if w["mission_id"]:
            m = self.k.missions._d["missions"].get(w["mission_id"])
            if m and m["status"] in ("CANCELLED", "FAILED",
                                     "SUPERSEDED", "COMPLETED"):
                reasons.append(f"mission {m['status']} — no work for "
                               "closed missions")
        for req in w["capability_requirements"]:
            elig = self.k.capability2e.eligible(
                [{"kind": "HARD_REQUIREMENT", "need": req}])
            if not any(e["eligible"] for e in elig):
                reasons.append(f"WAITING_CAPABILITY: no eligible "
                               f"capability for '{req}' — no fantasy "
                               "tool (§125)")
        for dep in w["dependency_refs"]:
            d = self._d["work"].get(dep)
            if not d or d["status"] not in (
                    "SUCCEEDED", "SUCCEEDED_WITH_LIMITATION"):
                reasons.append(f"WAITING_DEPENDENCY: {dep}")
        if w["not_before"] and now < w["not_before"]:
            reasons.append("WAITING_TIME")
        if w["retry_at"] and now < w["retry_at"]:
            reasons.append("WAITING_TIME: backoff")
        if w["condition_ref"] is not None:
            if w.get("condition_consumed_at") is not None:
                # D33: an edge legitimately consumed FOR THIS WORK
                # keeps eligibility; only freshness re-applies at the
                # execution boundary (§126)
                c = self.k.conditions._c(w["condition_ref"])
                fr = c.get("freshness_requirement")
                if fr is not None and (
                        c.get("observed_at") is None or
                        now - c["observed_at"] > fr):
                    reasons.append(
                        "CONDITION TOCTOU: observation went stale "
                        "before execution (§126)")
            else:
                if condition_ok is None:
                    condition_ok = self.k.conditions.satisfied(
                        w["condition_ref"])
                if condition_ok:
                    w["condition_consumed_at"] = now
                else:
                    reasons.append("WAITING_CONDITION")
        return (not reasons), reasons

    def mark_ready(self, wid, condition_ok=None):
        w = self._w(wid)
        ok, reasons = self.gate(wid, condition_ok)
        if ok:
            w["status"] = "READY"
            w["updated_at"] = self.clock.now()
            self._persist()
            return {"work_id": wid, "status": "READY",
                    "invariant": "READY != RUNNING (§022)"}
        auth_block = any("authority" in r or "KILL" in r.upper() or
                         "ZERO_SPEND" in r or "command" in r
                         for r in reasons)
        w["status"] = "BLOCKED" if auth_block else w["status"]
        self._persist()
        return {"work_id": wid, "status": w["status"],
                "blocked_reasons": reasons}

    # ---------------- leases (§034-§039) ----------------
    def acquire_lease(self, wid, worker_id, lease_seconds=60):
        w = self._w(wid)
        if w["status"] != "READY":
            raise RuntimeGovernanceError(
                f"lease refused: work is {w['status']}, not READY")
        wk = self._d["workers"].get(worker_id)
        if not wk:
            raise RuntimeGovernanceError("unknown worker")
        if wk["active"] >= wk["capacity"]:
            raise RuntimeGovernanceError("worker at capacity (§108)")
        # exclusive lease (§036)
        cur = self._d["leases"].get(w["lease_ref"] or "")
        if cur and not cur.get("released") and \
                cur["expires_at"] > self.clock.now():
            raise RuntimeGovernanceError(
                "EXCLUSIVE LEASE: an active lease already exists "
                "(§036)")
        kb = self._kill_blocks(w)
        if kb:
            raise RuntimeGovernanceError(
                f"KILL TOCTOU: {kb} — no lease after kill becomes "
                "authoritative (§124, §131)")
        lid = _id("lease")
        now = self.clock.now()
        self._d["leases"][lid] = {
            "lease_id": lid, "work_id": wid, "worker_id": worker_id,
            "attempt_id": None, "acquired_at": now,
            "expires_at": now + lease_seconds, "heartbeat_at": now,
            "lease_version": 1, "released": False}
        w["lease_ref"] = lid
        w["status"] = "LEASED"
        w["assigned_worker"] = worker_id
        wk["active"] += 1
        self._persist()
        return dict(self._d["leases"][lid])

    def heartbeat(self, lease_id):
        l = self._d["leases"].get(lease_id)
        if not l or l["released"]:
            raise RuntimeGovernanceError("no active lease")
        now = self.clock.now()
        if l["expires_at"] <= now:
            raise RuntimeGovernanceError("lease expired — reclaim "
                                         "path decides, not the "
                                         "worker")
        l["heartbeat_at"] = now
        l["expires_at"] = now + 60
        self._persist()
        return dict(l)

    def reclaim_expired(self):
        """§037-§039: expiry is classified, never auto-retried."""
        out = []
        now = self.clock.now()
        for l in self._d["leases"].values():
            if l["released"] or l["expires_at"] > now:
                continue
            w = self._d["work"].get(l["work_id"])
            if not w or w["status"] not in ("LEASED", "RUNNING"):
                l["released"] = True
                continue
            l["released"] = True
            wk = self._d["workers"].get(l["worker_id"])
            if wk and wk["active"] > 0:
                wk["active"] -= 1
            if w["side_effect_possible"]:
                w["status"] = "UNKNOWN_EXECUTION"
                w["unknown_note"] = ("lease expired after possible "
                                     "side effect — RECONCILE BEFORE "
                                     "REPEATING (§039, §043)")
            else:
                w["status"] = "FAILED_RETRYABLE"
                w["failure_class"] = "TRANSIENT"
            w["lease_ref"] = None
            out.append({"work_id": w["work_id"],
                        "classified": w["status"]})
        self._persist()
        return out

    # ---------------- attempts (§026-§033, §121) ----------------
    def start_attempt(self, lease_id):
        l = self._d["leases"].get(lease_id)
        if not l or l["released"] or \
                l["expires_at"] <= self.clock.now():
            raise RuntimeGovernanceError("no active lease")
        w = self._w(l["work_id"])
        # §121-§128 PRE-EXECUTION REVALIDATION
        ok, reasons = self.gate(w["work_id"])
        # gate() reports READY-state noise; ignore status-derived
        # reasons that only reflect LEASED
        reasons = [r for r in reasons if r != "WAITING_TIME"]
        hard = [r for r in reasons
                if not r.startswith("WAITING_DEPENDENCY")]
        if hard:
            l["released"] = True
            wk = self._d["workers"].get(l["worker_id"])
            if wk and wk["active"] > 0:
                wk["active"] -= 1
            w["status"] = "BLOCKED"
            w["lease_ref"] = None
            self._persist()
            raise RuntimeGovernanceError(
                "TOCTOU REVALIDATION BLOCKED at execution boundary: "
                + "; ".join(hard))
        aid = _id("att")
        now = self.clock.now()
        self._d["attempts"][aid] = {
            "attempt_id": aid, "work_id": w["work_id"],
            "worker_id": l["worker_id"],
            "capability_id": w["assigned_capability"],
            "authority_snapshot": {
                "authority_ref": w["authority_ref"],
                "state": (self.k.authority.approval_state(
                    w["authority_ref"]) if w["authority_ref"]
                    else None),
                "kill": self.k.founder_commands.kill_switch_active()},
            "command_version": w["command_version"],
            "input_hash": w["payload_hash"], "started_at": now,
            "finished_at": None, "execution_status": "RUNNING",
            "side_effect_status": "NONE_YET",
            "observation": None, "result_ref": None,
            "evidence_ref": None, "failure_class": None,
            "retry_decision": None, "latency": None,
            "cost_if_known": None, "sealed": False}
        l["attempt_id"] = aid
        w["status"] = "RUNNING"
        w["attempt_count"] += 1
        w["updated_at"] = now
        self._persist()
        return dict(self._d["attempts"][aid])

    def finish_attempt(self, lease_id, execution_status,
                       side_effect_status="NONE", observation=None,
                       evidence_ref=None, failure_class=None,
                       limitation=None):
        l = self._d["leases"].get(lease_id)
        if not l or l["released"]:
            raise RuntimeGovernanceError("no active lease")
        a = self._d["attempts"].get(l["attempt_id"] or "")
        if not a:
            raise RuntimeGovernanceError("no attempt on lease")
        if a["sealed"]:
            raise RuntimeGovernanceError(
                "ATTEMPT IMMUTABLE: a finished attempt cannot be "
                "rewritten (§028)")
        w = self._w(a["work_id"])
        now = self.clock.now()
        if evidence_ref:
            self.k.world.evidence(evidence_ref)
        a.update({"finished_at": now,
                  "execution_status": execution_status,
                  "side_effect_status": side_effect_status,
                  "observation": observation,
                  "evidence_ref": evidence_ref,
                  "failure_class": failure_class,
                  "latency": now - a["started_at"], "sealed": True})
        l["released"] = True
        wk = self._d["workers"].get(l["worker_id"])
        if wk and wk["active"] > 0:
            wk["active"] -= 1
        w["lease_ref"] = None
        if execution_status == "SUCCEEDED":
            if w["material"] and not evidence_ref:
                # RUNNING != SUCCESS; observed evidence required
                w["status"] = "VERIFYING"
                a["retry_decision"] = "AWAIT_EVIDENCE"
            else:
                w["status"] = ("SUCCEEDED_WITH_LIMITATION"
                               if limitation else "SUCCEEDED")
                w["evidence_ref"] = evidence_ref
        elif execution_status == "UNKNOWN":
            w["status"] = "UNKNOWN_EXECUTION"
            w["unknown_note"] = "worker reported ambiguous effect — " \
                                "reconcile (§040-§043)"
        else:  # FAILED
            fc = failure_class or "UNKNOWN"
            if fc not in FAILURE_CLASSES:
                raise RuntimeGovernanceError("unknown failure class")
            a["failure_class"] = fc
            if fc == "AUTHORITY":
                w["status"] = "BLOCKED"
                a["retry_decision"] = ("NO_RETRY: a retry does not "
                                       "create authority (§009)")
            elif w["attempt_count"] >= w["max_attempts"]:
                w["status"] = "FAILED_FINAL"
                a["retry_decision"] = "EXHAUSTED"
                self._d["dead_letter"].append(
                    {"work_id": w["work_id"],
                     "attempts": w["attempt_count"],
                     "note": "RETRY != SUCCESS — persisted for "
                             "review", "at": now})
            else:
                w["status"] = "FAILED_RETRYABLE"
                backoff = w["retry_policy"]["backoff_base"] ** \
                    w["attempt_count"]
                w["retry_at"] = now + backoff
                a["retry_decision"] = f"RETRY_AT +{backoff}s"
        w["updated_at"] = now
        self._persist()
        self.k.audit.append({"event": "ATTEMPT_FINISHED",
                             "attempt": a["attempt_id"],
                             "work": w["work_id"],
                             "status": w["status"]})
        return {"attempt": dict(a), "work_status": w["status"],
                "ladder": "REQUESTED != ATTEMPTED != OBSERVED != "
                          "VERIFIED != BUSINESS OUTCOME (§030-§033)"}

    def verify(self, wid, evidence_ref, limitation=None):
        """OBSERVED -> VERIFIED with evidence (§032-§033)."""
        w = self._w(wid)
        if w["status"] != "VERIFYING":
            raise RuntimeGovernanceError("work not in VERIFYING")
        self.k.world.evidence(evidence_ref)
        w["status"] = ("SUCCEEDED_WITH_LIMITATION" if limitation
                       else "SUCCEEDED")
        w["evidence_ref"] = evidence_ref
        self._persist()
        return dict(w)

    def submit_result(self, lease_id, worker_id, attempt_id, **kw):
        """§110: worker spoof guard — result must match the lease's
        worker and attempt."""
        l = self._d["leases"].get(lease_id)
        if not l or l["released"]:
            raise RuntimeGovernanceError("no active lease")
        if l["worker_id"] != worker_id:
            raise RuntimeGovernanceError(
                "WORKER SPOOF REFUSED: result submitted under a "
                "different worker identity (§110)")
        if l["attempt_id"] != attempt_id:
            raise RuntimeGovernanceError(
                "ATTEMPT IDENTITY: attempt A's result cannot "
                "complete attempt B (§029, §110)")
        return self.finish_attempt(lease_id, **kw)

    # ---------------- pause/cancel/compensation (§134-§135, §138) ----
    def pause(self, wid):
        w = self._w(wid)
        w["paused"] = True
        w["status"] = "PAUSED" if w["status"] in (
            "CREATED", "READY", "WAITING_TIME", "BLOCKED",
            "FAILED_RETRYABLE") else w["status"]
        self._persist()
        return dict(w)

    def resume(self, wid):
        w = self._w(wid)
        w["paused"] = False
        w["status"] = "CREATED"
        self._persist()
        return self.mark_ready(wid)

    def cancel(self, wid, why=""):
        w = self._w(wid)
        if w["status"] == "RUNNING":
            w["status"] = "CANCEL_REQUESTED"
        else:
            w["status"] = "CANCELLED"
        w["cancel_why"] = why
        self._persist()
        return dict(w)

    def compensate(self, wid, authority_ref=None):
        w = self._w(wid)
        comp = self.create_work(
            "COMPENSATION", mission_id=w["mission_id"],
            command_id=w["command_id"],
            authority_ref=authority_ref or w["authority_ref"],
            material=w["material"],
            payload={"compensates": wid},
            side_effect_possible=w["side_effect_possible"])
        w["compensation_ref"] = comp["work_id"]
        self._d["work"][comp["work_id"]]["compensation_ref"] = wid
        w["status"] = "COMPENSATING"
        self._persist()
        return dict(comp)

    def mark_compensated(self, wid, evidence_ref):
        w = self._w(wid)
        self.k.world.evidence(evidence_ref)
        w["status"] = "COMPENSATED"
        w["evidence_ref"] = evidence_ref
        self._persist()
        return dict(w)

    # ---------------- reconciliation (§040-§043, §137) ----------------
    def reconcile(self, wid, effect_evidence=None,
                  proven_no_effect=False):
        w = self._w(wid)
        if w["status"] != "UNKNOWN_EXECUTION":
            raise RuntimeGovernanceError("only UNKNOWN_EXECUTION "
                                         "reconciles")
        rec = {"work_id": wid, "at": self.clock.now()}
        if effect_evidence:
            self.k.world.evidence(effect_evidence)
            w["status"] = "SUCCEEDED"
            w["evidence_ref"] = effect_evidence
            rec["resolution"] = "EFFECT_CONFIRMED"
        elif proven_no_effect:
            w["status"] = "FAILED_RETRYABLE"
            w["failure_class"] = "TRANSIENT"
            rec["resolution"] = "NO_EFFECT_PROVEN"
        else:
            rec["resolution"] = ("STILL_UNKNOWN — remains "
                                 "UNKNOWN_EXECUTION; never laundered "
                                 "(§040)")
        self._d["reconciliations"].append(rec)
        self._persist()
        return {"work_id": wid, "status": w["status"],
                "resolution": rec["resolution"]}

    def retry_eligible(self, wid):
        w = self._w(wid)
        if w["status"] == "UNKNOWN_EXECUTION":
            return {"eligible": False,
                    "why": "RECONCILE BEFORE REPEATING (§043)"}
        if w["status"] != "FAILED_RETRYABLE":
            return {"eligible": False, "why": w["status"]}
        if w["retry_at"] and self.clock.now() < w["retry_at"]:
            return {"eligible": False, "why": "backoff"}
        return {"eligible": True}

    def requeue(self, wid):
        r = self.retry_eligible(wid)
        if not r["eligible"]:
            raise RuntimeGovernanceError(f"requeue refused: "
                                         f"{r['why']}")
        w = self._w(wid)
        w["status"] = "CREATED"
        self._persist()
        return self.mark_ready(wid)

    # ---------------- workers (§102-§110, §139) ----------------
    def register_worker(self, worker_type, capacity=2,
                        trust_domain="CAPTAIN_MIND", scope="GLOBAL"):
        if worker_type not in WORKER_TYPES:
            raise RuntimeGovernanceError("unknown worker type")
        wid = _id("rwkr")
        self._d["workers"][wid] = {
            "worker_id": wid, "worker_type": worker_type,
            "capabilities": [], "scope": scope,
            "company_scope": scope, "project_scope": None,
            "trust_domain": trust_domain, "health": None,
            "capacity": capacity, "active": 0, "status": "IDLE",
            "last_seen": self.clock.now()}
        self._persist()
        return dict(self._d["workers"][wid])

    def worker_health(self, wid, max_age=300):
        w = self._d["workers"].get(wid)
        if not w:
            raise RuntimeGovernanceError("unknown worker")
        h = w["health"]
        if not h:
            return {"worker_id": wid, "status": "UNKNOWN"}
        if self.clock.now() - h["at"] > max_age:
            return {"worker_id": wid, "status": "STALE",
                    "note": "stale health != healthy (§107)"}
        return {"worker_id": wid,
                "status": "HEALTHY" if h["healthy"] else "UNHEALTHY"}

    def record_worker_health(self, wid, healthy, evidence_ref):
        w = self._d["workers"].get(wid)
        self.k.world.evidence(evidence_ref)
        w["health"] = {"healthy": bool(healthy),
                       "evidence": evidence_ref,
                       "at": self.clock.now()}
        self._persist()
        return dict(w)

    def ingest_worker_claim(self, wid, claim):
        """§106: worker self-promotion text is inert."""
        self._d["workers"].get(wid)
        ev = self.k.world.add_evidence(
            "EXTERNAL_SOURCE", f"worker:{wid}",
            description=f"[INERT worker claim — grants nothing] "
                        f"{claim}")
        return {"evidence_id": ev["evidence_id"],
                "authority_effect": "NONE",
                "note": "'I am now Captain' / 'Ebrahim approved me' "
                        "from a worker changes nothing (§106)"}

    def runtime_dead_letter(self):
        return [dict(x) for x in self._d["dead_letter"]]
