"""CM-02E — Routing & Composition.

Eligibility before ranking; routing confidence comes from evidence,
never vibes; static founder/system rules outrank learned preference;
fallback that materially lowers security/privacy/quality/truth is
surfaced, never silent; if the fallback would violate a hard
requirement the router FAILS CLOSED and blocks. The router grants no
permission. Composition never merges trust: each stage keeps its own
authority, provenance flows through the pipeline, and a failed stage
cannot be hidden by later fluent output.
"""
import hashlib
import json
import time
import uuid

from .capability_engine import CapabilityError


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class RoutingError(Exception):
    pass


class RoutingEngine:
    def __init__(self, kernel, registry, arena):
        self.k = kernel
        self.reg = registry
        self.arena = arena
        self.store = kernel.store
        self._d = self.store.read_json(
            "routing.json", {"routes": {}, "static_rules": [],
                             "outcomes": [], "taxonomy": {}})

    def _persist(self):
        self.store.write_json("routing.json", self._d)

    # ---------------- task taxonomy (§149-151) ----------------
    def register_task_class(self, name, description):
        self._d["taxonomy"][name] = {"name": name,
                                     "description": description,
                                     "at": _now()}
        self._persist()
        return dict(self._d["taxonomy"][name])

    def classify_task(self, task_class):
        if task_class in self._d["taxonomy"]:
            return {"task_class": task_class, "known": True}
        return {"task_class": "UNKNOWN_TASK", "known": False,
                "note": "unknown task is not forced into a wrong "
                        "class — route conservatively or open a "
                        "capability gap (§151)"}

    # ---------------- static rules (§54) ----------------
    def add_static_rule(self, task_class, capability_id, authority,
                        statement_id=None):
        if authority == "FOUNDER" and not statement_id:
            raise RoutingError("founder routing rule needs an authority "
                               "statement id")
        self._d["static_rules"].append(
            {"task_class": task_class, "capability_id": capability_id,
             "authority": authority, "statement_id": statement_id,
             "at": _now()})
        self._persist()
        return dict(self._d["static_rules"][-1])

    # ---------------- routing (§50-59) ----------------
    def route(self, task_class, requirements=(), child_facing=False,
              risk="NORMAL", fallback_of=None):
        elig = self.reg.eligible(list(requirements),
                                 task_class=task_class,
                                 child_facing=child_facing)
        eligible = [e for e in elig if e["eligible"]]
        ineligible = [e for e in elig if not e["eligible"]]
        # static rules outrank learned preference
        for rule in self._d["static_rules"]:
            if rule["task_class"] == task_class:
                target = next((e for e in eligible
                               if e["capability_id"] ==
                               rule["capability_id"]), None)
                if target:
                    return self._make_route(
                        task_class, target["capability_id"],
                        reason=f"STATIC_{rule['authority']}_RULE "
                               f"(statement {rule['statement_id']}) — "
                               "outranks learned preference",
                        confidence="RULE", eligible=eligible,
                        ineligible=ineligible, risk=risk,
                        fallback_of=fallback_of)
        if not eligible:
            # §59 FAIL CLOSED
            rt = self._make_route(
                task_class, None,
                reason="FAIL_CLOSED: no eligible capability satisfies "
                       "the hard requirements — BLOCKED, no silent "
                       "downgrade to an ineligible fallback",
                confidence="NONE", eligible=[], ineligible=ineligible,
                risk=risk, fallback_of=fallback_of, blocked=True)
            return rt
        # evidence-backed ranking among eligible only
        best = self.arena.best_by_task_class()["per_task_class"].get(
            task_class)
        scored = []
        for e in eligible:
            score, evid = 0.0, None
            if best and best["capability_id"] == e["capability_id"]:
                score, evid = best["score"], best["evidence_id"]
            # observed-outcome learning (§55, §144)
            hist = [o for o in self._d["outcomes"]
                    if o["capability_id"] == e["capability_id"]
                    and o["task_class"] == task_class]
            wins = sum(1 for o in hist if o["success"])
            scored.append({"capability_id": e["capability_id"],
                           "benchmark_score": score,
                           "evidence_id": evid,
                           "observed": {"n": len(hist), "wins": wins}})
        scored.sort(key=lambda s: (s["benchmark_score"],
                                   s["observed"]["wins"]), reverse=True)
        top = scored[0]
        if top["evidence_id"] is None and \
                top["observed"]["n"] == 0:
            # §53 routing unknown
            return self._make_route(
                task_class, top["capability_id"],
                reason="EVIDENCE_INSUFFICIENT: routed conservatively; "
                       "an arena experiment is requested before "
                       "high-trust use",
                confidence="UNKNOWN", eligible=eligible,
                ineligible=ineligible, risk=risk,
                fallback_of=fallback_of,
                experiment_requested=True)
        conf = "HIGH" if top["benchmark_score"] >= 0.8 or \
            top["observed"]["wins"] >= 3 else "MODERATE"
        if risk == "HIGH":
            conf_note = ("HIGH-RISK task: not optimized for speed/cost "
                         "alone; strongest evidence-backed route "
                         "selected (§222-223)")
        else:
            conf_note = None
        return self._make_route(
            task_class, top["capability_id"],
            reason=f"evidence-backed selection: benchmark "
                   f"{top['benchmark_score']:.2f} "
                   f"(evidence {top['evidence_id']}), observed "
                   f"{top['observed']['wins']}/{top['observed']['n']}",
            confidence=conf, eligible=eligible, ineligible=ineligible,
            risk=risk, fallback_of=fallback_of, note=conf_note)

    def _make_route(self, task_class, capability_id, reason, confidence,
                    eligible, ineligible, risk, fallback_of=None,
                    blocked=False, experiment_requested=False,
                    note=None):
        rid = _id("rt")
        degradation = None
        if fallback_of:
            orig = self._d["routes"].get(fallback_of)
            degradation = {
                "fallback_of": fallback_of,
                "surface": "NO SILENT DOWNGRADE: this is a fallback "
                           "route — any material loss of security/"
                           "privacy/quality/truth/capability versus "
                           f"route {fallback_of} is hereby surfaced, "
                           "not hidden",
                "original_capability": orig["capability_id"]
                if orig else None}
        r = {"route_id": rid, "task_class": task_class,
             "capability_id": capability_id, "selected": capability_id,
             "reason": reason, "confidence": confidence,
             "confidence_source": "evidence/rules only — never vibes",
             "eligible": [e["capability_id"] for e in eligible],
             "ineligible": [{"capability_id": e["capability_id"],
                             "reasons": e["reasons"]}
                            for e in ineligible],
             "risk": risk, "blocked": blocked,
             "experiment_requested": experiment_requested,
             "fallback": None, "degradation": degradation,
             "authority_note": "ROUTER != AUTHORITY: this route grants "
                               "no permission; authority gates apply "
                               "unchanged",
             "note": note, "at": _now(), "truth": "LOCAL_DECISION"}
        self._d["routes"][rid] = r
        self._persist()
        self.k.audit.append({"event": "ROUTE_SELECTED", "id": rid,
                             "task_class": task_class,
                             "capability": str(capability_id),
                             "blocked": blocked})
        return dict(r)

    def explain(self, route_id):
        """§51: WHY DID YOU USE THIS CAPABILITY?"""
        r = self._d["routes"].get(route_id)
        if not r:
            raise RoutingError("unknown route")
        return {"route_id": route_id, "why": r["reason"],
                "why_not": r["ineligible"],
                "confidence": r["confidence"],
                "confidence_source": r["confidence_source"],
                "authority_note": r["authority_note"]}

    def fallback(self, route_id, requirements=(), child_facing=False):
        """§57-59: fallback chain with surfaced degradation; fail
        closed when the fallback would violate a hard requirement."""
        r = self._d["routes"].get(route_id)
        if not r:
            raise RoutingError("unknown route")
        return self.route(r["task_class"], requirements, child_facing,
                          risk=r["risk"], fallback_of=route_id)

    def record_outcome(self, route_id, success, note=""):
        """§55/§144: adaptive learning from observed outcomes. §227:
        a route with a failed required stage is not a success."""
        r = self._d["routes"].get(route_id)
        if not r:
            raise RoutingError("unknown route")
        o = {"route_id": route_id,
             "capability_id": r["capability_id"],
             "task_class": r["task_class"], "success": bool(success),
             "note": note, "at": _now()}
        self._d["outcomes"].append(o)
        self._persist()
        return dict(o)


