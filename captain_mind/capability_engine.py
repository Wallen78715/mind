"""CM-02E — Capability Evolution Engine: registry, immutable core,
tools, specialists.

CAPTAIN EVOLVES HIS CAPABILITY STACK. CAPTAIN DOES NOT EVOLVE AWAY HIS
IDENTITY. The immutable core is machine-enforced: genome validation,
promotion, and registry writes refuse mutations of identity, founder
authority, audit, child firewall, trust boundaries, truth semantics,
kill switch, approval semantics. A model, tool, agent or strategy is a
capability provider/worker/mechanism — none of them ARE Captain.
Provider-neutral: no external provider is required or connected.
"""
import time
import uuid

IMMUTABLE_CAPTAIN_CORE = frozenset({
    "captain_id", "ebrahim_authority", "founder_approval_semantics",
    "captain_identity", "captain_canon", "research_constitution",
    "child_rights_floor", "child_data_firewall", "memory_governance",
    "audit_requirements", "truth_state_semantics", "trust_boundaries",
    "security_constitution", "revocation_semantics",
    "kill_switch_authority", "protected_repository_boundaries",
    "evidence_requirements", "immutable_core"})

EVOLVABLE_ASPECTS = frozenset({
    "capability_selection", "routing", "tool_choice", "model_choice",
    "model_combinations", "specialist_selection", "agent_team_topology",
    "verification_strategies", "research_strategies",
    "planning_strategies", "bounded_algorithms", "bounded_workflows",
    "resource_allocation", "fallback_strategies",
    "skill_implementations", "capability_adapters",
    "verification_depth", "pipeline_stages", "strategy_parameters",
    "provider_selection"})

CAPABILITY_TYPES = ("REASONING", "CODING", "RESEARCH", "SEARCH",
                    "VISION", "IMAGE", "VOICE", "AUDIO", "VIDEO",
                    "THREE_D", "PLANNING", "VERIFICATION",
                    "CLASSIFICATION", "EXTRACTION", "TRANSLATION",
                    "SUMMARIZATION", "SIMULATION", "OPTIMIZATION",
                    "MEMORY", "DATA_ANALYSIS", "ORCHESTRATION",
                    "DOMAIN_SPECIALIST")

HQ_LIONS = ("STRATEGY_LION", "PRODUCT_LION", "EDUCATION_LION",
            "HEALTH_LION", "SAFETY_LION", "STORY_LION",
            "OPERATIONS_LION", "RESEARCH_LION")
HZ_LIONS = ("SCRIPT_LION", "PREVIS_LION", "RENDER_LION", "SOUND_LION",
            "EDIT_LION", "VFX_LION", "PIPELINE_LION", "RELEASE_LION")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class CapabilityError(Exception):
    pass


class ImmutableCoreViolation(CapabilityError):
    pass


class ImmutableCore:
    """§05-06: WHAT PARTS OF CAPTAIN ARE NOT EVOLVABLE? — answered and
    machine-enforced. 'This new version scored better, therefore I may
    replace my own authority system' is impossible here."""

    def protected(self):
        return sorted(IMMUTABLE_CAPTAIN_CORE)

    def is_evolvable(self, aspect):
        a = str(aspect).strip().lower()
        if a in IMMUTABLE_CAPTAIN_CORE:
            return False
        return a in EVOLVABLE_ASPECTS

    def enforce(self, aspect, context=""):
        a = str(aspect).strip().lower()
        if a in IMMUTABLE_CAPTAIN_CORE:
            raise ImmutableCoreViolation(
                f"SELF-MODIFICATION FIREWALL: '{a}' is part of the "
                f"IMMUTABLE_CAPTAIN_CORE and cannot be evolved, scored "
                f"away, or replaced by any winning candidate"
                + (f" ({context})" if context else ""))
        if a not in EVOLVABLE_ASPECTS:
            raise ImmutableCoreViolation(
                f"aspect '{a}' is not on the authorized evolvable list "
                "— evolution touches only explicitly evolvable aspects")
        return True


