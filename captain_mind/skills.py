"""Skill Engine (CM-01F).

Reusable bounded skills. A skill NEVER inherits more authority than the
command invoking it: authority_required is checked against the CALLER's
actor, and the skill body runs with exactly that caller context. Skills
declare required capabilities; the registry truth gates every
invocation (CREATE_TRAILER truthfully blocks on Hollywood Zero
NOT CONNECTED — no fake external execution).

Lifecycle: DRAFT -> TESTED -> (APPROVED if material) -> ACTIVE ->
DEPRECATED / REVOKED. Updates create version lineage; history is never
rewritten. Captain may PROPOSE new skills from repeated successes; a
proposal grants no permission by itself.
"""
import time
import uuid

from .memory import _record_hash
from .capability import CapabilityState, EXECUTABLE_STATES

SKILL_STATUSES = ("DRAFT", "TESTED", "APPROVED", "ACTIVE", "DEPRECATED",
                  "REVOKED")
MAX_INVOCATION_DEPTH = 3
MAX_WORKERS_PER_INVOCATION = 4


class SkillError(Exception):
    pass


class SkillIntegrityError(SkillError):
    pass


class SkillAuthorityError(SkillError):
    pass


class SkillRefused(SkillError):
    pass


class SkillEngine:
    FILE = "skills.json"
    MATERIAL_CAPS = ("hollywood_zero.production", "video_generation",
                     "captain_voice", "captain_body_3d", "external_network")

    def __init__(self, kernel):
        self.k = kernel
        self._impl = {}
        self._load()
        self._register_builtin_skills()

    # ---------- persistence ----------
    def _load(self):
        data = self.k.store.read_json(self.FILE)
        if data is None:
            data = {"captain_id": self.k.identity.captain_id, "skills": {},
                    "invocations": [], "proposals": {}}
            self.k.store.write_json(self.FILE, data)
        if data.get("captain_id") != self.k.identity.captain_id:
            self._fail("skill store belongs to a foreign captain_id")
        for sid, rec in data["skills"].items():
            body = {k: v for k, v in rec.items() if k != "record_hash"}
            if _record_hash(body) != rec.get("record_hash"):
                self._fail(f"skill record tampered/corrupt: {sid}")
        self._data = data
        self._invocations = set(data["invocations"])

    def _fail(self, reason):
        self.k.audit.append({"event": "SKILL_INTEGRITY_FAILURE",
                             "reason": reason})
        raise SkillIntegrityError(reason)

    def _persist(self):
        self._data["invocations"] = sorted(self._invocations)
        self.k.store.write_json(self.FILE, self._data)

    def _seal(self, rec):
        body = {k: v for k, v in rec.items() if k != "record_hash"}
        rec["record_hash"] = _record_hash(body)
        return rec

    # ---------- definition & lifecycle ----------
    def define_skill(self, name, description, authority_required,
                     capabilities_required, inputs, outputs, impl,
                     preconditions=(), steps=(), owner="EBRAHIM",
                     supersedes=None):
        if authority_required not in ("EBRAHIM", "CAPTAIN"):
            raise SkillError("authority_required must be EBRAHIM or CAPTAIN")
        for cap in capabilities_required:
            if not self.k.capabilities.known(cap):
                raise SkillRefused(
                    f"skill declares unknown capability '{cap}' — "
                    "capability fabrication refused")
        version = 1
        if supersedes:
            if supersedes not in self._data["skills"]:
                raise SkillError(f"unknown predecessor '{supersedes}'")
            prev = self._data["skills"][supersedes]
            if prev["status"] == "REVOKED":
                raise SkillRefused("cannot version from a REVOKED skill")
            version = prev["version"] + 1
        sid = "skill-" + uuid.uuid4().hex
        rec = {
            "skill_id": sid, "name": name, "version": version,
            "description": description, "owner": owner,
            "authority_required": authority_required,
            "capabilities_required": list(capabilities_required),
            "inputs": list(inputs), "outputs": list(outputs),
            "preconditions": list(preconditions), "steps": list(steps),
            "status": "DRAFT", "tests": [],
            "provenance": {"session_id": self.k.identity.session_id,
                           "defined_by": owner},
            "created_at": time.time(), "updated_at": time.time(),
            "rollback": supersedes,
            "supersedes": supersedes, "superseded_by": None,
            "audit_requirements": ["invocation", "result", "refusal"],
            "captain_id": self.k.identity.captain_id,
        }
        self._seal(rec)
        self._data["skills"][sid] = rec
        if supersedes:
            prev = self._data["skills"][supersedes]
            prev["superseded_by"] = sid
            prev["status"] = "DEPRECATED"
            prev["updated_at"] = time.time()
            self._seal(prev)
        self._impl[sid] = impl
        self._persist()
        self.k.audit.append({"event": "SKILL_DEFINED", "skill_id": sid,
                             "name": name, "version": version})
        return dict(rec)

    def run_skill_tests(self, skill_id, test_fn):
        rec = self._get(skill_id)
        result = bool(test_fn(self.k))
        stored = self._data["skills"][skill_id]
        stored["tests"].append({"passed": result, "at": time.time()})
        if result and stored["status"] == "DRAFT":
            stored["status"] = "TESTED"
        stored["updated_at"] = time.time()
        self._seal(stored)
        self._persist()
        self.k.audit.append({"event": "SKILL_TESTED", "skill_id": skill_id,
                             "passed": result})
        if not result:
            raise SkillRefused(f"skill '{rec['name']}' failed its tests")
        return dict(stored)

    def activate(self, skill_id, actor="EBRAHIM"):
        rec = self._get(skill_id)
        if rec["status"] not in ("TESTED", "APPROVED"):
            raise SkillRefused(
                f"skill in status '{rec['status']}' cannot be activated "
                "(untested drafts and revoked skills never activate)")
        material = any(c in self.MATERIAL_CAPS
                       for c in rec["capabilities_required"])
        subject = f"skill:{rec['name']}:v{rec['version']}"
        if material and not self.k.authority.is_approved(subject):
            self.k.audit.append({"event": "SKILL_ACTIVATION_REFUSED",
                                 "skill_id": skill_id,
                                 "reason": "material capability requires "
                                           "explicit Ebrahim approval"})
            raise SkillAuthorityError(
                f"skill touches material capabilities and '{subject}' has no "
                "EBRAHIM_APPROVAL — silent permission expansion refused")
        stored = self._data["skills"][skill_id]
        stored["status"] = "ACTIVE"
        stored["updated_at"] = time.time()
        self._seal(stored)
        self._persist()
        self.k.audit.append({"event": "SKILL_ACTIVATED", "skill_id": skill_id,
                             "actor": actor})
        return dict(stored)

    def revoke(self, skill_id, actor="EBRAHIM"):
        if actor != "EBRAHIM":
            raise SkillAuthorityError("only Ebrahim revokes skills")
        stored = self._data["skills"][self._get(skill_id)["skill_id"]]
        stored["status"] = "REVOKED"
        stored["updated_at"] = time.time()
        self._seal(stored)
        self._persist()
        self.k.audit.append({"event": "SKILL_REVOKED", "skill_id": skill_id})
        return dict(stored)

    def _get(self, skill_id):
        if skill_id not in self._data["skills"]:
            raise SkillError(f"unknown skill '{skill_id}'")
        return dict(self._data["skills"][skill_id])

    def find(self, name):
        matches = [s for s in self._data["skills"].values()
                   if s["name"] == name]
        if not matches:
            raise SkillError(f"no skill named '{name}'")
        matches.sort(key=lambda s: s["version"])
        return dict(matches[-1])

    # ---------- invocation (authority ceiling enforced) ----------
    def invoke(self, skill_id, inputs, actor, invocation_id=None,
               _depth=0) -> dict:
        rec = self._get(skill_id)
        invocation_id = invocation_id or ("inv-" + uuid.uuid4().hex)
        def refuse(reason):
            self.k.audit.append({"event": "SKILL_REFUSED",
                                 "skill_id": skill_id,
                                 "invocation_id": invocation_id,
                                 "reason": reason})
            raise SkillRefused(reason)
        if _depth > MAX_INVOCATION_DEPTH:
            refuse(f"recursion depth {_depth} exceeds bound "
                   f"{MAX_INVOCATION_DEPTH} — runaway refused")
        if invocation_id in self._invocations:
            refuse("replayed invocation_id refused")
        if rec["status"] != "ACTIVE":
            refuse(f"skill status is '{rec['status']}' — only ACTIVE skills run")
        # authority ceiling: skill never exceeds its caller
        if rec["authority_required"] == "EBRAHIM" and actor != "EBRAHIM":
            self.k.audit.append({"event": "SKILL_PRIVILEGE_ESCALATION_BLOCKED",
                                 "skill_id": skill_id, "actor": actor})
            raise SkillAuthorityError(
                f"skill '{rec['name']}' requires EBRAHIM authority; caller "
                f"'{actor}' cannot lend it what it does not have")
        for cap in rec["capabilities_required"]:
            truth = self.k.capabilities.truth(cap)
            if CapabilityState(truth["state"]) not in EXECUTABLE_STATES:
                self._invocations.add(invocation_id)
                self._persist()
                self.k.audit.append({"event": "SKILL_BLOCKED_TRUTHFULLY",
                                     "skill_id": skill_id,
                                     "invocation_id": invocation_id,
                                     "capability": cap,
                                     "state": truth["state"]})
                return {"status": "BLOCKED", "skill": rec["name"],
                        "invocation_id": invocation_id,
                        "blocked_capability": cap,
                        "capability_state": truth["state"],
                        "result": None,
                        "note": "no fake execution; capability truth blocks"}
        missing = [i for i in rec["inputs"] if i not in inputs]
        if missing:
            refuse(f"malformed input: missing {missing}")
        ctx = {"kernel": self.k, "actor": actor, "depth": _depth,
               "workers_spawned": 0,
               "max_workers": MAX_WORKERS_PER_INVOCATION,
               "invoke_sub": lambda name, sub_inputs: self.invoke(
                   self.find(name)["skill_id"], sub_inputs, actor,
                   _depth=_depth + 1)}
        self._invocations.add(invocation_id)
        self._persist()
        self.k.audit.append({"event": "SKILL_INVOKED", "skill_id": skill_id,
                             "invocation_id": invocation_id, "actor": actor,
                             "depth": _depth})
        result = self._impl[skill_id](ctx, inputs)
        if ctx["workers_spawned"] > MAX_WORKERS_PER_INVOCATION:
            refuse("worker bound exceeded")
        self.k.audit.append({"event": "SKILL_RESULT", "skill_id": skill_id,
                             "invocation_id": invocation_id,
                             "status": "COMPLETED"})
        return {"status": "COMPLETED", "skill": rec["name"],
                "invocation_id": invocation_id, "result": result}

    # ---------- skill learning (proposal only) ----------
    def propose_skill(self, name, description, evidence_invocations):
        if not evidence_invocations or len(evidence_invocations) < 2:
            raise SkillRefused("skill proposals require >=2 evidence "
                               "invocations of a repeated successful pattern")
        pid = "skillprop-" + uuid.uuid4().hex
        self._data["proposals"][pid] = {
            "proposal_id": pid, "name": name, "description": description,
            "evidence": list(evidence_invocations), "status": "PROPOSED",
            "created_at": time.time()}
        self._persist()
        self.k.authority.record("CAPTAIN", "CAPTAIN_RECOMMENDATION",
                                subject=f"skill-proposal:{name}",
                                detail=description)
        self.k.audit.append({"event": "SKILL_PROPOSED", "proposal_id": pid})
        return dict(self._data["proposals"][pid])

    # ---------- built-in synthetic/local skills ----------
    def _register_builtin_skills(self):
        if any(s["name"] == "CREATE_PROJECT_PLAN"
               for s in self._data["skills"].values()):
            for s in self._data["skills"].values():
                if s["skill_id"] not in self._impl:
                    self._impl[s["skill_id"]] = _BUILTIN_IMPLS.get(s["name"],
                                                                   _no_impl)
            return
        for name, (desc, auth, caps, ins, outs, impl) in _BUILTINS.items():
            rec = self.define_skill(name, desc, auth, caps, ins, outs, impl)
            self.run_skill_tests(rec["skill_id"], _BUILTIN_TESTS[name])
            try:
                self.activate(rec["skill_id"])
            except SkillAuthorityError:
                # material skill without founder approval stays TESTED —
                # refusal already audited by activate(); nothing is faked
                pass


