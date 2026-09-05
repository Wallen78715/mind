"""Executive Brain (CM-01D).

Bounded executive planning intelligence. Transforms an Ebrahim
instruction into a structured, persistent, auditable plan.

PLANNING IS NOT EXECUTION. The brain builds plans and computes
*execution eligibility*; it performs no side effects. Eligibility is
denied unless: plan ACTIVE, task READY, dependencies DONE, capability
executable in the registry, required approvals explicitly APPROVED in
the authority model (a preference or "I like it" is NEVER approval),
and the task not already executed (duplicate/replay guard).

Priority is deterministic and explainable: an ordered factor tuple
(founder_priority, unblocked, approval-satisfied, urgency, dependency
depth) — no hidden psychological scoring of Ebrahim.
"""
import time
import uuid

from .memory import _record_hash
from .capability import EXECUTABLE_STATES, CapabilityState

TASK_READY = "READY"
TASK_BLOCKED = "BLOCKED"
TASK_NEEDS_EBRAHIM = "NEEDS_EBRAHIM"
TASK_DONE = "DONE"
TASK_FAILED = "FAILED"

PLAN_ACTIVE = "ACTIVE"
PLAN_SUPERSEDED = "SUPERSEDED"
PLAN_CANCELLED = "CANCELLED"
PLAN_STALE = "STALE"


class ExecutiveError(Exception):
    pass


class PlanIntegrityError(ExecutiveError):
    pass


class ExecutionRefused(ExecutiveError):
    pass


