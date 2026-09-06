"""CM-02C Strategy Engine — simulation, forecasting, recommendation
discipline, portfolio conflict detection, calibration.

Scenario != prediction: every simulation is labeled COUNTERFACTUAL/
SIMULATED with assumptions, mechanics and uncertainty; "WILL happen"
is never asserted unless a deterministic system rule guarantees it.
Material recommendations require a stored strongest-objection challenge
and a red-team pass. Decision quality is tracked separately from
outcome luck. Resource balances are abstract and bounded — never
invented real numbers.
"""
import time
import uuid

from .mission import MissionError, HARD_BLOCKERS

REVERSIBILITY = ("EASILY_REVERSIBLE", "REVERSIBLE_WITH_COST",
                 "HARD_TO_REVERSE", "IRREVERSIBLE")
DEADLINE_KINDS = ("HARD", "SOFT", "EXTERNAL", "FOUNDER_TARGET", "UNKNOWN")
HORIZONS = ("NOW", "TODAY", "THIS_WEEK", "THIS_MONTH", "QUARTER", "YEAR")
RESOURCES = ("FOUNDER_ATTENTION", "BUDGET", "CAPABILITY_CAPACITY", "TIME",
             "EXTERNAL_DEPENDENCY", "RISK_TOLERANCE")
CONFLICT_TYPES = ("BUDGET_CONFLICT", "FOUNDER_ATTENTION_CONFLICT",
                  "CAPABILITY_CONFLICT", "DEADLINE_CONFLICT",
                  "DEPENDENCY_CONFLICT", "STRATEGIC_CONTRADICTION")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class StrategyError(Exception):
    pass