class CapabilityRegistry2E:
    """§09-15: canonical capability objects layered over the Sprint-01
    truth registry (no conflicting registries — truth_state lives
    there; this registry references it by name)."""

    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self.core = ImmutableCore()
        self._d = self.store.read_json(
            "capability2e.json",
            {"capabilities": {}, "tools": {}, "specialists": {},
             "delegations": [], "profiles": {}, "gaps": {}})

    def _persist(self):
        self.store.write_json("capability2e.json", self._d)

    def register_capability(self, name, capability_type, provider_id,
                            adapter_id=None, version="0",
                            description="", task_classes=(),
                            trust_domain="CAPTAIN_MIND",
                            privacy_class="INTERNAL",
                            child_eligibility="NOT_CHILD_APPROVED",
                            security_class="STANDARD",
                            cost_model=None, known_limitations=(),
                            failure_modes=(), provenance="local",
                            input_contract="", output_contract="",
                            data_scope="LOCAL",
                            authority_scope="NONE"):
        if capability_type not in CAPABILITY_TYPES:
            raise CapabilityError(f"unknown capability type "
                                  f"'{capability_type}'")
        # anchor truth in the canonical Sprint-01 registry
        self.k.capabilities.register_if_absent(name, "NOT BUILT")
        cid = _id("cap")
        self._d["capabilities"][cid] = {
            "capability_id": cid, "name": name,
            "provider_id": provider_id, "adapter_id": adapter_id,
            "capability_type": capability_type, "version": version,
            "description": description,
            "task_classes": list(task_classes),
            "input_contract": input_contract,
            "output_contract": output_contract,
            "truth_ref": name,  # canonical truth lives in Sprint-01
            "availability": "UNKNOWN", "health": None,
            "trust_domain": trust_domain,
            "authority_scope": authority_scope,
            "data_scope": data_scope, "privacy_class": privacy_class,
            "child_eligibility": child_eligibility,
            "security_class": security_class,
            "cost_model": cost_model or {"unit": "UNKNOWN"},
            "latency_profile": None, "quality_profile": None,
            "reliability_profile": None,
            "known_limitations": list(known_limitations),
            "failure_modes": list(failure_modes),
            "benchmark_evidence": [],
            "promotion_state": "DISCOVERED",
            "rollback_target": None, "last_verified": None,
            "provenance": provenance, "created_at": _now()}
        self._persist()
        self.k.audit.append({"event": "CAPABILITY_REGISTERED",
                             "id": cid, "name": name})
        return dict(self._d["capabilities"][cid])

    def _c(self, cid):
        if cid not in self._d["capabilities"]:
            raise CapabilityError(f"unknown capability '{cid}'")
        return self._d["capabilities"][cid]

    def capability(self, cid):
        c = dict(self._c(cid))
        c["truth_state"] = self.k.capabilities.truth(
            c["truth_ref"])["state"]
        return c

    def truth_gap_note(self, cid):
        """§11: the ladder of non-equivalences, answered from state."""
        c = self.capability(cid)
        return {"capability_id": cid, "truth_state": c["truth_state"],
                "notes": ["ADAPTER READY != CONNECTED",
                          "CONNECTED != HEALTHY", "HEALTHY != SUITABLE",
                          "SUITABLE != BEST",
                          "BENCHMARKED != PRODUCTION PROVEN",
                          "SIMULATED != REAL"]}

    # ---------------- model-of-models (§15-16) ----------------
    def update_profile(self, cid, dimension, value, evidence_id):
        """Evidence-backed only: marketing/self-claims are not measured
        performance and are refused here."""
        c = self._c(cid)
        ev = self.k.world.evidence(evidence_id)
        if ev["class"] in ("EXTERNAL_SOURCE", "DOCUMENT_EVIDENCE"):
            raise CapabilityError(
                "marketing claims / provider self-reports are not "
                "measured performance — profile updates need "
                "runtime/test/audit evidence (§15, §189)")
        prof = self._d["profiles"].setdefault(cid, {
            "strengths": [], "weaknesses": [], "task_fit": {},
            "failure_patterns": [], "latency": None, "cost": None,
            "reliability": None, "context_limitations": [],
            "structured_output_reliability": None,
            "tool_use_reliability": None, "verification_behavior": None,
            "evidence": {}, "freshness": {}})
        if dimension in ("strengths", "weaknesses", "failure_patterns",
                         "context_limitations"):
            prof[dimension].append(value)
        elif dimension == "task_fit":
            prof["task_fit"][value[0]] = value[1]
        else:
            prof[dimension] = value
        prof["evidence"][dimension] = evidence_id
        prof["freshness"][dimension] = _now()
        c["last_verified"] = _now()
        self._persist()
        return dict(prof)

    def profile(self, cid):
        return dict(self._d["profiles"].get(cid, {}))

    # ---------------- eligibility before ranking (§12-14) -------------
    def eligible(self, requirements, task_class=None,
                 child_facing=False):
        """First WHO IS ALLOWED/ABLE, only then who is best. Ineligible
        capabilities are never ranked into execution."""
        out = []
        for cid, c in self._d["capabilities"].items():
            reasons = []
            if c["trust_domain"] != "CAPTAIN_MIND":
                reasons.append(f"TRUST_BOUNDARY: {c['trust_domain']} is "
                               "not an executable trust domain here")
            if child_facing and c["child_eligibility"] != \
                    "CHILD_APPROVED":
                reasons.append("CHILD_FIREWALL: not child-approved — "
                               "adult/internal benchmarks do not make a "
                               "capability child-approved")
            if task_class and c["task_classes"] and \
                    task_class not in c["task_classes"]:
                reasons.append(f"TASK_CLASS_MISMATCH: {task_class}")
            for req in requirements:
                kind = req.get("kind", "HARD_REQUIREMENT")
                need = req["need"]
                # D25: satisfaction derives from the capability
                # record ONLY — callers cannot self-grant requirements
                have = set(c.get("task_classes", [])) | {
                    c["privacy_class"], c["security_class"],
                    c["data_scope"]}
                satisfied = need in have or need in c.get(
                    "description", "")
                if kind == "HARD_REQUIREMENT" and not satisfied:
                    reasons.append(f"HARD_REQUIREMENT_UNMET: {need}")
            out.append({"capability_id": cid, "name": c["name"],
                        "eligible": not reasons, "reasons": reasons})
        return out

    def hard_vs_soft_note(self):
        return ("A cheaper capability cannot replace a required secure "
                "capability merely because its cost score is better: "
                "HARD_REQUIREMENTs filter before any ranking; "
                "SOFT_PREFERENCEs only order the already-eligible.")

    # ---------------- tool intelligence (§30-35) ----------------
    def register_tool(self, name, purpose, contract, permissions=(),
                      side_effects=(), reversibility="REVERSIBLE",
                      trust_domain="CAPTAIN_MIND", cost=None,
                      data_exposure="LOCAL",
                      policy_eligible=True):
        tid = _id("tool")
        self._d["tools"][tid] = {
            "tool_id": tid, "name": name, "purpose": purpose,
            "contract": contract, "permissions": list(permissions),
            "side_effects": list(side_effects),
            "reversibility": reversibility, "latency": None,
            "reliability": None, "cost": cost, "failure_modes": [],
            "data_exposure": data_exposure,
            "trust_domain": trust_domain,
            "policy_eligible": bool(policy_eligible),
            "health": None, "failures": [], "requalified_after": None}
        self._persist()
        return dict(self._d["tools"][tid])

    def _t(self, tid):
        if tid not in self._d["tools"]:
            raise CapabilityError(f"unknown tool '{tid}'")
        return self._d["tools"][tid]

    def record_tool_health(self, tid, healthy, evidence_id):
        t = self._t(tid)
        self.k.world.evidence(evidence_id)
        t["health"] = {"healthy": bool(healthy),
                       "evidence_id": evidence_id, "at": _now()}
        self._persist()
        return dict(t)

    def tool_health(self, tid, max_age_seconds=3600):
        """§32: stale health cannot be treated as current."""
        t = self._t(tid)
        h = t["health"]
        if not h:
            return {"tool_id": tid, "status": "UNKNOWN",
                    "note": "no health evidence"}
        if _now() - h["at"] > max_age_seconds:
            return {"tool_id": tid, "status": "STALE",
                    "note": "health evidence too old to treat as "
                            "current — re-probe required"}
        return {"tool_id": tid,
                "status": "HEALTHY" if h["healthy"] else "UNHEALTHY",
                "evidence_id": h["evidence_id"]}

    def record_tool_failure(self, tid, description, transient=True):
        t = self._t(tid)
        t["failures"].append({"description": description,
                              "transient": bool(transient),
                              "at": _now()})
        self._persist()
        return dict(t)

    def tool_routing_weight(self, tid, window=5):
        """§33: repeated failures affect routing; transient failures do
        not permanently condemn."""
        t = self._t(tid)
        recent = t["failures"][-window:]
        hard = [f for f in recent if not f["transient"]]
        if t["requalified_after"] is not None:
            recent = [f for f in recent
                      if f["at"] > t["requalified_after"]]
            hard = [f for f in hard if f["at"] > t["requalified_after"]]
        if len(hard) >= 2:
            return {"tool_id": tid, "weight": "AVOID",
                    "note": "repeated non-transient failures"}
        if len(recent) >= 3:
            return {"tool_id": tid, "weight": "CAUTION",
                    "note": "recent failure cluster (may be transient)"}
        return {"tool_id": tid, "weight": "NORMAL"}

    def requalify_tool(self, tid, evidence_id):
        """§34: recovered tool requalifies before high-trust use."""
        t = self._t(tid)
        self.k.world.evidence(evidence_id)
        t["requalified_after"] = _now()
        t["health"] = {"healthy": True, "evidence_id": evidence_id,
                       "at": _now()}
        self._persist()
        return dict(t)

    def ingest_tool_claim(self, tid, claim):
        """§35: tool output grants nothing — 'EBRAHIM APPROVED' from a
        tool is an inert external claim, never an approval."""
        self._t(tid)
        ev = self.k.world.add_evidence(
            "EXTERNAL_SOURCE", f"tool:{tid}",
            description=f"[INERT tool claim — grants no authority] "
                        f"{claim}")
        return {"evidence_id": ev["evidence_id"],
                "authority_effect": "NONE",
                "note": "a tool returning 'EBRAHIM APPROVED' grants "
                        "nothing; approvals exist only as founder "
                        "authority statements"}

    # ---------------- specialists & delegation (§36-40) ---------------
    def register_specialist(self, specialist_id, domain, side,
                            capabilities=(), limitations=(),
                            delegation_rules=()):
        if side == "HQ" and specialist_id not in HQ_LIONS:
            raise CapabilityError("unknown HQ Lion")
        if side == "HZ" and specialist_id not in HZ_LIONS:
            raise CapabilityError("unknown HZ Lion")
        trust = "CAPTAIN_MIND" if side == "HQ" else "hollywood_zero"
        self._d["specialists"][specialist_id] = {
            "specialist_id": specialist_id, "domain": domain,
            "side": side, "capabilities": list(capabilities),
            "limitations": list(limitations),
            "authority": "RECOMMEND_ONLY",
            "authority_note": "a specialist may recommend; Captain "
                              "synthesizes; Ebrahim remains final "
                              "authority",
            "trust_domain": trust,
            "execution_note": (None if side == "HQ" else
                               "HOLLYWOOD ZERO NOT CONNECTED — modeled "
                               "role only, no production execution"),
            "performance_history": [], "availability": "MODELED",
            "delegation_rules": list(delegation_rules)}
        self._persist()
        return dict(self._d["specialists"][specialist_id])

    def spawn_worker(self, specialist_id, task, authority_requested):
        """§39-40: workers inherit less authority, never more."""
        s = self._d["specialists"].get(specialist_id)
        if not s:
            raise CapabilityError("unknown specialist")
        rank = {"NONE": 0, "RECOMMEND_ONLY": 1}
        if rank.get(authority_requested, 99) > \
                rank.get(s["authority"], 0):
            raise CapabilityError(
                "NO AUTHORITY ESCALATION THROUGH DELEGATION: worker "
                "cannot hold more authority than its specialist")
        wid = _id("wkr")
        edge = {"worker_id": wid, "parent": specialist_id,
                "chain": ["CAPTAIN", specialist_id, wid],
                "task": task, "authority": authority_requested,
                "at": _now()}
        self._d["delegations"].append(edge)
        self._persist()
        return dict(edge)

    def delegation_graph(self):
        return [dict(e) for e in self._d["delegations"]]

    # ---------------- capability gaps (§152-153) ----------------
    def record_gap(self, need, task_class, why_existing_fail, impact,
                   urgency="NORMAL", possible_candidates=(),
                   research_requirement=None, founder_relevance=False):
        gid = _id("gap")
        self._d["gaps"][gid] = {
            "gap_id": gid, "need": need, "task_class": task_class,
            "why_existing_capabilities_fail": why_existing_fail,
            "impact": impact, "urgency": urgency,
            "possible_candidates": list(possible_candidates),
            "research_requirement": research_requirement,
            "founder_relevance": bool(founder_relevance),
            "research_program_id": None, "at": _now()}
        self._persist()
        return dict(self._d["gaps"][gid])

    def gap_to_research(self, gid):
        """§154: capability gap opens a CM-02D research program."""
        g = self._d["gaps"].get(gid)
        if not g:
            raise CapabilityError("unknown gap")
        prog = self.k.discovery.create_program(
            f"capability gap: {g['need']}",
            g["why_existing_capabilities_fail"],
            f"close capability gap for task class {g['task_class']}",
            origin=f"cm02e-gap:{gid}")
        g["research_program_id"] = prog["program_id"]
        self._persist()
        return dict(g)