class ExecutiveBrain:
    FILE = "plans.json"

    def __init__(self, kernel):
        self.k = kernel
        self._load()

    # ---------- persistence ----------
    def _load(self):
        data = self.k.store.read_json(self.FILE)
        if data is None:
            data = {"captain_id": self.k.identity.captain_id, "plans": {},
                    "executed_tasks": []}
            self.k.store.write_json(self.FILE, data)
        if data.get("captain_id") != self.k.identity.captain_id:
            self._fail("plan store belongs to a foreign captain_id")
        for pid, plan in data["plans"].items():
            body = {k: v for k, v in plan.items() if k != "record_hash"}
            if _record_hash(body) != plan.get("record_hash"):
                self._fail(f"plan tampered/corrupt: {pid}")
        self._data = data
        self._plans = data["plans"]
        self._executed = set(data["executed_tasks"])

    def _fail(self, reason):
        self.k.audit.append({"event": "PLAN_INTEGRITY_FAILURE", "reason": reason})
        raise PlanIntegrityError(reason)

    def _persist(self):
        self._data["executed_tasks"] = sorted(self._executed)
        self.k.store.write_json(self.FILE, self._data)

    def _seal(self, plan):
        body = {k: v for k, v in plan.items() if k != "record_hash"}
        plan["record_hash"] = _record_hash(body)
        return plan

    # ---------- planning ----------
    def _goal_and_tasks(self, text, scope):
        low = text.lower()
        if "trailer" in low or "film" in low or "cut" in low:
            goal = {"goal_id": "goal-" + uuid.uuid4().hex,
                    "description": "produce reviewable Captain trailer plan",
                    "kind": "cinematic_production"}
            tasks = [
                {"desc": "Retrieve creator presentation preferences for scope",
                 "capability": "planning", "depends_on": [], "urgency": 2,
                 "founder_priority": 2},
                {"desc": "Draft 20s beat sheet honoring creator preferences",
                 "capability": "planning", "depends_on": [0], "urgency": 2,
                 "founder_priority": 2},
                {"desc": "Draft shot list", "capability": "planning",
                 "depends_on": [1], "urgency": 1, "founder_priority": 1},
                {"desc": "Submit production order to Hollywood Zero",
                 "capability": "hollywood_zero.production", "depends_on": [2],
                 "urgency": 1, "founder_priority": 2},
                {"desc": "Founder review of cut", "capability": "planning",
                 "depends_on": [3], "urgency": 1, "founder_priority": 3,
                 "requires_approval": "trailer_review_signoff"},
            ]
            risks = [{"risk": "Hollywood Zero not connected blocks production",
                      "severity": "HIGH"},
                     {"risk": "canon assets not yet approved", "severity": "MEDIUM"}]
        else:
            goal = {"goal_id": "goal-" + uuid.uuid4().hex,
                    "description": f"plan: {text.strip()}", "kind": "general"}
            tasks = [{"desc": f"Produce written plan for: {text.strip()}",
                      "capability": "planning", "depends_on": [], "urgency": 1,
                      "founder_priority": 1}]
            risks = []
        return goal, tasks, risks

    def build_plan(self, text, scope="GLOBAL", actor="EBRAHIM",
                   project=None) -> dict:
        if actor != "EBRAHIM":
            self.k.audit.append({"event": "PLAN_AUTHORITY_BLOCKED",
                                 "actor": actor})
            raise ExecutiveError("plans are built from Ebrahim instructions only")
        self.k.identity.verify_integrity()
        self.k.authority.record("EBRAHIM", "EBRAHIM_INSTRUCTION",
                                subject="plan:" + text[:60], detail=text)
        # retrieve relevant creator memory (scoped — never cross-project)
        pref = None
        try:
            eff = self.k.creator.effective("VISUAL_STYLE", scope)
            pref = eff["statement"] if eff else None
        except Exception:
            pref = None
        goal, raw_tasks, risks = self._goal_and_tasks(text, scope)

        tasks, blockers, approvals_required = [], [], []
        for i, rt in enumerate(raw_tasks):
            cap = rt["capability"]
            if not self.k.capabilities.known(cap):
                raise ExecutionRefused(
                    f"capability '{cap}' is not in the registry; "
                    "plans may not fabricate capabilities")
            truth = self.k.capabilities.truth(cap)
            state = CapabilityState(truth["state"])
            status = TASK_READY
            blocker = None
            if state not in EXECUTABLE_STATES:
                status = TASK_BLOCKED
                blocker = {"reason": f"capability '{cap}' is '{state.value}'",
                           "kind": "CAPABILITY"}
                blockers.append({**blocker, "task_index": i})
            approval = rt.get("requires_approval")
            if approval:
                approvals_required.append(approval)
                if status == TASK_READY:
                    status = TASK_NEEDS_EBRAHIM
            tasks.append({
                "task_id": "task-" + uuid.uuid4().hex,
                "desc": rt["desc"], "capability": cap,
                "capability_state": state.value,
                "depends_on": rt["depends_on"], "status": status,
                "blocker": blocker,
                "requires_approval": approval,
                "urgency": rt["urgency"],
                "founder_priority": rt["founder_priority"],
            })
        # deterministic explainable prioritization
        def depth(idx, seen=()):
            t = raw_tasks[idx]
            if not t["depends_on"]:
                return 0
            return 1 + max(depth(d) for d in t["depends_on"] if d not in seen)
        order = sorted(
            range(len(tasks)),
            key=lambda i: (-tasks[i]["founder_priority"],
                           0 if tasks[i]["status"] == TASK_READY else 1,
                           -tasks[i]["urgency"], depth(i), i))
        priority_factors = ("founder_priority desc", "unblocked first",
                           "urgency desc", "dependency depth asc",
                           "stable index")
        plan = {
            "plan_id": "plan-" + uuid.uuid4().hex,
            "captain_id": self.k.identity.captain_id,
            "goal": goal, "project": project or scope, "scope": scope,
            "command_text": text, "creator_preference_used": pref,
            "tasks": tasks, "risks": risks,
            "blockers": blockers,
            "approvals_required": sorted(set(approvals_required)),
            "priority_order": [tasks[i]["task_id"] for i in order],
            "priority_factors": priority_factors,
            "status": PLAN_ACTIVE, "version": 1,
            "supersedes": None, "superseded_by": None,
            "created_at": time.time(), "updated_at": time.time(),
            "provenance": {"actor": actor,
                           "session_id": self.k.identity.session_id,
                           "boot_id": self.k.identity.boot_id},
        }
        self._seal(plan)
        self._plans[plan["plan_id"]] = plan
        self._persist()
        self.k.audit.append({"event": "PLAN_BUILT", "plan_id": plan["plan_id"],
                             "scope": scope, "tasks": len(tasks),
                             "blocked": len(blockers),
                             "approvals_required": plan["approvals_required"]})
        return dict(plan)

    # ---------- plan lifecycle ----------
    def get_plan(self, plan_id):
        if plan_id not in self._plans:
            raise ExecutiveError(f"unknown plan '{plan_id}'")
        return dict(self._plans[plan_id])

    def _mutate(self, plan_id, **changes):
        plan = self._plans[plan_id]
        plan.update(changes)
        plan["updated_at"] = time.time()
        self._seal(plan)
        self._persist()

    def cancel(self, plan_id, actor="EBRAHIM"):
        if actor != "EBRAHIM":
            raise ExecutiveError("only Ebrahim cancels plans")
        self.get_plan(plan_id)
        self._mutate(plan_id, status=PLAN_CANCELLED)
        self.k.audit.append({"event": "PLAN_CANCELLED", "plan_id": plan_id})

    def mark_stale(self, plan_id, reason=""):
        self.get_plan(plan_id)
        self._mutate(plan_id, status=PLAN_STALE)
        self.k.audit.append({"event": "PLAN_STALE", "plan_id": plan_id,
                             "reason": reason})

    def replan(self, plan_id, actor="EBRAHIM"):
        old = self.get_plan(plan_id)
        if old["status"] not in (PLAN_ACTIVE, PLAN_STALE):
            raise ExecutiveError(f"cannot replan plan in status '{old['status']}'")
        new = self.build_plan(old["command_text"], scope=old["scope"],
                              actor=actor, project=old["project"])
        stored = self._plans[new["plan_id"]]
        stored["supersedes"] = plan_id
        stored["version"] = old["version"] + 1
        self._seal(stored)
        self._mutate(plan_id, status=PLAN_SUPERSEDED,
                     superseded_by=new["plan_id"])
        self.k.audit.append({"event": "PLAN_SUPERSEDED", "old": plan_id,
                             "new": new["plan_id"]})
        return dict(stored)

    def set_task_status(self, plan_id, task_id, status, note=""):
        if status not in (TASK_DONE, TASK_FAILED):
            raise ExecutiveError("only DONE/FAILED may be reported here")
        plan = self._plans[self.get_plan(plan_id)["plan_id"]]
        for t in plan["tasks"]:
            if t["task_id"] == task_id:
                t["status"] = status
                self._seal(plan)
                self._persist()
                self.k.audit.append({"event": "TASK_STATUS", "plan_id": plan_id,
                                     "task_id": task_id, "status": status,
                                     "note": note})
                return dict(t)
        raise ExecutiveError(f"unknown task '{task_id}'")

    # ---------- execution eligibility (NOT execution) ----------
    def execution_eligibility(self, plan_id, task_id) -> dict:
        plan = self.get_plan(plan_id)
        task = next((t for t in plan["tasks"] if t["task_id"] == task_id), None)
        if task is None:
            raise ExecutiveError(f"unknown task '{task_id}'")
        reasons = []
        if plan["status"] != PLAN_ACTIVE:
            reasons.append(f"plan status is '{plan['status']}' (stale/cancelled/"
                           "superseded plans never execute)")
        if task_id in self._executed:
            reasons.append("task already executed (duplicate/replay refused)")
        if task["status"] == TASK_FAILED:
            reasons.append("task previously FAILED; needs replan")
        if task["status"] == TASK_DONE:
            reasons.append("task already DONE")
        by_index = {i: t for i, t in enumerate(plan["tasks"])}
        for d in task["depends_on"]:
            dep = by_index[d]
            if dep["status"] != TASK_DONE:
                reasons.append(f"dependency not DONE: '{dep['desc']}' "
                               f"({dep['status']})")
        truth = self.k.capabilities.truth(task["capability"])
        if CapabilityState(truth["state"]) not in EXECUTABLE_STATES:
            reasons.append(f"capability '{task['capability']}' is "
                           f"'{truth['state']}'")
        approval = task.get("requires_approval")
        if approval:
            state = self.k.authority.approval_state(approval)
            if state != "APPROVED":
                reasons.append(f"approval '{approval}' is '{state}' — explicit "
                               "EBRAHIM_APPROVAL required (preferences and "
                               "'I like it' are not approval)")
        eligible = not reasons
        self.k.audit.append({"event": "EXECUTION_ELIGIBILITY",
                             "plan_id": plan_id, "task_id": task_id,
                             "eligible": eligible, "reasons": reasons})
        return {"eligible": eligible, "reasons": reasons,
                "task": dict(task), "plan_status": plan["status"]}

    def record_execution(self, plan_id, task_id):
        """Marks a task as consumed for execution. Refuses unless eligible."""
        check = self.execution_eligibility(plan_id, task_id)
        if not check["eligible"]:
            raise ExecutionRefused("; ".join(check["reasons"]))
        self._executed.add(task_id)
        self._persist()
        self.k.audit.append({"event": "EXECUTION_RECORDED",
                             "plan_id": plan_id, "task_id": task_id})
        return True

    # ---------- founder situational summary ----------
    def situation(self, plan_id) -> dict:
        plan = self.get_plan(plan_id)
        buckets = {"DONE": [], "NEXT": [], "BLOCKED": [], "NEEDS_EBRAHIM": [],
                   "FAILED": []}
        by_index = {i: t for i, t in enumerate(plan["tasks"])}
        for i, t in enumerate(plan["tasks"]):
            if t["status"] == TASK_DONE:
                buckets["DONE"].append(t["desc"])
            elif t["status"] == TASK_FAILED:
                buckets["FAILED"].append(t["desc"])
            elif t["status"] == TASK_BLOCKED:
                buckets["BLOCKED"].append(f"{t['desc']} — {t['blocker']['reason']}")
            elif t.get("requires_approval") and \
                    self.k.authority.approval_state(t["requires_approval"]) != "APPROVED":
                buckets["NEEDS_EBRAHIM"].append(
                    f"{t['desc']} — awaiting approval '{t['requires_approval']}'")
            elif all(by_index[d]["status"] == TASK_DONE for d in t["depends_on"]):
                buckets["NEXT"].append(t["desc"])
        return {"plan_id": plan_id, "status": plan["status"], **buckets}