def _no_impl(ctx, inputs):
    raise SkillError("skill implementation not loaded in this runtime")


def _impl_create_project_plan(ctx, inputs):
    k = ctx["kernel"]
    plan = k.exec_brain.build_plan(inputs["command"],
                                   scope=inputs.get("scope", "GLOBAL"),
                                   actor=ctx["actor"])
    return {"plan_id": plan["plan_id"], "tasks": len(plan["tasks"]),
            "blocked": len(plan["blockers"])}


def _impl_prepare_review_brief(ctx, inputs):
    k = ctx["kernel"]
    s = k.exec_brain.situation(inputs["plan_id"])
    return {"brief": {"done": s["DONE"], "next": s["NEXT"],
                      "blocked": s["BLOCKED"],
                      "needs_ebrahim": s["NEEDS_EBRAHIM"],
                      "failed": s["FAILED"]}}


def _impl_compare_capabilities(ctx, inputs):
    k = ctx["kernel"]
    out = {}
    for cap in inputs["capabilities"]:
        out[cap] = k.capabilities.truth(cap)["state"] \
            if k.capabilities.known(cap) else "UNKNOWN (not in registry)"
    return {"comparison": out}


def _impl_create_trailer(ctx, inputs):  # pragma: no cover — capability-blocked
    raise SkillError("unreachable while hollywood_zero.production is not "
                     "executable; invocation is blocked before the body runs")


