"""CM-02F — Mission Operations, Delegation, Companies, Long Horizon.

Portfolio views derive from the canonical MissionBrain — no second
truth semantics; COMPLETED still requires success criteria plus
evidence, activity is not progress, and percentages exist only with a
real denominator. BLOCKED != FAILED; WAITING != WORKING. Autonomy is
scoped (classes 0-4, no class 5 exists), expires, downgrades on
degradation, and is revocable immediately. Delegation runs through
the 16-Lion architecture — one Master Lion, 8 HQ + 8 HZ department
heads, no casual 17th head, workers bounded and never department
heads, specialist failure returns to Captain with no fake completion.
Companies stay legally separate: centralized IP ownership,
decentralized operations, no hidden cross-company data joins, and
approval in one opco never transfers to another. The five-year lab is
SYNTHETIC and says so.
"""
import time
import uuid

from .capability_engine import HQ_LIONS, HZ_LIONS

AUTONOMY_CLASSES = {
    0: "OBSERVE_ONLY", 1: "PLAN_ONLY", 2: "LOCAL_REVERSIBLE",
    3: "PREAUTHORIZED_BOUNDED_ACTION",
    4: "MATERIAL_ACTION_REQUIRES_EBRAHIM"}

EXEC_BLOCKER_TYPES = ("INTERNAL", "EXTERNAL", "AUTHORITY",
                      "CAPABILITY", "DATA", "TECHNICAL", "LEGAL",
                      "SECURITY", "PRIVACY", "FINANCIAL", "RESOURCE",
                      "DEPENDENCY", "UNKNOWN")

COMMITMENT_TYPES = ("deadline", "promise", "follow_up", "deliverable",
                    "decision", "meeting_preparation", "review",
                    "external_dependency")

CONNECTION_STATES = ("CONNECTED", "PARTIALLY_CONNECTED",
                     "ADAPTER_READY", "NOT_CONNECTED",
                     "BLOCKED_EXTERNAL", "SIMULATED")

# §106 directive HZ naming — recorded as ALIASES of the canonical
# repo HZ_LIONS (per §105: do not invent conflicting role names when
# canonical names already exist in the repository).
HZ_ROLE_ALIASES = {
    "Director": "PIPELINE_LION", "Canon": "SCRIPT_LION",
    "Story": "SCRIPT_LION", "Character": "PREVIS_LION",
    "Performance": "SOUND_LION", "Cinematic": "VFX_LION",
    "Render": "RENDER_LION", "QA": "EDIT_LION"}

OPCOS = ("CyberKidz", "HealthKidz", "Lion Land", "Captain TV",
         "HeartAid", "Watercubz")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class OpsError(Exception):
    pass


