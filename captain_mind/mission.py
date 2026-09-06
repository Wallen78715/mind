"""CM-02B Mission Brain — persistent long-horizon executive layer.

Plans are disposable; intent and authority are not. Missions, nodes,
dependencies, blockers, decisions, plan versions, risks, assumptions
and questions are first-class persisted objects. No state transition
without reason; COMPLETED is hard: mandatory readiness gates satisfied,
zero open hard blockers, and an explicit founder acceptance statement.
Captain never converts intention into reality: planned/dispatched/
observed/proven stay distinct, and nothing here marks outcomes proven
without evidence.
"""
import hashlib
import json
import time
import uuid

from .world import WorldError

MISSION_STATES = (
    "CAPTURED", "INTERPRETING", "PLANNING", "AWAITING_EVIDENCE", "READY",
    "ACTIVE", "PARTIALLY_BLOCKED", "BLOCKED", "NEEDS_EBRAHIM", "VERIFYING",
    "COMPLETED", "FAILED", "CANCELLED", "SUPERSEDED",
)

ALLOWED_TRANSITIONS = {
    "CAPTURED": {"INTERPRETING", "CANCELLED"},
    "INTERPRETING": {"PLANNING", "NEEDS_EBRAHIM", "CANCELLED"},
    "PLANNING": {"AWAITING_EVIDENCE", "READY", "NEEDS_EBRAHIM", "CANCELLED"},
    "AWAITING_EVIDENCE": {"PLANNING", "READY", "BLOCKED", "NEEDS_EBRAHIM",
                          "CANCELLED"},
    "READY": {"ACTIVE", "NEEDS_EBRAHIM", "CANCELLED", "SUPERSEDED"},
    "ACTIVE": {"PARTIALLY_BLOCKED", "BLOCKED", "NEEDS_EBRAHIM", "VERIFYING",
               "FAILED", "CANCELLED", "SUPERSEDED"},
    "PARTIALLY_BLOCKED": {"ACTIVE", "BLOCKED", "NEEDS_EBRAHIM", "VERIFYING",
                          "FAILED", "CANCELLED"},
    "BLOCKED": {"ACTIVE", "PARTIALLY_BLOCKED", "NEEDS_EBRAHIM", "FAILED",
                "CANCELLED"},
    "NEEDS_EBRAHIM": {"PLANNING", "READY", "ACTIVE", "CANCELLED"},
    "VERIFYING": {"COMPLETED", "ACTIVE", "FAILED"},
    "COMPLETED": set(), "FAILED": set(), "CANCELLED": set(),
    "SUPERSEDED": set(),
}

NODE_KINDS = ("PROGRAM", "WORKSTREAM", "OBJECTIVE", "TASK")
NODE_PARENT = {"PROGRAM": None, "WORKSTREAM": "PROGRAM",
               "OBJECTIVE": "WORKSTREAM", "TASK": "OBJECTIVE"}
MAX_CHILDREN = 50
MAX_NODES = 500

BLOCKER_TYPES = (
    "MISSING_EVIDENCE", "MISSING_CAPABILITY", "EXTERNAL_DEPENDENCY",
    "NEEDS_EBRAHIM", "NEEDS_APPROVAL", "LEGAL_UNKNOWN", "POLICY_BLOCK",
    "SECURITY_BLOCK", "RESOURCE_BLOCK", "COST_BLOCK", "TECHNICAL_FAILURE",
    "CONTRADICTION", "STALE_INFORMATION", "DEPENDENCY_BLOCK",
    "TRUST_BOUNDARY_BLOCK",
)
HARD_BLOCKERS = ("NEEDS_EBRAHIM", "NEEDS_APPROVAL", "LEGAL_UNKNOWN",
                 "POLICY_BLOCK", "SECURITY_BLOCK", "TRUST_BOUNDARY_BLOCK")