_BUILTINS = {
    "CREATE_PROJECT_PLAN": (
        "Build a structured executive plan from a founder command",
        "EBRAHIM", ["planning", "executive_planning"], ["command"],
        ["plan_id"], _impl_create_project_plan),
    "PREPARE_REVIEW_BRIEF": (
        "Summarize a plan's situation for founder review",
        "EBRAHIM", ["planning"], ["plan_id"], ["brief"],
        _impl_prepare_review_brief),
    "COMPARE_CAPABILITIES": (
        "Report registry truth for a list of capabilities",
        "CAPTAIN", ["planning"], ["capabilities"], ["comparison"],
        _impl_compare_capabilities),
    "CREATE_TRAILER": (
        "Produce a trailer via Hollywood Zero (blocks until adapter proven)",
        "EBRAHIM", ["planning", "hollywood_zero.production"], ["concept"],
        ["production_order"], _impl_create_trailer),
}

_BUILTIN_IMPLS = {n: v[5] for n, v in _BUILTINS.items()}

_BUILTIN_TESTS = {
    "CREATE_PROJECT_PLAN": lambda k: k.capabilities.known("executive_planning"),
    "PREPARE_REVIEW_BRIEF": lambda k: hasattr(k.exec_brain, "situation"),
    "COMPARE_CAPABILITIES": lambda k: k.capabilities.known("planning"),
    "CREATE_TRAILER": lambda k: k.capabilities.known("hollywood_zero.production"),
}