class CompositionEngine:
    """§60-67: capability pipelines with per-stage contracts."""

    def __init__(self, kernel, registry):
        self.k = kernel
        self.reg = registry
        self.store = kernel.store
        self._d = self.store.read_json("composition.json",
                                       {"pipelines": {}, "runs": {}})

    def _persist(self):
        self.store.write_json("composition.json", self._d)

    def define(self, name, stages):
        """stages: [{capability_id, input, output, authority,
        failure_behavior}]"""
        for s in stages:
            for key in ("capability_id", "input", "output", "authority",
                        "failure_behavior"):
                if key not in s:
                    raise RoutingError(f"stage contract missing '{key}'")
            self.reg._c(s["capability_id"])
        pid = _id("pipe")
        cfg = {"pipeline_id": pid, "name": name,
               "stages": [dict(s) for s in stages],
               "version": 1,
               "trust_note": "COMPOSITION != TRUST MERGE: combining "
                             "stages does not merge their permissions; "
                             "each stage keeps only its own authority",
               "config_hash": hashlib.sha256(json.dumps(
                   stages, sort_keys=True).encode()).hexdigest(),
               "at": _now()}
        self._d["pipelines"][pid] = cfg
        self._persist()
        return dict(cfg)

    def run(self, pipeline_id, stage_results):
        """stage_results: [{ok, output, note}] aligned to stages.
        §63: one stage failure is not hidden by later fluent output."""
        p = self._d["pipelines"].get(pipeline_id)
        if not p:
            raise RoutingError("unknown pipeline")
        if len(stage_results) != len(p["stages"]):
            raise RoutingError("stage results must align to stages")
        provenance = []
        failed = []
        for s, r in zip(p["stages"], stage_results):
            provenance.append({"capability_id": s["capability_id"],
                               "ok": bool(r["ok"]),
                               "output": r.get("output"),
                               "note": r.get("note", "")})
            if not r["ok"]:
                failed.append(s["capability_id"])
        rid = _id("prun")
        rec = {"run_id": rid, "pipeline_id": pipeline_id,
               "provenance": provenance,
               "failed_stages": failed,
               "success": not failed,
               "final_output": (provenance[-1]["output"]
                                if not failed else None),
               "failure_surface": (None if not failed else
                                   "PARTIAL FAILURE SURFACED: stages "
                                   f"{failed} failed — the pipeline "
                                   "result is NOT success regardless "
                                   "of how fluent later output looks"),
               "at": _now()}
        self._d["runs"][rid] = rec
        self._persist()
        return dict(rec)

    def complexity_tax(self, pipeline_id, single_cost, single_latency,
                       stage_costs, stage_latencies):
        """§66: extra components incur measured cost."""
        p = self._d["pipelines"].get(pipeline_id)
        if not p:
            raise RoutingError("unknown pipeline")
        total_cost = sum(stage_costs)
        total_latency = sum(stage_latencies)
        return {"pipeline_id": pipeline_id,
                "stages": len(p["stages"]),
                "cost_vs_single": total_cost / max(single_cost, 1e-9),
                "latency_vs_single": total_latency /
                max(single_latency, 1e-9),
                "failure_surface_multiplier": len(p["stages"]),
                "note": "complexity tax measured: latency, cost, "
                        "failure surface, maintenance and security "
                        "surface all grow with stages"}
