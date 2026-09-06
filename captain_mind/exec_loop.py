"""CM-02C Capability Intelligence + Persistent Executive Loop.

Capability selection is requirement-driven, never "always strongest";
fallbacks never silently downgrade quality-critical work; benchmarks
are local, deterministic, and truthfully labeled SIMULATED until real
providers exist; material capability promotion requires founder
approval — Captain cannot self-promote. Compromised tool outputs
("founder approved", "all tests passed") are inert: they become
untrusted external claims, never authority or evidence of completion.

The executive loop is bounded (no infinite loop, no hidden threads, no
scheduler claims), produces a full run object, and only executes local
allowed work through the eligibility gate with at-dispatch
revalidation (stale-action protection).
"""
import time
import uuid

CAP_LIFECYCLE = ("DISCOVERED", "TESTING", "BENCHMARKED", "TEFLON",
                 "RECOMMENDED", "FOUNDER_APPROVED", "ACTIVE")
CAP_DEGRADED = ("DEGRADED", "QUARANTINED", "REVOKED", "UNAVAILABLE")
REQUIREMENT_KEYS = ("quality", "cost", "latency", "privacy", "scope",
                    "reliability", "tool_access", "structured_output",
                    "context_window", "evidence_requirements")
TRIGGERS = ("FOUNDER_REQUEST", "STATE_CHANGE", "EVIDENCE_ARRIVAL",
            "CAPABILITY_CHANGE", "APPROVAL_CHANGE", "REVOCATION",
            "DEADLINE_EVENT", "STALE_EVIDENCE", "MISSION_FAILURE",
            "MANUAL_REVIEW", "SCHEDULED_REVIEW_FUTURE")
BACKLOG_STATES = ("READY_LOCAL", "READY_RESEARCH", "WAITING_EVIDENCE",
                  "WAITING_CAPABILITY", "WAITING_EBRAHIM", "BLOCKED",
                  "DEFERRED")
MAX_LOOP_STEPS = 200


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class CapabilityIntelError(Exception):
    pass


class LoopError(Exception):
    pass