CRITERION_STATUSES = ("PROPOSED_CRITERION", "FOUNDER_ACCEPTED_CRITERION",
                      "SYSTEM_REQUIRED_CRITERION",
                      "LEGAL_REQUIRED_CRITERION", "UNKNOWN_REQUIREMENT")

ASSUMPTION_STATUSES = ("UNTESTED", "SUPPORTED", "DISPROVEN", "CONFIRMED",
                       "STALE")


class MissionError(Exception):
    pass


class MissionAuthorityError(MissionError):
    pass


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class MissionBrain:
    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self.audit = kernel.audit
        self.readiness_provider = None  # wired by kernel (D15)
        self._d = self.store.read_json(
            "missions.json", {"missions": {}, "nodes": {}, "deps": {},
                              "blockers": {}, "decisions": {},
                              "risks": {}, "assumptions": {},
                              "questions": {}, "counterfactuals": {}})

    def _persist(self):
        self.store.write_json("missions.json", self._d)

    # ---------------- missions ----------------
    def create_mission(self, title, founder_intent, origin,
                       scope="GLOBAL", priority="NORMAL",
                       target_window=None):
        mid = _id("mi")
        self._d["missions"][mid] = {
            "mission_id": mid, "title": title, "origin": origin,
            "founder_intent": founder_intent, "desired_outcome": None,
            "scope": scope, "status": "CAPTURED", "priority": priority,
            "created_at": _now(), "target_window": target_window,
            "success_conditions": [], "failure_conditions": [],
            "constraints": [], "assumption_ids": [], "question_ids": [],
            "risk_ids": [], "decision_ids": [], "node_ids": [],
            "blocker_ids": [], "evidence_ids": [],
            "plans": [], "replan_required": False,
            "history": [{"at": _now(), "state": "CAPTURED",
                         "reason": "captured from founder intent"}],
            "completion_acceptance": None,
        }
        self._persist()
        self.audit.append({"event": "MISSION_CREATED", "id": mid,
                           "title": title})
        return dict(self._d["missions"][mid])

    def _m(self, mid):
        if mid not in self._d["missions"]:
            raise MissionError(f"unknown mission '{mid}'")
        return self._d["missions"][mid]

    def mission(self, mid):
        return dict(self._m(mid))

    def transition(self, mid, new_state, reason, evidence_ids=()):
        m = self._m(mid)
        cur = m["status"]
        if new_state not in MISSION_STATES:
            raise MissionError(f"unknown state '{new_state}'")
        if not reason or not reason.strip():
            raise MissionError("no state transition without a reason")
        if new_state not in ALLOWED_TRANSITIONS[cur]:
            raise MissionError(f"illegal transition {cur} -> {new_state}")
        if new_state == "COMPLETED":
            self._require_completion(m, evidence_ids)
        m["status"] = new_state
        m["history"].append({"at": _now(), "state": new_state,
                             "reason": reason,
                             "evidence_ids": list(evidence_ids)})
        self._persist()
        self.audit.append({"event": "MISSION_TRANSITION", "id": mid,
                           "from": cur, "to": new_state, "reason": reason})
        return dict(m)

    def _require_completion(self, m, evidence_ids):
        # COMPLETED must be difficult: readiness READY per the WIRED
        # readiness engine (D15: caller-supplied readiness dicts were a
        # completion-laundering hole — completion now consults the
        # authoritative engine itself, fail closed), no open hard
        # blockers, explicit founder acceptance, evidence attached.
        open_hard = [b for b in self._open_blockers(m["mission_id"])
                     if b["type"] in HARD_BLOCKERS]
        if open_hard:
            raise MissionError(
                f"cannot COMPLETE with open hard blockers: "
                f"{[b['type'] for b in open_hard]}")
        if self.readiness_provider is None:
            raise MissionError("COMPLETED refused: no readiness engine "
                               "attached — fail closed")
        readiness = self.readiness_provider.readiness(m["mission_id"])
        if readiness.get("level") != "READY":
            raise MissionError(
                f"COMPLETED requires engine-derived READY readiness (all "
                f"mandatory gates); engine says '{readiness.get('level')}' "
                "— caller-asserted readiness is never accepted")
        if not evidence_ids:
            raise MissionError("COMPLETED requires completion evidence — "
                               "task-done is never outcome-proven")
        subject = f"mission:{m['mission_id']}:completion"
        if self.k.authority.approval_state(subject) != "APPROVED":
            raise MissionAuthorityError(
                "COMPLETED requires explicit founder acceptance "
                f"(EBRAHIM_APPROVAL on '{subject}') — Captain cannot "
                "declare his own mission complete")
        m["completion_acceptance"] = subject

    # ---------------- success criteria ----------------
    def add_criterion(self, mid, text, status="PROPOSED_CRITERION",
                      authority_statement_id=None, mandatory=False):
        if status not in CRITERION_STATUSES:
            raise MissionError("unknown criterion status")
        if status == "FOUNDER_ACCEPTED_CRITERION" and \
                not authority_statement_id:
            raise MissionAuthorityError(
                "FOUNDER_ACCEPTED_CRITERION requires the founder's "
                "statement id — Captain cannot pretend Ebrahim approved "
                "a criterion")
        m = self._m(mid)
        crit = {"criterion_id": _id("cr"), "text": text, "status": status,
                "mandatory": bool(mandatory),
                "authority_statement_id": authority_statement_id,
                "created_at": _now()}
        m["success_conditions"].append(crit)
        self._persist()
        return dict(crit)

    # ---------------- decomposition ----------------
    def add_node(self, mid, kind, title, parent_id=None, owner="CAPTAIN",
                 required_capability=None, required_authority=None,
                 required_evidence=None, uncertainty="MEDIUM"):
        m = self._m(mid)
        if kind not in NODE_KINDS:
            raise MissionError(f"unknown node kind '{kind}'")
        if len(m["node_ids"]) >= MAX_NODES:
            raise MissionError("mission node limit reached — runaway "
                               "decomposition refused")
        expected_parent = NODE_PARENT[kind]
        if expected_parent is None:
            if parent_id is not None:
                raise MissionError("PROGRAM nodes attach to the mission")
        else:
            p = self._node(parent_id)
            if p["kind"] != expected_parent:
                raise MissionError(
                    f"{kind} must attach to a {expected_parent}")
            if len(p["children"]) >= MAX_CHILDREN:
                raise MissionError("child limit reached")
        nid = _id("nd")
        node = {"node_id": nid, "mission_id": mid, "kind": kind,
                "title": title, "parent": parent_id, "children": [],
                "owner": owner, "required_capability": required_capability,
                "required_authority": required_authority,
                "required_evidence": required_evidence,
                "status": "PLANNED", "blocker_ids": [], "result": None,
                "uncertainty": uncertainty, "created_at": _now()}
        self._d["nodes"][nid] = node
        m["node_ids"].append(nid)
        if parent_id:
            self._d["nodes"][parent_id]["children"].append(nid)
        self._d["deps"].setdefault(nid, [])
        self._persist()
        return dict(node)

    def _node(self, nid):
        if nid not in self._d["nodes"]:
            raise MissionError(f"unknown node '{nid}'")
        return self._d["nodes"][nid]

    def node(self, nid):
        return dict(self._node(nid))

    def set_node_status(self, nid, status, reason, evidence_ids=()):
        n = self._node(nid)
        allowed = ("PLANNED", "READY", "DISPATCHED", "ATTEMPTED",
                   "OBSERVED_DONE", "PROVEN_DONE", "FAILED", "CANCELLED")
        if status not in allowed:
            raise MissionError("unknown node status")
        if status == "PROVEN_DONE":
            if not evidence_ids:
                raise MissionError(
                    "PROVEN_DONE requires evidence appropriate to the "
                    "completion criterion — TASK_MARKED_DONE never implies "
                    "OUTCOME_PROVEN")
            for e in evidence_ids:
                self.k.world.evidence(e)  # must exist; never invented
        n["status"] = status
        n["result"] = {"reason": reason, "evidence_ids": list(evidence_ids),
                       "at": _now()}
        self._persist()
        return dict(n)

    # ---------------- dependency DAG ----------------
    def add_dependency(self, nid, depends_on):
        self._node(nid)
        self._node(depends_on)
        if depends_on == nid:
            raise MissionError("self-dependency refused")
        deps = self._d["deps"].setdefault(nid, [])
        if depends_on in deps:
            return list(deps)
        deps.append(depends_on)
        if self._has_cycle(nid):
            deps.remove(depends_on)
            raise MissionError("dependency cycle detected — refused")
        self._persist()
        return list(deps)

    def _has_cycle(self, start):
        seen, stack = set(), [start]
        path = set()

        def visit(n):
            if n in path:
                return True
            if n in seen:
                return False
            seen.add(n)
            path.add(n)
            for d in self._d["deps"].get(n, []):
                if visit(d):
                    return True
            path.discard(n)
            return False
        return visit(start)

    def unmet_dependencies(self, nid):
        out = []
        for d in self._d["deps"].get(nid, []):
            n = self._node(d)
            if n["status"] not in ("OBSERVED_DONE", "PROVEN_DONE"):
                out.append(d)
        return out

    def critical_path(self, mid):
        """Transitive-unlock ranking: which unfinished nodes block the
        most downstream nodes; plus founder/capability bottlenecks and
        parallelizable ready work. Optimizes for unlocking the mission,
        not raw task count."""
        m = self._m(mid)
        dependents = {n: 0 for n in m["node_ids"]}
        for n in m["node_ids"]:
            seen = set()
            stack = [n]
            while stack:
                cur = stack.pop()
                for other in m["node_ids"]:
                    if cur in self._d["deps"].get(other, []) and \
                            other not in seen:
                        seen.add(other)
                        stack.append(other)
            dependents[n] = len(seen)
        unfinished = [n for n in m["node_ids"]
                      if self._node(n)["status"] not in
                      ("OBSERVED_DONE", "PROVEN_DONE", "CANCELLED")]
        ranked = sorted(unfinished, key=lambda n: -dependents[n])
        parallel = [n for n in unfinished if not self.unmet_dependencies(n)
                    and not self._node(n)["blocker_ids"]]
        founder_bottlenecks = [b["blocker_id"] for b in
                               self._open_blockers(mid)
                               if b["type"] in ("NEEDS_EBRAHIM",
                                                "NEEDS_APPROVAL")]
        capability_bottlenecks = [b["blocker_id"] for b in
                                  self._open_blockers(mid)
                                  if b["type"] == "MISSING_CAPABILITY"]
        return {"high_leverage": [{"node_id": n,
                                   "unlocks": dependents[n]}
                                  for n in ranked[:5]],
                "parallelizable": parallel,
                "founder_bottlenecks": founder_bottlenecks,
                "capability_bottlenecks": capability_bottlenecks}

    # ---------------- blockers ----------------
    def raise_blocker(self, mid, btype, cause, affected_nodes=(),
                      possible_resolutions=(), authority_required=None,
                      evidence_required=None):
        if btype not in BLOCKER_TYPES:
            raise MissionError(f"unknown blocker type '{btype}'")
        m = self._m(mid)
        bid = _id("bl")
        b = {"blocker_id": bid, "mission_id": mid, "type": btype,
             "cause": cause, "affected_nodes": list(affected_nodes),
             "possible_resolutions": list(possible_resolutions),
             "authority_required": authority_required,
             "evidence_required": evidence_required,
             "first_seen": _now(), "last_checked": _now(),
             "status": "OPEN", "resolution": None}
        self._d["blockers"][bid] = b
        m["blocker_ids"].append(bid)
        for n in affected_nodes:
            self._node(n)["blocker_ids"].append(bid)
        self._persist()
        self.audit.append({"event": "MISSION_BLOCKER", "id": bid,
                           "type": btype, "mission": mid})
        return dict(b)

    def resolve_blocker(self, bid, reason, evidence_ids=()):
        b = self._d["blockers"].get(bid)
        if not b or b["status"] != "OPEN":
            raise MissionError("unknown or closed blocker")
        if b["type"] in HARD_BLOCKERS and not evidence_ids:
            raise MissionError(f"{b['type']} resolution requires evidence")
        b["status"] = "RESOLVED"
        b["resolution"] = {"reason": reason,
                           "evidence_ids": list(evidence_ids), "at": _now()}
        for n in b["affected_nodes"]:
            node = self._node(n)
            if bid in node["blocker_ids"]:
                node["blocker_ids"].remove(bid)
        self._persist()
        return dict(b)

    def _open_blockers(self, mid):
        return [dict(b) for b in self._d["blockers"].values()
                if b["mission_id"] == mid and b["status"] == "OPEN"]

    def open_blockers(self, mid):
        return self._open_blockers(mid)

    # ---------------- decisions ----------------
    def create_decision(self, mid, question, options, recommendation=None,
                        context="", evidence_ids=(), risks=(),
                        tradeoffs=(), required_authority="EBRAHIM"):
        m = self._m(mid)
        if recommendation is not None and recommendation not in options:
            raise MissionError("recommendation must be one of the options")
        did = _id("dc")
        d = {"decision_id": did, "mission_id": mid, "question": question,
             "context": context, "options": list(options),
             "recommendation": recommendation,
             "evidence_ids": list(evidence_ids), "risks": list(risks),
             "tradeoffs": list(tradeoffs),
             "required_authority": required_authority,
             "decision_status": "OPEN", "founder_choice": None,
             "created_at": _now(), "resolved_at": None,
             "superseded_by": None}
        self._d["decisions"][did] = d
        m["decision_ids"].append(did)
        self._persist()
        return dict(d)

    def resolve_decision(self, did, choice, actor,
                         authority_statement_id=None):
        d = self._d["decisions"].get(did)
        if not d or d["decision_status"] != "OPEN":
            raise MissionError("unknown or closed decision")
        if choice not in d["options"]:
            raise MissionError("choice must be one of the options")
        if d["required_authority"] == "EBRAHIM":
            if actor != "EBRAHIM" or not authority_statement_id:
                raise MissionAuthorityError(
                    "founder-authority decision: Captain cannot choose; an "
                    "explicit EBRAHIM statement id is required "
                    "(recommendation is not a choice)")
        d["decision_status"] = "RESOLVED"
        d["founder_choice"] = choice
        d["authority_statement_id"] = authority_statement_id
        d["resolved_at"] = _now()
        self._persist()
        self.audit.append({"event": "DECISION_RESOLVED", "id": did,
                           "choice": choice, "actor": actor})
        return dict(d)

    def decision_brief(self, did):
        d = self._d["decisions"].get(did)
        if not d:
            raise MissionError("unknown decision")
        return {
            "DECISION": d["question"],
            "WHY_NOW": d["context"],
            "OPTIONS": d["options"],
            "CAPTAIN_RECOMMENDS": d["recommendation"],
            "WHY": [self.k.world.evidence(e)["description"]
                    for e in d["evidence_ids"]
                    if e in self.k.world._d["evidence"]],
            "RISKS": d["risks"],
            "WHAT_THIS_UNLOCKS": [b["cause"] for b in
                                  self._open_blockers(d["mission_id"])
                                  if b["type"] in ("NEEDS_EBRAHIM",
                                                   "NEEDS_APPROVAL")],
            "WHAT_HAPPENS_IF_WE_WAIT": d["tradeoffs"],
            "NOTE": "recommendation is CAPTAIN_RECOMMENDATION — it is not "
                    "and can never become founder approval",
        }

    # ---------------- owner action engine ----------------
    def needs_ebrahim(self, mid=None):
        items = []
        for d in self._d["decisions"].values():
            if d["decision_status"] == "OPEN" and \
                    d["required_authority"] == "EBRAHIM" and \
                    (mid is None or d["mission_id"] == mid):
                items.append({
                    "kind": "DECISION", "id": d["decision_id"],
                    "mission_id": d["mission_id"],
                    "action": f"Decide: {d['question']}",
                    "why": d["context"] or "founder authority required",
                    "unlocks": d["tradeoffs"] or ["dependent workstreams"],
                    "if_delayed": "dependent nodes remain blocked",
                    "after": "Captain resumes dependent local tasks"})
        for b in self._d["blockers"].values():
            if b["status"] == "OPEN" and b["type"] in ("NEEDS_EBRAHIM",
                                                       "NEEDS_APPROVAL") \
                    and (mid is None or b["mission_id"] == mid):
                items.append({
                    "kind": "BLOCKER", "id": b["blocker_id"],
                    "mission_id": b["mission_id"],
                    "action": b["possible_resolutions"][0]
                    if b["possible_resolutions"] else b["cause"],
                    "why": b["cause"],
                    "unlocks": b["affected_nodes"],
                    "if_delayed": "affected nodes stay blocked",
                    "after": "Captain continues unblocked work"})
        batches = {}
        for it in items:
            batches.setdefault(it["mission_id"], []).append(it)
        return {"items": items, "batched_by_mission": batches}

    # ---------------- plans / replanning ----------------
    def _world_snapshot_hash(self):
        blob = json.dumps(self.k.world._d, sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()[:16]

    def add_plan_version(self, mid, reason, changes, assumptions=(),
                         decision_dependencies=()):
        m = self._m(mid)
        if not reason:
            raise MissionError("plan versions require a reason")
        v = {"plan_version": len(m["plans"]) + 1, "created_at": _now(),
             "reason": reason,
             "based_on_world_state": self._world_snapshot_hash(),
             "supersedes": m["plans"][-1]["plan_version"] if m["plans"]
             else None,
             "changes": list(changes), "assumptions": list(assumptions),
             "decision_dependencies": list(decision_dependencies)}
        m["plans"].append(v)  # append-only; previous plans never erased
        m["replan_required"] = False
        self._persist()
        self.audit.append({"event": "MISSION_PLAN_VERSION", "mission": mid,
                           "version": v["plan_version"], "reason": reason})
        return dict(v)

    def explain_plan_change(self, mid):
        m = self._m(mid)
        if len(m["plans"]) < 2:
            return {"changed": False, "versions": len(m["plans"])}
        cur, prev = m["plans"][-1], m["plans"][-2]
        return {"changed": True, "from_version": prev["plan_version"],
                "to_version": cur["plan_version"],
                "reason": cur["reason"], "changes": cur["changes"]}

    def counterfactual(self, mid, premise, projected_effects):
        self._m(mid)
        cid = _id("cf")
        c = {"counterfactual_id": cid, "mission_id": mid,
             "premise": premise, "projected_effects": list(projected_effects),
             "label": "COUNTERFACTUAL — scenario analysis, NOT a prediction "
                      "and NOT a plan",
             "created_at": _now()}
        self._d["counterfactuals"][cid] = c
        self._persist()
        return dict(c)

    # ---------------- risk / assumption / question registers ----------
    def add_risk(self, mid, description, category, likelihood, impact,
                 evidence_ids=(), mitigation="", trigger="",
                 owner="CAPTAIN"):
        bounded = ("LOW", "MEDIUM", "HIGH", "UNKNOWN")
        if likelihood not in bounded or impact not in bounded:
            raise MissionError(
                "likelihood/impact are bounded qualitative estimates "
                "(LOW/MEDIUM/HIGH/UNKNOWN) — fake numeric precision refused "
                "without quantitative evidence")
        m = self._m(mid)
        rid = _id("rk")
        r = {"risk_id": rid, "mission_id": mid, "description": description,
             "category": category, "likelihood_estimate": likelihood,
             "impact_estimate": impact, "evidence_ids": list(evidence_ids),
             "uncertainty": "HIGH" if not evidence_ids else "MEDIUM",
             "mitigation": mitigation, "trigger": trigger, "owner": owner,
             "status": "OPEN", "created_at": _now()}
        self._d["risks"][rid] = r
        m["risk_ids"].append(rid)
        self._persist()
        return dict(r)

    def add_assumption(self, mid, text, critical=False):
        m = self._m(mid)
        aid = _id("as")
        a = {"assumption_id": aid, "mission_id": mid, "text": text,
             "critical": bool(critical), "status": "UNTESTED",
             "evidence_ids": [], "created_at": _now()}
        self._d["assumptions"][aid] = a
        m["assumption_ids"].append(aid)
        self._persist()
        return dict(a)

    def set_assumption_status(self, aid, status, evidence_ids=()):
        a = self._d["assumptions"].get(aid)
        if not a:
            raise MissionError("unknown assumption")
        if status not in ASSUMPTION_STATUSES:
            raise MissionError("unknown assumption status")
        if status in ("SUPPORTED", "DISPROVEN", "CONFIRMED") and \
                not evidence_ids:
            raise MissionError(f"{status} requires evidence — assumptions "
                               "must not masquerade as facts")
        a["status"] = status
        a["evidence_ids"] = list(evidence_ids)
        if status == "DISPROVEN" and a["critical"]:
            self._m(a["mission_id"])["replan_required"] = True
            self.audit.append({"event": "MISSION_REPLAN_TRIGGERED",
                               "mission": a["mission_id"],
                               "cause": f"critical assumption {aid} "
                                        "disproven"})
        self._persist()
        return dict(a)

    def add_question(self, mid, question, why_it_matters,
                     answer_required_by=None, researchability="UNKNOWN",
                     capability_needed=None):
        m = self._m(mid)
        qid = _id("qu")
        q = {"question_id": qid, "mission_id": mid, "question": question,
             "why_it_matters": why_it_matters,
             "answer_required_by": answer_required_by,
             "researchability": researchability,
             "capability_needed": capability_needed,
             "current_answer": None, "confidence": None,
             "evidence_ids": [], "status": "OPEN", "created_at": _now()}
        self._d["questions"][qid] = q
        m["question_ids"].append(qid)
        self._persist()
        return dict(q)

    def answer_question(self, qid, answer, confidence, evidence_ids=()):
        q = self._d["questions"].get(qid)
        if not q:
            raise MissionError("unknown question")
        if not evidence_ids and confidence is not None and confidence > 0.5:
            raise MissionError("confident answers require evidence")
        q["current_answer"] = answer
        q["confidence"] = confidence
        q["evidence_ids"] = list(evidence_ids)
        q["status"] = "ANSWERED" if evidence_ids else "TENTATIVE"
        self._persist()
        return dict(q)

    # ---------------- founder status report ----------------
    def founder_status_report(self, readiness_engine=None):
        """Every line derives from persisted objects and carries the ids
        needed to reconstruct it. No theatre."""
        missions = []
        for m in self._d["missions"].values():
            if m["status"] in ("CANCELLED", "SUPERSEDED"):
                continue
            entry = {"mission_id": m["mission_id"], "title": m["title"],
                     "status": m["status"],
                     "open_blockers": [
                         {"id": b["blocker_id"], "type": b["type"]}
                         for b in self._open_blockers(m["mission_id"])],
                     "replan_required": m["replan_required"]}
            if readiness_engine is not None:
                entry["readiness"] = readiness_engine.readiness(
                    m["mission_id"])
            missions.append(entry)
        na = self.needs_ebrahim()
        local = []
        for m in self._d["missions"].values():
            if m["status"] in ("ACTIVE", "READY", "PARTIALLY_BLOCKED"):
                cp = self.critical_path(m["mission_id"])
                local.extend(cp["parallelizable"])
        return {"missions": missions,
                "needs_ebrahim": na["items"],
                "continuable_local_tasks": local,
                "derived_from": "missions.json/world.json (persisted state)"}