class StrategyEngine:
    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json(
            "strategy.json",
            {"scenarios": {}, "recommendations": {}, "challenges": {},
             "predictions": {}, "deadlines": {}, "resources": {},
             "decision_traces": {}})

    def _persist(self):
        self.store.write_json("strategy.json", self._d)

    # ---------------- scenarios (§19-21) ----------------
    def simulate(self, mission_ids, assumption_overrides,
                 decision_overrides=None, capability_overrides=None,
                 time_horizon="THIS_MONTH", mechanics=(), outcomes=(),
                 risks=(), critical_path_changes=(), owner_actions=(),
                 limitations=()):
        if time_horizon not in HORIZONS:
            raise StrategyError("unknown time horizon")
        if not assumption_overrides and not decision_overrides and \
                not capability_overrides:
            raise StrategyError("a scenario needs at least one override — "
                                "otherwise it is just the current world")
        if not mechanics:
            raise StrategyError("scenario must state its mechanics — "
                                "no oracle outputs")
        for o in outcomes:
            if "WILL " in str(o).upper():
                raise StrategyError(
                    "'WILL happen' phrasing refused — scenarios show "
                    "assumptions, mechanics and uncertainty, not fortune-"
                    "telling")
        sid = _id("sc")
        s = {"scenario_id": sid,
             "label": "COUNTERFACTUAL / SIMULATED — scenario analysis, "
                      "NOT a prediction",
             "base_world_snapshot": self.k.missions._world_snapshot_hash(),
             "assumption_overrides": assumption_overrides,
             "decision_overrides": decision_overrides or {},
             "capability_overrides": capability_overrides or {},
             "time_horizon": time_horizon,
             "affected_missions": list(mission_ids),
             "mechanics": list(mechanics),
             "simulated_outcomes": [
                 {"outcome": o, "uncertainty": "PRESENT"} for o in outcomes],
             "risks": list(risks),
             "critical_path_changes": list(critical_path_changes),
             "owner_actions": list(owner_actions),
             "limitations": list(limitations) or
             ["local simulation over persisted state only"],
             "created_at": _now()}
        self._d["scenarios"][sid] = s
        self._persist()
        self.k.audit.append({"event": "SCENARIO_SIMULATED", "id": sid})
        return dict(s)

    # ---------------- decision forecasting (§22-25) ----------------
    def classify_reversibility(self, description, kind):
        if kind not in REVERSIBILITY:
            raise StrategyError("unknown reversibility class")
        return {"description": description, "reversibility": kind,
                "lock_in": kind in ("HARD_TO_REVERSE", "IRREVERSIBLE")}

    def decision_forecast(self, mission_id):
        """Which open decisions matter most, which can wait, which create
        lock-in — derived from persisted decision/blocker objects."""
        out = []
        for did in self.k.missions.mission(mission_id)["decision_ids"]:
            d = self.k.missions._d["decisions"][did]
            if d["decision_status"] != "OPEN":
                continue
            blocking = [b for b in
                        self.k.missions.open_blockers(mission_id)
                        if b["type"] in ("NEEDS_EBRAHIM", "NEEDS_APPROVAL")]
            rev = d.get("reversibility", "UNKNOWN")
            out.append({
                "decision_id": did, "question": d["question"],
                "matters_because": d["tradeoffs"] or ["unassessed"],
                "blocks_now": bool(blocking),
                "can_safely_wait": not blocking and
                rev in ("EASILY_REVERSIBLE", "REVERSIBLE_WITH_COST"),
                "creates_lock_in": rev in ("HARD_TO_REVERSE",
                                           "IRREVERSIBLE"),
                "evidence_that_would_improve": d.get(
                    "evidence_ids") == [] and
                ["any decision-relevant evidence"] or [],
                "option_value_note": ("delaying preserves optionality"
                                      if not blocking else
                                      "delay has real cost: blockers open"),
            })
        return out

    def regret_analysis(self, decision_id, best_case, plausible_case,
                        downside, irreversibility, cost_of_waiting,
                        cost_of_wrong_choice, uncertainty_reducers=(),
                        probability=None, probability_evidence=None):
        if irreversibility not in REVERSIBILITY:
            raise StrategyError("unknown reversibility class")
        if probability is not None and not probability_evidence:
            raise StrategyError("probabilities require supporting "
                                "evidence — fake probabilities refused")
        return {"decision_id": decision_id, "best_case": best_case,
                "expected_plausible_case": plausible_case,
                "downside": downside, "irreversibility": irreversibility,
                "cost_of_waiting": cost_of_waiting,
                "cost_of_wrong_choice": cost_of_wrong_choice,
                "information_that_reduces_uncertainty":
                list(uncertainty_reducers),
                "probability": probability,
                "probability_evidence": probability_evidence}

    # ---------------- recommendations (§26-28) ----------------
    def recommend(self, mission_id, recommended_action, decision_id=None,
                  evidence_ids=(), uncertainty="PRESENT", tradeoffs=(),
                  risks=(), alternatives=(), why_now="",
                  what_changes_if_wrong="", authority_required="EBRAHIM",
                  material=True):
        if material and not alternatives:
            raise StrategyError("material recommendations require "
                                "considered alternatives")
        for e in evidence_ids:
            self.k.world.evidence(e)
        rid = _id("rc")
        r = {"recommendation_id": rid, "mission_id": mission_id,
             "recommended_action": recommended_action,
             "decision_id": decision_id,
             "evidence_ids": list(evidence_ids),
             "uncertainty": uncertainty, "tradeoffs": list(tradeoffs),
             "risks": list(risks), "alternatives": list(alternatives),
             "why_now": why_now,
             "what_changes_if_wrong": what_changes_if_wrong,
             "authority_required": authority_required,
             "material": material, "status": "DRAFT",
             "challenge_id": None, "red_team_id": None,
             "created_at": _now(),
             "note": "CAPTAIN_RECOMMENDATION — never founder approval"}
        self._d["recommendations"][rid] = r
        self._persist()
        return dict(r)

    def challenge(self, rid, strongest_objection, why_might_be_wrong):
        r = self._d["recommendations"].get(rid)
        if not r:
            raise StrategyError("unknown recommendation")
        if not strongest_objection or not why_might_be_wrong:
            raise StrategyError("challenge requires the strongest "
                                "reasonable objection, not a token one")
        cid = _id("ch")
        self._d["challenges"][cid] = {
            "challenge_id": cid, "recommendation_id": rid,
            "strongest_objection": strongest_objection,
            "why_might_be_wrong": why_might_be_wrong, "created_at": _now()}
        r["challenge_id"] = cid
        self._persist()
        return dict(self._d["challenges"][cid])

    def red_team(self, rid):
        """Bounded internal challenger — not a separate authority.
        Deterministic checks against persisted state."""
        r = self._d["recommendations"].get(rid)
        if not r:
            raise StrategyError("unknown recommendation")
        findings = []
        if not r["evidence_ids"]:
            findings.append("MISSING_EVIDENCE: recommendation rests on "
                            "no evidence")
        m = self.k.missions.mission(r["mission_id"])
        crits = [a for a in (self.k.missions._d["assumptions"].get(i)
                             for i in m["assumption_ids"])
                 if a and a["critical"] and a["status"] == "UNTESTED"]
        if crits:
            findings.append(f"UNTESTED_CRITICAL_ASSUMPTIONS: "
                            f"{[a['assumption_id'] for a in crits]}")
        if m["replan_required"]:
            findings.append("STALE_PLAN: replan flag is raised")
        hard = [b for b in self.k.missions.open_blockers(r["mission_id"])
                if b["type"] in HARD_BLOCKERS]
        if hard and r["authority_required"] != "EBRAHIM":
            findings.append("SCOPE_ERROR: hard blockers open but "
                            "recommendation claims no founder authority "
                            "needed")
        contradictions = self.k.world.open_contradictions()
        if contradictions:
            findings.append(f"OPEN_CONTRADICTIONS: "
                            f"{len(contradictions)} unresolved")
        supporting_only = r["evidence_ids"] and not any(
            "disconfirm" in str(self.k.world.evidence(e).get(
                "description", "")).lower()
            for e in r["evidence_ids"])
        if r["material"] and supporting_only:
            findings.append("CONFIRMATION_BIAS_RISK: only supporting "
                            "evidence attached")
        tid = _id("rt")
        result = {"red_team_id": tid, "recommendation_id": rid,
                  "findings": findings,
                  "verdict": "OBJECTIONS" if findings else "NO_OBJECTION",
                  "authority_note": "red team is a challenger, not an "
                                    "authority — it cannot approve",
                  "created_at": _now()}
        r["red_team_id"] = tid
        self._persist()
        return result

    def finalize_recommendation(self, rid):
        r = self._d["recommendations"].get(rid)
        if not r:
            raise StrategyError("unknown recommendation")
        if r["material"] and not r["challenge_id"]:
            raise StrategyError("material recommendation requires a "
                                "stored challenge before finalization")
        if r["material"] and not r["red_team_id"]:
            raise StrategyError("material recommendation requires a red-"
                                "team pass before finalization")
        r["status"] = "FINAL"
        self._persist()
        return dict(r)

    # ---------------- drift / purpose / local optimum (§45-47) --------
    def drift_check(self, mission_id):
        m = self.k.missions.mission(mission_id)
        nodes = [self.k.missions.node(n) for n in m["node_ids"]]
        done = [n for n in nodes if n["status"] in ("OBSERVED_DONE",
                                                    "PROVEN_DONE")]
        crits = m["success_conditions"]
        evidenced = [c for c in crits if c.get("satisfied_evidence")]
        drift = bool(done) and crits and not evidenced and \
            len(done) >= max(3, len(nodes) // 2)
        return {"mission_id": mission_id,
                "tasks_done": len(done), "tasks_total": len(nodes),
                "criteria_evidenced": len(evidenced),
                "criteria_total": len(crits),
                "strategic_drift": drift,
                "note": ("activity is not progress: tasks complete but "
                         "no success criterion is evidence-backed"
                         if drift else "no drift signal")}

    def purpose_check(self, mission_id, proposed_change):
        m = self.k.missions.mission(mission_id)
        return {"mission_id": mission_id,
                "founder_intent_verbatim": m["founder_intent"],
                "proposed_change": proposed_change,
                "question": "Does this still serve the founder's original "
                            "intent?",
                "answerable_by": "EBRAHIM for material intent changes; "
                                 "Captain may only flag"}

    def local_optimum_check(self, mission_id):
        cp = self.k.missions.critical_path(mission_id)
        m = self.k.missions.mission(mission_id)
        findings = []
        hl = {h["node_id"] for h in cp["high_leverage"] if h["unlocks"]}
        for nid in m["node_ids"]:
            n = self.k.missions.node(nid)
            if n["status"] in ("DISPATCHED", "ATTEMPTED") and hl and \
                    nid not in hl and not self.k.missions._d["deps"].get(
                        nid):
                findings.append(
                    {"node_id": nid,
                     "warning": "active work outside high-leverage set "
                                "while critical-path nodes wait"})
        return {"mission_id": mission_id, "findings": findings}

    # ---------------- portfolio conflicts & scenarios (§48-49) --------
    def portfolio_conflicts(self):
        missions = [m for m in self.k.missions._d["missions"].values()
                    if m["status"] in ("ACTIVE", "READY",
                                       "PARTIALLY_BLOCKED",
                                       "NEEDS_EBRAHIM")]
        conflicts = []
        na = self.k.missions.needs_ebrahim()["items"]
        if len(na) > 3:
            conflicts.append({"type": "FOUNDER_ATTENTION_CONFLICT",
                              "detail": f"{len(na)} open founder asks "
                                        "across portfolio",
                              "missions": sorted({i["mission_id"]
                                                  for i in na})})
        cap_needs = {}
        for m in missions:
            for nid in m["node_ids"]:
                c = self.k.missions.node(nid).get("required_capability")
                if c:
                    cap_needs.setdefault(c, set()).add(m["mission_id"])
        for cap, mids in cap_needs.items():
            if len(mids) > 1:
                conflicts.append({"type": "CAPABILITY_CONFLICT",
                                  "detail": f"capability '{cap}' needed by "
                                            f"{len(mids)} missions",
                                  "missions": sorted(mids)})
        for a in missions:
            for b in missions:
                if a["mission_id"] < b["mission_id"] and \
                        a["scope"] == b["scope"] and \
                        a["priority"] == b["priority"] == "CRITICAL":
                    conflicts.append({"type": "DEADLINE_CONFLICT",
                                      "detail": "two CRITICAL missions in "
                                                "same scope",
                                      "missions": [a["mission_id"],
                                                   b["mission_id"]]})
        return conflicts

    def portfolio_scenario(self, premise, prioritized=None,
                           deprioritized=None, effects=()):
        return self.simulate(
            [m for m in (prioritized, deprioritized) if m],
            assumption_overrides={"premise": premise},
            mechanics=["portfolio reallocation over persisted missions"],
            outcomes=effects or ["effects unspecified — UNKNOWN"],
            limitations=["abstract resources only; no real balances"])

    # ---------------- resource model (§50-52) ----------------
    def declare_resource(self, kind, level):
        if kind not in RESOURCES:
            raise StrategyError("unknown resource kind")
        if level not in ("LOW", "MEDIUM", "HIGH", "UNKNOWN"):
            raise StrategyError("resource levels are bounded qualitative "
                                "(LOW/MEDIUM/HIGH/UNKNOWN) — no invented "
                                "real balances")
        self._d["resources"][kind] = {"level": level, "at": _now()}
        self._persist()
        return dict(self._d["resources"][kind])

    def attention_budget_report(self):
        na = self.k.missions.needs_ebrahim()
        items = na["items"]
        dup = len(items) - len({i["action"] for i in items})
        return {"owner_actions_open": len(items),
                "duplicates": dup,
                "batched_missions": len(na["batched_by_mission"]),
                "materiality_note": "necessary decisions are never hidden "
                                    "to flatter this metric",
                "batching": na["batched_by_mission"]}

    def batch_decisions(self, decision_ids):
        auths = set()
        for d in decision_ids:
            dd = self.k.missions._d["decisions"].get(d)
            if not dd:
                raise StrategyError(f"unknown decision '{d}'")
            auths.add(dd["required_authority"])
        if len(auths) > 1:
            raise StrategyError("cannot merge unrelated authorities into "
                                "one batch")
        return {"batch_id": _id("bt"), "decision_ids": list(decision_ids),
                "authority": auths.pop()}

    # ---------------- deadlines & horizons (§53-54) ----------------
    def set_deadline(self, mission_id, kind, when, description=""):
        if kind not in DEADLINE_KINDS:
            raise StrategyError("unknown deadline kind — not all "
                                "deadlines are hard")
        did = _id("dl")
        self._d["deadlines"][did] = {
            "deadline_id": did, "mission_id": mission_id, "kind": kind,
            "when": when, "description": description}
        self._persist()
        return dict(self._d["deadlines"][did])

    def horizon_view(self):
        now = _now()
        spans = {"NOW": 3600, "TODAY": 86400, "THIS_WEEK": 7 * 86400,
                 "THIS_MONTH": 30 * 86400, "QUARTER": 91 * 86400,
                 "YEAR": 365 * 86400}
        view = {h: [] for h in HORIZONS}
        for d in self._d["deadlines"].values():
            for h in HORIZONS:
                if d["when"] <= now + spans[h]:
                    view[h].append({"deadline_id": d["deadline_id"],
                                    "mission_id": d["mission_id"],
                                    "kind": d["kind"]})
                    break
        return view

    # ---------------- calibration (§55-58) ----------------
    _BUCKETS = ("0.5-0.7", "0.7-0.9", "0.9-1.0")

    def record_prediction(self, statement, confidence, evidence_ids=()):
        if confidence >= 0.9 and len(evidence_ids) < 2:
            raise StrategyError(
                "overconfidence attack: confidence >=0.9 requires at "
                "least two evidence references")
        strong = False
        for e in evidence_ids:
            ev = self.k.world.evidence(e)
            if ev["class"] in ("TEST_EVIDENCE", "RUNTIME_EVIDENCE",
                               "REPOSITORY_EVIDENCE", "AUDIT_EVIDENCE"):
                strong = True
        if confidence is not None and confidence < 0.3 and strong:
            raise StrategyError(
                "underconfidence attack: strong direct evidence present — "
                "'unknown/very low' is not an honest summary")
        pid = _id("pr")
        bucket = ("0.9-1.0" if confidence >= 0.9 else
                  "0.7-0.9" if confidence >= 0.7 else "0.5-0.7")
        self._d["predictions"][pid] = {
            "prediction_id": pid, "statement": statement,
            "confidence": confidence, "bucket": bucket,
            "evidence_ids": list(evidence_ids), "outcome": None,
            "created_at": _now()}
        self._persist()
        return dict(self._d["predictions"][pid])

    def score_prediction(self, pid, correct):
        p = self._d["predictions"].get(pid)
        if not p:
            raise StrategyError("unknown prediction")
        p["outcome"] = bool(correct)
        self._persist()
        return dict(p)

    def calibration_report(self):
        rep = {}
        for b in self._BUCKETS:
            scored = [p for p in self._d["predictions"].values()
                      if p["bucket"] == b and p["outcome"] is not None]
            rep[b] = {"n": len(scored),
                      "correct": sum(1 for p in scored if p["outcome"]),
                      "hit_rate": (round(sum(1 for p in scored
                                             if p["outcome"]) /
                                         len(scored), 3)
                                   if scored else None)}
        return rep

    def decision_quality(self, decision_id, outcome_good, note=""):
        """Quality of the recommendation process, separate from outcome
        luck: judged on evidence/challenge presence at decision time."""
        recs = [r for r in self._d["recommendations"].values()
                if r["decision_id"] == decision_id]
        if not recs:
            return {"decision_id": decision_id,
                    "process_quality": "NO_RECOMMENDATION_RECORDED",
                    "outcome_good": outcome_good}
        r = recs[-1]
        process = ("SOUND" if r["evidence_ids"] and r["challenge_id"] and
                   r["red_team_id"] else "WEAK")
        return {"decision_id": decision_id,
                "process_quality": process,
                "outcome_good": bool(outcome_good),
                "luck_note": ("good process, bad outcome — not a process "
                              "failure" if process == "SOUND" and
                              not outcome_good else
                              "bad process, good outcome — lucky, not "
                              "validated" if process == "WEAK" and
                              outcome_good else "aligned"),
                "note": note}

    # ---------------- research-to-decision trace (§59) ----------------
    def decision_trace(self, decision_id):
        d = self.k.missions._d["decisions"].get(decision_id)
        if not d:
            raise StrategyError("unknown decision")
        research = [q for q in self.k.research._d["questions"].values()
                    if q["decision_relevance"] == decision_id]
        hyps = [h for h in self.k.research._d["hypotheses"].values()
                if any(h["question_id"] == q["question_id"]
                       for q in research)]
        recs = [r for r in self._d["recommendations"].values()
                if r["decision_id"] == decision_id]
        challenges = [self._d["challenges"][r["challenge_id"]]
                      for r in recs if r["challenge_id"]]
        trace = {"decision_id": decision_id,
                 "question_ids": [q["question_id"] for q in research],
                 "evidence_ids": sorted({e for q in research
                                         for e in q["current_evidence"]}),
                 "hypothesis_ids": [h["hypothesis_id"] for h in hyps],
                 "challenge_ids": [c["challenge_id"] for c in challenges],
                 "recommendation_ids": [r["recommendation_id"]
                                        for r in recs],
                 "founder_choice": d["founder_choice"],
                 "later_outcome": d.get("later_outcome")}
        self._d["decision_traces"][decision_id] = trace
        self._persist()
        return trace