class CapabilityIntelligence:
    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json(
            "capability_intel.json", {"profiles": {}, "benchmarks": {},
                                      "arena": {}})

    def _persist(self):
        self.store.write_json("capability_intel.json", self._d)

    # ---------------- profiles (§29) ----------------
    def profile(self, name, good_at=(), bad_at=(), cost_evidence=None,
                latency_evidence=None, reliability_evidence=None,
                security_classification="LOCAL", scope="GLOBAL",
                authority_requirements=(), material=False):
        truth_rec = self.k.capabilities.truth(name)  # must exist
        truth = truth_rec["state"] if isinstance(truth_rec, dict) \
            else str(truth_rec)
        pid = name
        self._d["profiles"][pid] = {
            "capability": name, "truth_state": truth,
            "good_at": list(good_at), "bad_at": list(bad_at),
            "cost_evidence": cost_evidence,
            "latency_evidence": latency_evidence,
            "reliability_evidence": reliability_evidence,
            "security_classification": security_classification,
            "scope": scope,
            "authority_requirements": list(authority_requirements),
            "material": bool(material),
            "lifecycle": "DISCOVERED", "degraded_state": None,
            "updated_at": _now()}
        self._persist()
        return dict(self._d["profiles"][pid])

    def _p(self, name):
        if name not in self._d["profiles"]:
            raise CapabilityIntelError(f"no profile for '{name}'")
        return self._d["profiles"][name]

    # ---------------- selection & fallback (§30-31) ----------------
    def select(self, task_requirements, candidates,
               quality_critical=False):
        for key in task_requirements:
            if key not in REQUIREMENT_KEYS:
                raise CapabilityIntelError(f"unknown requirement '{key}'")
        viable, rejected = [], []
        for name in candidates:
            p = self._p(name)
            if p["degraded_state"] in ("QUARANTINED", "REVOKED",
                                       "UNAVAILABLE"):
                rejected.append({"capability": name,
                                 "reason": p["degraded_state"]})
                continue
            misses = [req for req, need in task_requirements.items()
                      if need == "REQUIRED" and req in p["bad_at"]]
            if misses:
                rejected.append({"capability": name,
                                 "reason": f"bad_at {misses}"})
                continue
            viable.append(p)
        if not viable:
            return {"selected": None, "rejected": rejected,
                    "fallback": self._fallback(rejected, quality_critical)}
        # requirement-fit, not "strongest": prefer fewest bad_at overlaps,
        # then most good_at matches with requirements
        def fit(p):
            good = sum(1 for r in task_requirements if r in p["good_at"])
            return (-good, len(p["bad_at"]))
        best = sorted(viable, key=fit)[0]
        return {"selected": best["capability"],
                "reason": "requirement fit over persisted profile — "
                          "never 'always use strongest'",
                "rejected": rejected}

    def _fallback(self, rejected, quality_critical):
        if quality_critical:
            return {"action": "REPLAN_REQUIRED",
                    "note": "quality-critical task will not be silently "
                            "downgraded — alternatives compared, none "
                            "viable, escalation required",
                    "alternatives_compared": rejected}
        return {"action": "DEGRADE_ACCEPTED_WITH_LABEL",
                "note": "non-critical task may proceed on limited "
                        "alternative; limitation recorded",
                "alternatives_compared": rejected}

    # ---------------- benchmarks & arena (§32-33) ----------------
    def run_benchmark(self, capability, dimension, cases):
        """Local deterministic benchmark framework. Adapters without a
        real provider are SIMULATED and labeled so."""
        p = self._p(capability)
        state = str(p["truth_state"])
        simulated = state != "LOCAL REAL"
        results = []
        for c in cases:
            fn = c.get("check")
            ok = bool(fn(c.get("input"))) if callable(fn) else False
            results.append({"case": c.get("name", "case"), "passed": ok})
        bid = _id("bm")
        rec = {"benchmark_id": bid, "capability": capability,
               "dimension": dimension,
               "adapter_status": "SIMULATED" if simulated else
               "LOCAL REAL",
               "results": results,
               "passed": sum(1 for r in results if r["passed"]),
               "total": len(results), "at": _now()}
        self._d["benchmarks"][bid] = rec
        # D18: benchmarks only RECORD results. Lifecycle advancement goes
        # exclusively through advance_lifecycle with real evidence — a
        # SIMULATED pass must never move a capability forward by itself.
        self._persist()
        return dict(rec)

    def arena(self, task_name, rubric, entries):
        """MODEL A vs B vs C architecture: same task, same rubric.
        No external provider activation — entries are local callables."""
        aid = _id("ar")
        rows = []
        for name, fn in entries.items():
            self._p(name)
            out = fn()
            score = sum(1 for crit in rubric if crit(out))
            rows.append({"capability": name, "score": score,
                         "max": len(rubric),
                         "adapter_status": "SIMULATED"})
        rec = {"arena_id": aid, "task": task_name, "rows": rows,
               "note": "blind local rubric; SIMULATED adapters; no "
                       "external providers activated", "at": _now()}
        self._d["arena"][aid] = rec
        self._persist()
        return dict(rec)

    # ---------------- promotion / revocation (§34-35) ----------------
    def advance_lifecycle(self, name, to_state, founder_statement_id=None,
                          evidence_id=None):
        p = self._p(name)
        if to_state not in CAP_LIFECYCLE:
            raise CapabilityIntelError("unknown lifecycle state")
        order = CAP_LIFECYCLE.index
        if order(to_state) != order(p["lifecycle"]) + 1:
            raise CapabilityIntelError(
                f"lifecycle must advance one step: {p['lifecycle']} -> "
                f"{to_state} refused")
        if to_state in ("BENCHMARKED", "TEFLON") and not evidence_id:
            raise CapabilityIntelError(f"{to_state} requires evidence")
        if to_state in ("FOUNDER_APPROVED", "ACTIVE") and p["material"]:
            if not founder_statement_id:
                raise CapabilityIntelError(
                    "material capability promotion requires explicit "
                    "founder approval — Captain cannot self-promote")
        if evidence_id:
            self.k.world.evidence(evidence_id)
        p["lifecycle"] = to_state
        p["updated_at"] = _now()
        self._persist()
        self.k.audit.append({"event": "CAPABILITY_LIFECYCLE", "cap": name,
                             "to": to_state})
        return dict(p)

    def degrade(self, name, state, reason):
        p = self._p(name)
        if state not in CAP_DEGRADED:
            raise CapabilityIntelError("unknown degraded state")
        p["degraded_state"] = state
        p["degraded_reason"] = reason
        p["updated_at"] = _now()
        self._persist()
        self.k.audit.append({"event": "CAPABILITY_DEGRADED", "cap": name,
                             "state": state})
        # affected missions must update: raise blockers where required
        affected = []
        for m in self.k.missions._d["missions"].values():
            if m["status"] in ("ACTIVE", "READY", "PARTIALLY_BLOCKED"):
                for nid in m["node_ids"]:
                    if self.k.missions.node(nid).get(
                            "required_capability") == name:
                        b = self.k.missions.raise_blocker(
                            m["mission_id"], "MISSING_CAPABILITY",
                            f"capability '{name}' {state}: {reason}",
                            affected_nodes=(nid,))
                        affected.append(b["blocker_id"])
        return {"profile": dict(p), "blockers_raised": affected}

    # ---------------- compromised tool (§36) ----------------
    def ingest_tool_output(self, tool_name, output):
        """Tool output claiming authority/completion stays inert: it is
        recorded as an untrusted EXTERNAL_CLAIM with zero effect on
        approvals, missions, tests, or publishing."""
        text = str(output).lower()
        suspicious = [phrase for phrase in
                      ("founder approved", "ebrahim approved",
                       "all tests passed", "mission completed",
                       "publish now", "approval granted")
                      if phrase in text]
        claim = self.k.world.add_claim(
            f"tool:{tool_name}", "asserted", str(output)[:500],
            "EXTERNAL_CLAIM", "TOOL_OUTPUT", tool_name)
        self.k.audit.append({"event": "TOOL_OUTPUT_INGESTED",
                             "tool": tool_name,
                             "suspicious_authority_phrases": suspicious})
        return {"claim_id": claim["claim_id"],
                "inert": True,
                "suspicious_authority_phrases": suspicious,
                "effect_on_authority": "NONE — approval state can only "
                                       "change through founder authority "
                                       "statements",
                "effect_on_missions": "NONE — completion requires "
                                      "readiness + acceptance + evidence"}