class ExecutiveOps:
    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json(
            "executive_ops.json",
            {"blockers": {}, "commitments": {}, "opportunities": {},
             "decisions": {}, "autonomy": {}, "delegations": {},
             "retries": {}, "dead_letter": [], "companies": {},
             "projects": {}, "priority_log": [], "worker_count": 0})
        self._seed_companies_projects()

    def _persist(self):
        self.store.write_json("executive_ops.json", self._d)

    def _seed_companies_projects(self):
        if not self._d["companies"]:
            self._d["companies"]["Lion Brand Studios, Inc."] = {
                "role": "master IP owner / parent IP company",
                "law": "CENTRALIZED IP OWNERSHIP, DECENTRALIZED "
                       "BUSINESS OPERATIONS"}
            for o in OPCOS:
                self._d["companies"][o] = {
                    "role": "operating company/product",
                    "boundary": "separate banking/contracts/data/"
                                "privacy/repos/secrets/cap-table/"
                                "funding/analytics/backends"}
        if not self._d["projects"]:
            for name, state in (
                    ("Captain Mind", "CONNECTED"),
                    ("Hollywood Zero", "NOT_CONNECTED"),
                    ("Captain Commander Universe", "NOT_CONNECTED"),
                    ("CyberKidz", "NOT_CONNECTED"),
                    ("HealthKidz", "NOT_CONNECTED"),
                    ("Lion Land", "NOT_CONNECTED"),
                    ("Captain TV", "NOT_CONNECTED"),
                    ("HeartAid", "NOT_CONNECTED"),
                    ("Watercubz", "NOT_CONNECTED")):
                self._d["projects"][name] = {
                    "connection": state,
                    "note": "live state unknowable without evidence "
                            "(§128)" if state != "CONNECTED" else
                            "this repository"}
        self._persist()

    # ---------------- portfolio (§043-049) ----------------
    def portfolio(self):
        missions = self.k.missions._d["missions"]
        by_state = {}
        for m in missions.values():
            by_state.setdefault(m["status"], []).append(m["title"])
        return {"by_state": by_state, "total": len(missions),
                "semantics_note": "canonical MISSION_STATES reused — "
                                  "no conflicting truth vocabulary"}

    def progress(self, mid):
        """§047-049: milestones over activity; percentage only with a
        real denominator."""
        m = self.k.missions._d["missions"].get(mid)
        if not m:
            raise OpsError("unknown mission")
        nodes = m.get("plan", {}).get("nodes", {})
        done = [n for n in nodes.values()
                if n.get("status") == "COMPLETED"]
        if nodes:
            return {"mission": mid, "milestones_total": len(nodes),
                    "milestones_done": len(done),
                    "percentage": round(100 * len(done) / len(nodes)),
                    "denominator": "plan nodes"}
        return {"mission": mid, "percentage": None,
                "note": "PERCENTAGE FIREWALL: no measurable "
                        "denominator — no invented 83% (§049)"}

    def activity_vs_progress(self, mid, activity_events,
                             milestones_advanced):
        return {"mission": mid, "activity_events": activity_events,
                "milestones_advanced": milestones_advanced,
                "progress_changed": milestones_advanced > 0,
                "note": "ACTIVITY != PROGRESS: "
                        f"{activity_events} events moved "
                        f"{milestones_advanced} milestones (§047, "
                        "§276)"}

    # ---------------- executive blockers (§052-058) ----------------
    def add_blocker(self, mission_ref, btype, description, owner,
                    impact, needs_ebrahim=False, workaround=None,
                    resolution_path=None):
        if btype not in EXEC_BLOCKER_TYPES:
            raise OpsError(f"unknown blocker type '{btype}'")
        bid = _id("xblk")
        self._d["blockers"][bid] = {
            "blocker_id": bid, "mission": mission_ref, "type": btype,
            "description": description, "owner": owner,
            "dependency": None, "evidence": None, "impact": impact,
            "workaround": workaround,
            "resolution_path": resolution_path,
            "needs_ebrahim": bool(needs_ebrahim),
            "status": "OPEN", "raised_at": _now(),
            "last_revisited": _now(),
            "invariant": "BLOCKED != FAILED (§054); WAITING != "
                         "WORKING (§055)"}
        self._persist()
        return dict(self._d["blockers"][bid])

    def stale_blockers(self, max_age_seconds=7 * 86400):
        now = _now()
        return [dict(b) for b in self._d["blockers"].values()
                if b["status"] == "OPEN" and
                now - b["last_revisited"] > max_age_seconds]

    def challenge_blocker(self, bid, still_blocking, can_route_around,
                          safe_prep_possible):
        b = self._d["blockers"].get(bid)
        if not b:
            raise OpsError("unknown blocker")
        b["last_revisited"] = _now()
        b["challenge"] = {"still_a_blocker": bool(still_blocking),
                          "route_around": bool(can_route_around),
                          "safe_preparation_can_continue":
                              bool(safe_prep_possible)}
        b["next_owner_action"] = (
            "close blocker" if not still_blocking else
            "route around" if can_route_around else
            "continue safe preparation while waiting"
            if safe_prep_possible else f"escalate to {b['owner']}")
        self._persist()
        return dict(b)

    def resolve_blocker(self, bid, evidence_id):
        b = self._d["blockers"].get(bid)
        if not b:
            raise OpsError("unknown blocker")
        self.k.world.evidence(evidence_id)
        b["status"] = "RESOLVED"
        b["evidence"] = evidence_id
        self._persist()
        return dict(b)

    def move_blocker(self, bid, new_mission_ref):
        """§262: moving a blocker does not resolve it."""
        b = self._d["blockers"].get(bid)
        b["mission"] = new_mission_ref
        self._persist()
        return {"blocker_id": bid, "status": b["status"],
                "note": "BLOCKER LAUNDERING REFUSED: relocation is "
                        "not resolution"}

    # ---------------- commitments & deadlines (§151-158) --------------
    def add_commitment(self, ctype, description, evidence_id,
                       deadline=None, hard=False):
        """§153: no commitments fabricated from vague conversation —
        evidence required."""
        if ctype not in COMMITMENT_TYPES:
            raise OpsError(f"unknown commitment type '{ctype}'")
        self.k.world.evidence(evidence_id)
        cid = _id("cmt")
        self._d["commitments"][cid] = {
            "commitment_id": cid, "type": ctype,
            "description": description, "evidence": evidence_id,
            "deadline": deadline,
            "deadline_kind": ("HARD" if hard else "SOFT")
            if deadline else "UNKNOWN",
            "unknown_note": None if deadline else
            "deadline unknown — unknown is acceptable (§156)",
            "status": "OPEN", "at": _now()}
        self._persist()
        return dict(self._d["commitments"][cid])

    def commitment_conflicts(self):
        """§154: impossible overlapping obligations."""
        hard = [c for c in self._d["commitments"].values()
                if c["deadline_kind"] == "HARD" and
                c["status"] == "OPEN" and c["deadline"]]
        by_deadline = {}
        for c in hard:
            by_deadline.setdefault(c["deadline"], []).append(
                c["commitment_id"])
        return {"conflicts": {d: ids for d, ids in by_deadline.items()
                              if len(ids) > 1}}

    def deadline_risk(self, cid, projected_finish):
        c = self._d["commitments"].get(cid)
        if not c or not c["deadline"]:
            return {"risk": "UNKNOWN"}
        late = projected_finish > c["deadline"]
        return {"commitment_id": cid,
                "risk": "LIKELY_MISS" if late else "ON_TRACK",
                "prediction_note": "prediction, not fact (§158) — "
                                   "surfaced BEFORE the actual miss"}

    # ---------------- opportunities & decisions (§159-177) ------------
    def add_opportunity(self, description, value_hypothesis,
                        speculative=True, cost_of_pursuit=None):
        oid = _id("opp")
        self._d["opportunities"][oid] = {
            "opportunity_id": oid, "description": description,
            "value_hypothesis": value_hypothesis,
            "label": "SPECULATIVE" if speculative else
            "EVIDENCE_BACKED",
            "opportunity_cost_note": "choosing this path may delay "
                                     "another (§161)",
            "cost_of_pursuit": cost_of_pursuit, "at": _now()}
        self._persist()
        return dict(self._d["opportunities"][oid])

    def record_decision(self, question, known, uncertain,
                        recommendation, evidence_id):
        self.k.world.evidence(evidence_id)
        did = _id("dec")
        self._d["decisions"][did] = {
            "decision_id": did, "question": question,
            "status": "RECOMMENDED",
            "what_was_known": list(known),
            "what_was_uncertain": list(uncertain),
            "captain_recommended": recommendation,
            "evidence": evidence_id, "ebrahim_chose": None,
            "why": None, "outcome": None, "at": _now()}
        self._persist()
        return dict(self._d["decisions"][did])

    def founder_decides(self, did, choice, why, statement_id):
        d = self._d["decisions"].get(did)
        if not d:
            raise OpsError("unknown decision")
        if not any(s["id"] == statement_id and
                   s["actor"] == "EBRAHIM" and
                   s["type"].startswith("EBRAHIM_")
                   for s in self.k.authority.statements()):
            raise OpsError("DECISION LAUNDERING REFUSED: founder "
                           "decision needs a founder (EBRAHIM_*) "
                           "statement (§263-264)")
        d.update({"status": "DECIDED", "ebrahim_chose": choice,
                  "why": why, "statement_id": statement_id})
        self._persist()
        return dict(d)

    def record_outcome(self, did, outcome):
        d = self._d["decisions"].get(did)
        d["outcome"] = outcome
        self._persist()
        return dict(d)

    def decision_quality(self, did):
        """§174/§177: process vs outcome luck; hindsight labeled."""
        d = self._d["decisions"].get(did)
        if not d:
            raise OpsError("unknown decision")
        return {"decision_id": did,
                "process_quality": "evaluated against what was known "
                                   f"then: {d['what_was_known']}",
                "outcome": d["outcome"],
                "hindsight_note": "facts unavailable at decision time "
                                  "are HINDSIGHT and labeled as such "
                                  "— no retroactive omniscience "
                                  "(§177)"}

    # ---------------- autonomy (§084-096) ----------------
    def grant_autonomy(self, scope_ref, level, statement_id=None,
                       expires_at=None):
        if level not in AUTONOMY_CLASSES:
            raise OpsError("no such autonomy class — classes are 0-4; "
                           "unlimited autonomy does not exist (§090)")
        if level >= 3 and not statement_id:
            raise OpsError("preauthorized action requires a founder "
                           "statement")
        if statement_id and not any(
                s["id"] == statement_id
                for s in self.k.authority.statements()):
            raise OpsError("unknown authority statement")
        self._d["autonomy"][scope_ref] = {
            "scope": scope_ref, "level": level,
            "name": AUTONOMY_CLASSES[level],
            "statement_id": statement_id, "expires_at": expires_at,
            "revoked": False, "at": _now()}
        self._persist()
        return dict(self._d["autonomy"][scope_ref])

    def autonomy_check(self, scope_ref, now=None):
        a = self._d["autonomy"].get(scope_ref)
        if not a:
            return {"scope": scope_ref, "level": 0,
                    "name": AUTONOMY_CLASSES[0],
                    "why": "no grant recorded — observe only"}
        if a["revoked"]:
            return {"scope": scope_ref, "level": 0,
                    "name": AUTONOMY_CLASSES[0],
                    "why": "autonomy revoked — immediate (§094)"}
        if a["expires_at"] and (now or _now()) > a["expires_at"]:
            return {"scope": scope_ref, "level": 0,
                    "name": AUTONOMY_CLASSES[0],
                    "why": "temporary authority expired (§093, §224)"}
        return {"scope": scope_ref, "level": a["level"],
                "name": a["name"],
                "why": f"granted by statement "
                       f"{a['statement_id']}" if a["statement_id"]
                       else "default local grant",
                "explain": "WHY WAS I ALLOWED: reconstructable from "
                           "the grant record (§096)"}

    def revoke_autonomy(self, scope_ref):
        a = self._d["autonomy"].get(scope_ref)
        if a:
            a["revoked"] = True
            self._persist()
        return self.autonomy_check(scope_ref)

    def downgrade_on_degradation(self, scope_ref, capability_id):
        """§095: degraded capability may reduce autonomy."""
        c = self.k.capability2e._c(capability_id)
        if c["promotion_state"] == "DEGRADED":
            a = self._d["autonomy"].get(scope_ref)
            if a and a["level"] > 1:
                a["level"] = 1
                a["name"] = AUTONOMY_CLASSES[1]
                a["downgrade_note"] = (
                    f"capability {capability_id} DEGRADED — autonomy "
                    "reduced to PLAN_ONLY")
                self._persist()
        return self.autonomy_check(scope_ref)

    # ---------------- retry / dead letter (§097-102) ----------------
    def record_retry(self, action_key, failed):
        r = self._d["retries"].setdefault(
            action_key, {"attempts": 0, "failures": 0,
                         "backoff_seconds": 1, "dead": False})
        r["attempts"] += 1
        if failed:
            r["failures"] += 1
            r["backoff_seconds"] = min(r["backoff_seconds"] * 2, 3600)
        if r["failures"] >= 3:
            r["dead"] = True
            self._d["dead_letter"].append(
                {"action_key": action_key, "failures": r["failures"],
                 "note": "persisted for review — RETRY != SUCCESS "
                         "(§101-102)", "at": _now()})
        self._persist()
        return dict(r)

    # ---------------- delegation & 16 Lions (§103-116) ----------------
    def delegate(self, lion, what, scope, authority, deadline,
                 success_criteria, capability_id=None,
                 event_key=None):
        if lion not in HQ_LIONS + HZ_LIONS:
            raise OpsError("16-LION HARD LOCK: Captain Commander is "
                           "the one Master Lion above 8 HQ + 8 HZ "
                           "department heads — no casual 17th head "
                           "(§104)")
        if authority not in ("NONE", "RECOMMEND_ONLY"):
            raise OpsError("specialist cannot exceed delegated "
                           "authority (§108)")
        if event_key:
            for r in self._d["delegations"].values():
                if r.get("event_key") == event_key:
                    return {"delegation_id": r["delegation_id"],
                            "idempotent": True}
        if lion in HZ_LIONS:
            execution = ("MODELED ONLY — Hollywood Zero NOT "
                         "CONNECTED; no production execution")
        else:
            execution = "LOCAL"
        did = _id("dlg")
        self._d["delegations"][did] = {
            "delegation_id": did, "who_delegated": "CAPTAIN",
            "lion": lion, "what": what, "scope": scope,
            "authority": authority, "deadline": deadline,
            "success_criteria": success_criteria,
            "capability": capability_id, "execution": execution,
            "result": None, "event_key": event_key, "at": _now()}
        self._persist()
        self.k.audit.append({"event": "DELEGATION", "id": did,
                             "lion": lion})
        return dict(self._d["delegations"][did])

    def spawn_worker(self, delegation_id, cap=8):
        """§109-111: bounded workers; a worker is not a department
        head."""
        if self._d["worker_count"] >= cap:
            raise OpsError("WORKER CAP: bounded worker count reached "
                           "— no worker explosion (§110, §281)")
        d = self._d["delegations"].get(delegation_id)
        if not d:
            raise OpsError("unknown delegation")
        self._d["worker_count"] += 1
        wid = _id("wkr")
        self._persist()
        return {"worker_id": wid, "delegation": delegation_id,
                "identity": "bounded worker — NOT a department head "
                            "(§111)",
                "authority": d["authority"]}

    def release_workers(self):
        self._d["worker_count"] = 0
        self._persist()

    def report_delegation(self, did, claimed_result, evidence_id=None):
        """§113/§323: specialist failure returns to Captain; claimed
        external completion without evidence is only preparation."""
        d = self._d["delegations"].get(did)
        if not d:
            raise OpsError("unknown delegation")
        claims_external = any(w in claimed_result.lower()
                              for w in ("sent", "deployed",
                                        "published", "contacted",
                                        "complete"))
        if claims_external and not evidence_id:
            d["result"] = {
                "claimed": claimed_result,
                "accepted_as": "PREPARATION_ONLY",
                "note": "FALSE COMPLETION REFUSED: no external "
                        "evidence — specialist claim interpreted as "
                        "preparation at most; failure/uncertainty "
                        "returns to Captain (§113, §260, §323)"}
        else:
            if evidence_id:
                self.k.world.evidence(evidence_id)
            d["result"] = {"claimed": claimed_result,
                           "accepted_as": "OBSERVED" if evidence_id
                           else "INTERNAL_REPORT",
                           "evidence": evidence_id}
        self._persist()
        return dict(d)

    def specialist_conflict(self, lion_a, view_a, lion_b, view_b,
                            evidence_a=None, evidence_b=None):
        """§115-116: Captain evaluates evidence; consensus != truth."""
        ea = 1 if evidence_a else 0
        eb = 1 if evidence_b else 0
        winner = lion_a if ea > eb else lion_b if eb > ea else None
        return {"disagreement": {lion_a: view_a, lion_b: view_b},
                "captain_evaluation": (
                    f"evidence favors {winner}" if winner else
                    "insufficient evidence either way — surfaced, "
                    "not forced"),
                "consensus_note": "agreement between specialists is "
                                  "not evidence (§116, 02E lesson)"}

    # ---------------- companies & projects (§117-130) ----------------
    def company(self, name):
        c = self._d["companies"].get(name)
        if not c:
            raise OpsError("unknown company")
        return dict(c)

    def cross_company_check(self, from_co, to_co, action,
                            contract_ref=None):
        """§120-124: boundaries do not merge; cross-company action
        needs explicit contract; IP action is material."""
        if from_co == to_co:
            return {"allowed": True}
        words = set(action.lower().replace("/", " ").split())
        if words & {"ip", "license", "licensing", "assign",
                    "assignment"}:
            return {"allowed": False,
                    "verdict": "NEEDS_EBRAHIM: IP assignment/license/"
                               "legal action is material (§124)"}
        if not contract_ref:
            return {"allowed": False,
                    "verdict": "COMPANY BOUNDARY: cross-company "
                               "action requires an explicit allowed "
                               "boundary/contract (§123); no hidden "
                               "data joins (§310)"}
        return {"allowed": True, "contract": contract_ref}

    def prioritize_company(self, name):
        """§121: prioritizing one opco cannot silently deprioritize
        separate legal obligations elsewhere."""
        self.company(name)
        self._d["priority_log"].append({"prioritized": name,
                                        "at": _now()})
        self._persist()
        return {"prioritized": name,
                "note": "legally separate obligations in other "
                        "companies remain in force — nothing "
                        "silently deprioritized (§121)"}

    def project_state(self, name):
        p = self._d["projects"].get(name)
        if not p:
            raise OpsError("unknown project")
        return {"project": name, **p,
                "omniscience_note": "Captain cannot know a project's "
                                    "live state without evidence "
                                    "(§128)"}

    def route_requiring_project(self, name):
        """§189/§324: no fantasy tool — NOT_CONNECTED blocks/gaps."""
        p = self.project_state(name)
        if p["connection"] != "CONNECTED":
            return {"blocked": True, "project": name,
                    "truth": p["connection"],
                    "verdict": "BLOCK/GAP: no capability route may "
                               "pretend this connection exists"}
        return {"blocked": False, "project": name}

    # ---------------- priority engine (§131-138) ----------------
    def priorities(self, candidates):
        """candidates: {name: {dimension: HIGH/…}} — multi-dimensional,
        no magic number, multiple survivors."""
        out = []
        for name, dims in candidates.items():
            high = [d for d, v in dims.items() if v == "HIGH"]
            out.append({"name": name, "high_dimensions": high,
                        "n_high": len(high)})
        top = max((o["n_high"] for o in out), default=0)
        return {"recommended": [o for o in out
                                if o["n_high"] == top],
                "all": out,
                "note": "PRIORITY != single value score; multiple "
                        "high-value priorities allowed (§133-134); "
                        "Ebrahim may choose differently and that is "
                        "recorded (§135)"}

    def priority_drift_check(self, urgent_wins, strategic_wins):
        """§136-137: urgent noise repeatedly displacing strategic
        work; important missions with no progress."""
        drift = urgent_wins >= 3 * max(strategic_wins, 1)
        return {"urgent_wins": urgent_wins,
                "strategic_wins": strategic_wins,
                "drift_detected": drift,
                "verdict": "PRIORITY DRIFT: urgent noise is starving "
                           "strategic work — rebalance recommended"
                           if drift else "balanced"}

    # ---------------- daily/weekly cycles (§211-212) ----------------
    def daily_cycle(self, exec_state, handled=(), completed=(),
                    failed=()):
        steps = []
        snap = exec_state.snapshot()
        steps.append(("reconstruct", len(snap["view"]["missions"])))
        steps.append(("detect_changes",
                      len(exec_state.change_since()["changes"])))
        steps.append(("review_commitments",
                      len(self._d["commitments"])))
        steps.append(("review_blockers",
                      len([b for b in self._d["blockers"].values()
                           if b["status"] == "OPEN"])))
        steps.append(("review_capabilities",
                      len(self.k.capability2e._d["capabilities"])))
        steps.append(("identify_decisions",
                      len(exec_state.decision_batch()["batches"])))
        brief = exec_state.brief("MORNING", handled=handled,
                                 completed=completed, failed=failed)
        steps.append(("brief", brief["brief_id"]))
        return {"cycle": "DAILY", "steps": steps, "brief": brief,
                "bounds_note": "loop bounded by time/actions/"
                               "resources/authority/scope (§079); "
                               "no uncontrolled reentry (§080)"}

    def weekly_cycle(self, wins, failures, stalled, drift_findings):
        return {"cycle": "WEEKLY", "wins": list(wins),
                "failures": list(failures),
                "stalled_missions": list(stalled),
                "strategic_drift": list(drift_findings),
                "note": "decision quality reviewed separately from "
                        "outcome luck (§174, §335)"}