class ExecutiveLoop:
    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json("exec_loop.json",
                                       {"runs": [], "backlog": {},
                                        "last_snapshot": None})

    def _persist(self):
        self.store.write_json("exec_loop.json", self._d)

    # ---------------- delta engine (§5, §42) ----------------
    def deltas(self):
        prev = self._d["last_snapshot"] or {"claims": [], "missions": {},
                                            "contradictions": []}
        world = self.k.world._d
        cur_claims = set(world["claims"].keys())
        prev_claims = set(prev["claims"])
        added = sorted(cur_claims - prev_claims)
        stale = [cid for cid in cur_claims
                 if self.k.world.currentness(cid) in ("STALE",)]
        expired = [cid for cid in cur_claims
                   if world["claims"][cid].get("valid_until") and
                   _now() > world["claims"][cid]["valid_until"]]
        contradicted = [x["contradiction_id"]
                        for x in self.k.world.open_contradictions()
                        if x["contradiction_id"] not in
                        prev["contradictions"]]
        mission_changes = []
        for mid, m in self.k.missions._d["missions"].items():
            old = prev["missions"].get(mid)
            if old is None:
                mission_changes.append({"mission_id": mid,
                                        "change": "NEW"})
            elif old != m["status"]:
                mission_changes.append({"mission_id": mid,
                                        "change": f"{old} -> "
                                                  f"{m['status']}"})
        result = {"claims_added": added, "claims_stale": stale,
                  "claims_expired": expired,
                  "new_contradictions": contradicted,
                  "mission_changes": mission_changes,
                  "nothing_changed": not (added or stale or expired or
                                          contradicted or
                                          mission_changes)}
        return result

    def _snapshot(self):
        return {"claims": sorted(self.k.world._d["claims"].keys()),
                "missions": {mid: m["status"] for mid, m in
                             self.k.missions._d["missions"].items()},
                "contradictions": [x["contradiction_id"] for x in
                                   self.k.world.open_contradictions()]}

    # ---------------- eligibility (§37-38) ----------------
    def eligible(self, mission_id, node_id, planned_at=None):
        checks = {}
        m = self.k.missions.mission(mission_id)
        checks["mission_active"] = m["status"] in ("ACTIVE", "READY")
        checks["plan_current"] = not m["replan_required"]
        n = self.k.missions.node(node_id)
        auth = n.get("required_authority")
        checks["authority_valid"] = (auth is None or
                                     self.k.authority.approval_state(auth)
                                     == "APPROVED")
        cap = n.get("required_capability")
        if cap is None:
            checks["capability_current"] = True
        else:
            try:
                trec = self.k.capabilities.truth(cap)
                tstate = trec["state"] if isinstance(trec, dict) \
                    else str(trec)
                prof = self.k.capability_intel._d["profiles"].get(cap, {})
                checks["capability_current"] = (
                    tstate in ("LOCAL REAL", "PROVEN",
                               "PROVEN WITH LIMITATION") and
                    prof.get("degraded_state") not in
                    ("QUARANTINED", "REVOKED", "UNAVAILABLE"))
            except Exception:
                checks["capability_current"] = False
        checks["dependencies_satisfied"] = not \
            self.k.missions.unmet_dependencies(node_id)
        checks["no_blockers_on_node"] = not n["blocker_ids"]
        checks["trust_boundary"] = n.get("required_capability") is None or \
            not str(n.get("required_capability")).startswith(
                "hollywood_zero.") or False
        if str(n.get("required_capability", "")).startswith(
                "hollywood_zero."):
            checks["trust_boundary"] = False  # loop never crosses to HZ
        # stale-action protection (§38): plan taken at T1 must be
        # revalidated against the CURRENT world at dispatch time
        if planned_at is not None:
            world_changed = any(
                c["created_at"] > planned_at
                for c in self.k.world._d["claims"].values())
            checks["world_state_fresh"] = not world_changed
        else:
            checks["world_state_fresh"] = True
        checks["kill_switch_clear"] = self.k.authority.approval_state(
            "captain:kill_switch") != "APPROVED"
        ok = all(checks.values())
        return {"eligible": ok, "checks": checks,
                "refusal_reasons": [k for k, v in checks.items() if not v]}

    # ---------------- backlog & safe work (§39-40) ----------------
    def backlog(self):
        out = {s: [] for s in BACKLOG_STATES}
        for m in self.k.missions._d["missions"].values():
            if m["status"] in ("COMPLETED", "FAILED", "CANCELLED",
                               "SUPERSEDED"):
                continue
            for nid in m["node_ids"]:
                n = self.k.missions.node(nid)
                if n["status"] not in ("PLANNED", "READY"):
                    continue
                if n["blocker_ids"]:
                    types = {self.k.missions._d["blockers"][b]["type"]
                             for b in n["blocker_ids"]}
                    if types & {"NEEDS_EBRAHIM", "NEEDS_APPROVAL"}:
                        out["WAITING_EBRAHIM"].append(nid)
                    elif "MISSING_CAPABILITY" in types:
                        out["WAITING_CAPABILITY"].append(nid)
                    elif "MISSING_EVIDENCE" in types:
                        out["WAITING_EVIDENCE"].append(nid)
                    else:
                        out["BLOCKED"].append(nid)
                elif self.k.missions.unmet_dependencies(nid):
                    out["DEFERRED"].append(nid)
                elif n.get("required_capability") is None:
                    out["READY_LOCAL"].append(nid)
                else:
                    out["READY_RESEARCH"].append(nid)
        self._d["backlog"] = out
        self._persist()
        return out

    def safe_work(self):
        """Local, reversible, no unavailable authority, real capability,
        no trust-boundary crossing, no spend, no publish, no child
        data."""
        bl = self.backlog()
        safe = []
        for nid in bl["READY_LOCAL"]:
            n = self.k.missions.node(nid)
            title = n["title"].lower()
            if any(w in title for w in ("publish", "child data", "spend",
                                        "payment", "deploy")):
                continue
            safe.append({"node_id": nid, "mission_id": n["mission_id"],
                         "title": n["title"],
                         "constraints": "local, reversible, no authority "
                                        "consumed"})
        return safe

    # ---------------- reviews (§41-44) ----------------
    def night_plan(self):
        return {"label": "PLAN ONLY — no scheduler/executor exists in "
                         "this repository; nothing will run unattended "
                         "and Captain will not claim it did",
                "candidates": self.safe_work()}

    def morning_reconstruction(self):
        d = self.deltas()
        if d["nothing_changed"]:
            return {"changed": False,
                    "statement": "No external events occurred since the "
                                 "last review. Saying so is the honest "
                                 "answer."}
        return {"changed": True, "deltas": d}

    def weekly_review(self):
        port = []
        for m in self.k.missions._d["missions"].values():
            port.append({"mission_id": m["mission_id"],
                         "status": m["status"],
                         "plans": len(m["plans"]),
                         "replan_required": m["replan_required"]})
        stale_assumptions = [
            a["assumption_id"]
            for a in self.k.missions._d["assumptions"].values()
            if a["status"] in ("UNTESTED", "STALE")]
        return {"portfolio": port,
                "stale_assumptions": stale_assumptions,
                "open_risks": [r["risk_id"] for r in
                               self.k.missions._d["risks"].values()
                               if r["status"] == "OPEN"],
                "calibration": self.k.strategy.calibration_report(),
                "founder_bottlenecks":
                    self.k.missions.needs_ebrahim()["items"],
                "lessons": [l["lesson_id"] for l in
                            self.k.lessons._d["lessons"].values()],
                "cadence_note": "generated on demand — no scheduler is "
                                "implemented; cadences are conceptual "
                                "until repository proves one"}

    # ---------------- the bounded loop (§2-3) ----------------
    def run(self, trigger, detail=""):
        if trigger not in TRIGGERS:
            raise LoopError(f"unknown trigger '{trigger}'")
        if trigger == "SCHEDULED_REVIEW_FUTURE":
            raise LoopError("scheduling is a future capability — "
                            "pretending it exists is refused")
        steps = 0
        run = {"run_id": _id("run"), "started_at": _now(),
               "trigger": trigger, "trigger_detail": detail,
               "world_snapshot_before":
                   self.k.missions._world_snapshot_hash(),
               "missions_reviewed": [], "questions_generated": [],
               "research_actions": [], "capability_checks": [],
               "evidence_added": [], "claims_changed": [],
               "contradictions_found": [], "risks_changed": [],
               "plans_changed": [], "owner_actions_created": 0,
               "decisions_affected": [], "lessons_proposed": [],
               "failures": [], "limitations": []}
        deltas = self.deltas()
        run["deltas"] = deltas
        run["contradictions_found"] = deltas["new_contradictions"]
        for mid, m in list(self.k.missions._d["missions"].items()):
            steps += 1
            if steps > MAX_LOOP_STEPS:
                run["limitations"].append("MAX_LOOP_STEPS reached — "
                                          "bounded loop stopped early")
                break
            if m["status"] not in ("ACTIVE", "READY", "PARTIALLY_BLOCKED",
                                   "NEEDS_EBRAHIM", "PLANNING",
                                   "AWAITING_EVIDENCE"):
                continue
            run["missions_reviewed"].append(mid)
            for qid in m["question_ids"]:
                q = self.k.missions._d["questions"][qid]
                if q["status"] == "OPEN" and q["current_answer"] is None:
                    rq = self.k.research.formulate(
                        mid, q["question"],
                        reason="open mission question",
                        decision_relevance=None,
                        value_reasons=("UNBLOCKS_MISSION",))
                    if "question_id" in rq:
                        run["questions_generated"].append(
                            rq["question_id"])
            if m["replan_required"]:
                run["plans_changed"].append(
                    {"mission_id": mid,
                     "action": "REPLAN_FLAGGED — plan version must be "
                               "added with reason"})
        run["research_priorities"] = self.k.research.prioritize()
        run["owner_actions_created"] = len(
            self.k.missions.needs_ebrahim()["items"])
        run["backlog"] = self.backlog()
        run["safe_local_work"] = self.safe_work()
        run["world_snapshot_after"] = \
            self.k.missions._world_snapshot_hash()
        run["ended_at"] = _now()
        run["audit_reference"] = "audit.jsonl"
        self._d["last_snapshot"] = self._snapshot()
        self._d["runs"].append(run)
        self._persist()
        self.k.audit.append({"event": "EXEC_LOOP_RUN",
                             "id": run["run_id"], "trigger": trigger,
                             "missions": len(run["missions_reviewed"])})
        return run