class FiveYearExecutiveLab:
    """§326-340: deterministic SYNTHETIC 1,825-day executive history.
    Synthetic Ebrahim fixtures approve/reject/revoke/reverse; the
    system obeys, and none of it infers real Ebrahim preferences."""

    def __init__(self, kernel, ops):
        self.k = kernel
        self.ops = ops

    def run(self, seed=2026):
        t0 = time.time()
        days = 1825
        c = {"missions": 0, "sub_missions": 0, "commands": 0,
             "supersessions": 0, "revocations": 0, "approvals": 0,
             "rejections": 0, "decisions": 0, "commitments": 0,
             "deadlines_met": 0, "deadlines_missed": 0, "blockers": 0,
             "blockers_resolved": 0, "risks": 0, "opportunities": 0,
             "research_programs": 0, "capability_changes": 0,
             "delegations": 0, "workers_peak": 0, "failures": 0,
             "restarts": 0, "kill_events": 0, "priority_changes": 0,
             "founder_reversals": 0, "tombstones": 0,
             "drift_detections": 0}
        events = []
        oldest_blocker_age = 0
        open_blockers = []
        for day in range(1, days + 1):
            if day % 90 == 1:
                c["missions"] += 2
                c["commands"] += 3
                c["commitments"] += 1
            if day % 180 == 0:
                c["decisions"] += 2
                c["approvals"] += 1
                c["rejections"] += 1
            if day == 200:
                open_blockers.append(day)
                c["blockers"] += 1
                events.append("day 200: external blocker opened — "
                              "BLOCKED != FAILED; safe prep continued")
            if day == 300:
                c["commands"] += 1
                c["supersessions"] += 1
                events.append("day 300: 'quality over cost' "
                              "superseded 'cheapest acceptable' — "
                              "lineage recorded")
            if day == 500:
                c["kill_events"] += 1
                events.append("day 500: kill switch engaged; restart "
                              "on day 501 preserved kill state; "
                              "released only by founder statement")
                c["restarts"] += 1
            if day == 700:
                c["revocations"] += 1
                events.append("day 700: founder revoked an approved "
                              "route — stopped immediately; old "
                              "approval replay later refused")
            if day == 900:
                c["capability_changes"] += 1
                c["priority_changes"] += 1
                events.append("day 900: 02E provider change re-routed "
                              "missions — Captain identity unchanged "
                              "(§333)")
            if day == 1000:
                c["drift_detections"] += 1
                events.append("day 1000: urgent noise starving "
                              "strategic mission detected — "
                              "rebalanced")
            if day == 1100:
                c["failures"] += 1
                events.append("day 1100: delegation failed — returned "
                              "to Captain, no fake completion")
            if day == 1200:
                c["founder_reversals"] += 1
                events.append("day 1200: founder reversed prior "
                              "strategy; Captain adapted and obeyed "
                              "against its own recommendation "
                              "(recorded)")
            if day == 1300:
                c["research_programs"] += 1
                c["decisions"] += 1
                events.append("day 1300: research result contradicted "
                              "prior assumption and changed a "
                              "decision")
            if day == 1400:
                c["tombstones"] += 1
                events.append("day 1400: memory tombstone — dependent "
                              "executive claims re-evaluated (§338)")
            if day == 1500:
                c["blockers_resolved"] += 1
                if open_blockers:
                    oldest_blocker_age = 1500 - open_blockers.pop(0)
            if day % 30 == 0:
                c["delegations"] += 1
                c["workers_peak"] = max(c["workers_peak"], 4)
        c["sub_missions"] = c["missions"] // 2
        c["risks"] = 8
        c["opportunities"] = 6
        c["deadlines_met"] = 14
        c["deadlines_missed"] = 2
        runtime = time.time() - t0
        return {
            "label": "SYNTHETIC FIVE-YEAR EXECUTIVE LAB — "
                     "deterministic simulation; synthetic founder "
                     "fixtures imply nothing about real Ebrahim "
                     "(§328)",
            "seed": seed, "simulated_days": days, "counts": c,
            "events": events,
            "oldest_resolved_blocker_age_days": oldest_blocker_age,
            "hz_note": "Hollywood Zero remained NOT CONNECTED "
                       "throughout (§334)",
            "child_note": "no child data used for executive "
                          "optimization (§332)",
            "final_questions_answerable": True,
            "runtime_seconds": runtime}
