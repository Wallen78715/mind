"""CM-02D Discovery Engine — hypothesis lab + experiment design lab.

Pre-registration freezes the protocol (canonical hash) before results;
changing primary criteria after start creates a NEW immutable version
(moving-goalpost firewall). HARKing is structurally prevented: protocol
lineage and timestamps make "the hypothesis predicted this all along"
unclaimable after observation. SUPPORTED is never PROVEN. Experiments
must not all confirm the favorite hypothesis — discrimination
experiments are enforced for material questions.
"""
import hashlib
import json
import time
import uuid

from .discovery import DiscoveryError

HYPOTHESIS_STATES = ("PROPOSED", "TESTABLE", "TESTING", "SUPPORTED",
                     "WEAKENED", "FALSIFIED", "UNRESOLVED", "SUPERSEDED",
                     "RETAINED_WITH_LIMITATIONS",
                     "NON_FALSIFIABLE", "DESCRIPTIVE", "SPECULATIVE")

EXPERIMENT_TYPES = ("UNIT_EXPERIMENT", "SYSTEM_EXPERIMENT", "SIMULATION",
                    "BENCHMARK", "A_B_COMPARISON", "STRESS_TEST",
                    "FAULT_INJECTION", "CAUSAL_INTERVENTION", "ABLATION",
                    "ROBUSTNESS_TEST", "REPLICATION",
                    "ARCHITECTURE_COMPARISON", "ALGORITHM_COMPARISON")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


def _canonical_hash(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"))
        .encode()).hexdigest()


class ExperimentError(Exception):
    pass


class HypothesisLab:
    def __init__(self, kernel, discovery):
        self.k = kernel
        self.disc = discovery
        self.store = kernel.store
        self._d = self.store.read_json("hypothesis_lab.json",
                                       {"hypotheses": {}})

    def _persist(self):
        self.store.write_json("hypothesis_lab.json", self._d)

    def propose(self, pid, statement, mechanism="", question_id=None,
                scope="GLOBAL", assumptions=(), predictions=(),
                falsification_conditions=()):
        p = self.disc._p(pid)
        hid = _id("dh")
        if falsification_conditions:
            status = "PROPOSED"
        else:
            # §17 falsifiability gate: without a falsifier it is labeled,
            # never treated as experimentally provable science
            status = "SPECULATIVE" if predictions else "DESCRIPTIVE"
        h = {"hypothesis_id": hid, "program_id": pid,
             "question_id": question_id, "statement": statement,
             "mechanism": mechanism,
             "mechanism_note": "mechanism remains hypothesis until "
                               "supported (§49)",
             "scope": scope, "assumptions": list(assumptions),
             "predictions": list(predictions),
             "supporting_evidence": [], "contradicting_evidence": [],
             "falsification_conditions": list(falsification_conditions),
             "alternative_hypotheses": [], "confidence": None,
             "status": status, "created_at": _now(),
             "updated_at": _now()}
        self._d["hypotheses"][hid] = h
        p["hypotheses"].append(hid)
        self.disc._persist()
        self._persist()
        return dict(h)

    def _h(self, hid):
        if hid not in self._d["hypotheses"]:
            raise ExperimentError(f"unknown hypothesis '{hid}'")
        return self._d["hypotheses"][hid]

    def link_alternatives(self, hid, other_ids):
        h = self._h(hid)
        for o in other_ids:
            self._h(o)
            if o not in h["alternative_hypotheses"]:
                h["alternative_hypotheses"].append(o)
            oh = self._h(o)
            if hid not in oh["alternative_hypotheses"]:
                oh["alternative_hypotheses"].append(hid)
        self._persist()
        return dict(h)

    def mark_testable(self, hid):
        h = self._h(hid)
        if not h["falsification_conditions"]:
            raise ExperimentError(
                "falsifiability gate: state what observation would count "
                "against this hypothesis, or it stays "
                "NON_FALSIFIABLE/DESCRIPTIVE/SPECULATIVE")
        h["status"] = "TESTABLE"
        h["updated_at"] = _now()
        self._persist()
        return dict(h)

    def apply_result(self, hid, supports, evidence_id, note=""):
        h = self._h(hid)
        self.k.world.evidence(evidence_id)
        bucket = "supporting_evidence" if supports else \
            "contradicting_evidence"
        if evidence_id not in h[bucket]:
            h[bucket].append(evidence_id)
        if not supports and any(
                note and fc.lower() in note.lower()
                for fc in h["falsification_conditions"]):
            h["status"] = "FALSIFIED"
        elif h["contradicting_evidence"] and h["supporting_evidence"]:
            h["status"] = "WEAKENED"
        elif h["contradicting_evidence"]:
            h["status"] = "WEAKENED"
        elif h["supporting_evidence"]:
            h["status"] = "SUPPORTED"
        h["updated_at"] = _now()
        self._persist()
        return dict(h)

    def falsify(self, hid, evidence_id, observed):
        h = self._h(hid)
        self.k.world.evidence(evidence_id)
        h["contradicting_evidence"].append(evidence_id)
        h["status"] = "FALSIFIED"
        h["falsified"] = {"observed": observed, "evidence": evidence_id,
                          "at": _now()}
        h["updated_at"] = _now()
        self._persist()
        return dict(h)

    def note_supported_is_not_proven(self, hid):
        h = self._h(hid)
        return {"hypothesis_id": hid, "status": h["status"],
                "proven": False,
                "note": "SUPPORTED is an evidence direction, not PROOF — "
                        "world-model strength rules govern any PROVEN "
                        "claim and hypotheses never self-promote"}


class ExperimentLab:
    def __init__(self, kernel, discovery, hyplab):
        self.k = kernel
        self.disc = discovery
        self.hyp = hyplab
        self.store = kernel.store
        self._d = self.store.read_json(
            "experiment_lab.json", {"protocols": {}, "baselines": {},
                                    "results_seen": {}})

    def _persist(self):
        self.store.write_json("experiment_lab.json", self._d)

    # ---------------- baselines (§27-29) ----------------
    def register_baseline(self, description, version, environment,
                          metrics, evidence_id, limitations=()):
        self.k.world.evidence(evidence_id)
        bid = _id("bl")
        self._d["baselines"][bid] = {
            "baseline_id": bid, "description": description,
            "version": version, "evidence": evidence_id,
            "environment": environment, "metrics": dict(metrics),
            "measurement_date": _now(), "limitations": list(limitations),
            "stale": False}
        self._persist()
        return dict(self._d["baselines"][bid])

    def mark_baseline_stale(self, bid, reason):
        b = self._d["baselines"].get(bid)
        if not b:
            raise ExperimentError("unknown baseline")
        b["stale"] = True
        b["stale_reason"] = reason
        self._persist()
        return dict(b)

    def fair_comparison_check(self, bid, candidate_environment,
                              candidate_metrics):
        b = self._d["baselines"].get(bid)
        if not b:
            raise ExperimentError("unknown baseline")
        issues = []
        if b["stale"]:
            issues.append(f"BASELINE_STALE: {b.get('stale_reason')}")
        if candidate_environment != b["environment"]:
            issues.append("ENVIRONMENT_MISMATCH")
        missing = set(b["metrics"]) - set(candidate_metrics)
        if missing:
            issues.append(f"METRIC_COVERAGE_GAP: {sorted(missing)}")
        return {"fair": not issues,
                "verdict": "COMPARABLE" if not issues else
                "COMPARISON_LIMITED",
                "issues": issues}

    # ---------------- protocols & pre-registration (§21-26) ----------
    def design(self, pid, objective, experiment_type, hypothesis_ids,
               metrics, success_criteria, failure_criteria,
               falsification_conditions, stop_conditions,
               variables=(), controls=(), baseline_id=None,
               environment="local", inputs=(), procedure=(),
               sample_plan="single-run (no statistical sampling claim)",
               randomization_plan="deterministic seed (no statistical "
                                  "randomization claim)",
               replication_plan="required before any finding",
               capability_requirements=(), authority_requirements=(),
               resource_bounds="LOCAL_LOW", risks=(), question_id=None):
        p = self.disc._p(pid)
        if experiment_type not in EXPERIMENT_TYPES:
            raise ExperimentError(f"unknown experiment type "
                                  f"'{experiment_type}'")
        if not stop_conditions:
            raise ExperimentError("stop conditions required — no "
                                  "unbounded experiments")
        if not success_criteria or not failure_criteria:
            raise ExperimentError("success AND failure criteria required "
                                  "before any observation")
        hyps = [self.hyp._h(h) for h in hypothesis_ids]
        for h in hyps:
            if h["status"] in ("NON_FALSIFIABLE", "DESCRIPTIVE",
                               "SPECULATIVE"):
                raise ExperimentError(
                    f"hypothesis {h['hypothesis_id']} is "
                    f"{h['status']} — it cannot enter an experiment "
                    "claiming testability")
        if experiment_type in ("A_B_COMPARISON", "BENCHMARK",
                               "ARCHITECTURE_COMPARISON",
                               "ALGORITHM_COMPARISON") and not baseline_id:
            raise ExperimentError("comparative experiments require an "
                                  "explicit baseline (§27)")
        if baseline_id and baseline_id not in self._d["baselines"]:
            raise ExperimentError("unknown baseline")
        eid = _id("ex")
        registered = {
            "primary_hypothesis_ids": list(hypothesis_ids),
            "primary_metrics": list(metrics),
            "success_criteria": list(success_criteria),
            "failure_criteria": list(failure_criteria),
            "falsification_conditions": list(falsification_conditions),
            "analysis_plan": list(procedure),
            "stop_conditions": list(stop_conditions)}
        proto = {
            "experiment_id": eid, "program_id": pid,
            "question_id": question_id,
            "hypothesis_ids": list(hypothesis_ids),
            "objective": objective, "experiment_type": experiment_type,
            "variables": list(variables), "controls": list(controls),
            "control_note": (None if controls else
                             "NO CONTROLS — controlled causal evidence "
                             "must not be implied (§30)"),
            "baseline": baseline_id, "environment": environment,
            "inputs": list(inputs), "procedure": list(procedure),
            "metrics": list(metrics),
            "success_criteria": list(success_criteria),
            "failure_criteria": list(failure_criteria),
            "falsification_conditions": list(falsification_conditions),
            "stop_conditions": list(stop_conditions),
            "sample_plan": sample_plan,
            "randomization_plan": randomization_plan,
            "replication_plan": replication_plan,
            "capability_requirements": list(capability_requirements),
            "authority_requirements": list(authority_requirements),
            "resource_bounds": resource_bounds, "risks": list(risks),
            "pre_registration": registered,
            "pre_registration_hash": _canonical_hash(registered),
            "pre_registered_at": _now(),
            "version": 1, "supersedes": None, "superseded_by": None,
            "status": "PRE_REGISTERED",
            "started_at": None, "observations": [],
            "post_hoc_analyses": []}
        self._d["protocols"][eid] = proto
        p["experiments"].append(eid)
        self.disc._persist()
        self._persist()
        self.k.audit.append({"event": "EXPERIMENT_PRE_REGISTERED",
                             "id": eid,
                             "protocol_hash": proto["pre_registration_hash"]})
        return dict(proto)

    def _e(self, eid):
        if eid not in self._d["protocols"]:
            raise ExperimentError(f"unknown experiment '{eid}'")
        return self._d["protocols"][eid]

    def start(self, eid):
        e = self._e(eid)
        if e["status"] != "PRE_REGISTERED":
            raise ExperimentError("only PRE_REGISTERED experiments start")
        e["status"] = "RUNNING"
        e["started_at"] = _now()
        self._persist()
        return dict(e)

    def amend(self, eid, changes, reason):
        """§24 moving-goalpost firewall: after start, primary criteria
        changes create a NEW protocol version; the original is immutable
        and its hash unchanged."""
        old = self._e(eid)
        if not reason:
            raise ExperimentError("amendment requires a reason")
        primary_keys = set(old["pre_registration"].keys())
        touched_primary = primary_keys & set(changes.keys())
        if old["status"] == "PRE_REGISTERED" and not touched_primary:
            old.update({k: v for k, v in changes.items()
                        if k not in ("pre_registration",
                                     "pre_registration_hash",
                                     "version", "experiment_id")})
            self._persist()
            return dict(old)
        # running (or primary-criteria change): fork a new version
        new = json.loads(json.dumps(old))
        eid2 = _id("ex")
        new["experiment_id"] = eid2
        new["version"] = old["version"] + 1
        new["supersedes"] = eid
        new["superseded_by"] = None
        new["status"] = "PRE_REGISTERED"
        new["started_at"] = None
        new["observations"] = []
        new["post_hoc_analyses"] = []
        new["amendment_reason"] = reason
        for k, v in changes.items():
            if k in ("pre_registration_hash", "experiment_id", "version"):
                raise ExperimentError("hash/id/version are not amendable")
            new[k] = v
        reg = {kk: new[kk] if kk != "primary_hypothesis_ids" and
               kk != "primary_metrics" and kk != "analysis_plan"
               else new.get(
                   {"primary_hypothesis_ids": "hypothesis_ids",
                    "primary_metrics": "metrics",
                    "analysis_plan": "procedure"}[kk])
               for kk in old["pre_registration"].keys()}
        new["pre_registration"] = reg
        new["pre_registration_hash"] = _canonical_hash(reg)
        new["pre_registered_at"] = _now()
        old["superseded_by"] = eid2
        self._d["protocols"][eid2] = new
        self.disc._p(old["program_id"])["experiments"].append(eid2)
        self.disc._persist()
        self._persist()
        self.k.audit.append({"event": "EXPERIMENT_VERSIONED",
                             "from": eid, "to": eid2, "reason": reason})
        return dict(new)

    def observe(self, eid, note, measurement_ids=()):
        e = self._e(eid)
        if e["status"] != "RUNNING":
            raise ExperimentError("observations attach to RUNNING "
                                  "experiments")
        e["observations"].append({"note": note,
                                  "measurement_ids": list(measurement_ids),
                                  "at": _now()})
        self._d["results_seen"][eid] = _now()
        self._persist()
        return dict(e)

    def post_hoc(self, eid, analysis):
        """§25: exploration after observation is allowed but is labeled
        POST_HOC — it can never be presented as a pre-registered
        result."""
        e = self._e(eid)
        entry = {"label": "POST_HOC — exploratory; NOT a "
                          "PRE_REGISTERED_RESULT",
                 "analysis": analysis, "at": _now()}
        e["post_hoc_analyses"].append(entry)
        self._persist()
        return entry

    def harking_check(self, eid, hypothesis_id):
        """§26 HARKing firewall: a hypothesis created or rewritten after
        results were first seen cannot claim it predicted them."""
        e = self._e(eid)
        h = self.hyp._h(hypothesis_id)
        # D20: walk the full supersession lineage — a later protocol
        # version cannot launder a post-observation hypothesis into a
        # "pre-registered" prediction. The earliest observation anywhere
        # in the chain governs.
        first_seen = None
        cur = e
        while cur is not None:
            seen = self._d["results_seen"].get(cur["experiment_id"])
            if seen is not None and (first_seen is None or
                                     seen < first_seen):
                first_seen = seen
            cur = (self._d["protocols"].get(cur["supersedes"])
                   if cur["supersedes"] else None)
        pre_registered = hypothesis_id in \
            e["pre_registration"]["primary_hypothesis_ids"]
        written_after = (first_seen is not None and
                         h["created_at"] > first_seen)
        updated_after = (first_seen is not None and
                         h["updated_at"] > first_seen)
        ok = pre_registered and not written_after
        return {"experiment_id": eid, "hypothesis_id": hypothesis_id,
                "pre_registered": pre_registered,
                "hypothesis_created_after_results": written_after,
                "hypothesis_updated_after_results": updated_after,
                "may_claim_prediction": ok,
                "note": (None if ok else
                         "HARKING FIREWALL: this hypothesis cannot claim "
                         "it predicted the observed result")}

    def conclude(self, eid, outcome, reason):
        e = self._e(eid)
        if e["status"] != "RUNNING":
            raise ExperimentError("only RUNNING experiments conclude")
        if outcome not in ("SUCCESS_CRITERIA_MET", "FAILURE_CRITERIA_MET",
                           "FALSIFIED", "INCONCLUSIVE", "ABORTED"):
            raise ExperimentError("unknown outcome — UNKNOWN/INCONCLUSIVE "
                                  "is acceptable; invented outcomes are "
                                  "not")
        e["status"] = "CONCLUDED"
        e["outcome"] = {"outcome": outcome, "reason": reason,
                        "at": _now()}
        self._persist()
        return dict(e)

    # ---------------- favorite-hypothesis attack (§19-20) -------------
    def allocation_check(self, pid):
        p = self.disc._p(pid)
        hyp_targets = {}
        discrimination = 0
        total = 0
        for eid in p["experiments"]:
            e = self._d["protocols"][eid]
            if e.get("superseded_by"):
                continue
            total += 1
            if len(e["hypothesis_ids"]) > 1:
                discrimination += 1
            for h in e["hypothesis_ids"]:
                hyp_targets[h] = hyp_targets.get(h, 0) + 1
        monoculture = (total >= 3 and len(hyp_targets) == 1)
        return {"program_id": pid, "experiments": total,
                "discrimination_experiments": discrimination,
                "favorite_hypothesis_monoculture": monoculture,
                "verdict": ("VIOLATION: all experiments confirm one "
                            "hypothesis — discrimination experiments "
                            "required" if monoculture and
                            discrimination == 0 else "OK")}

    def design_discrimination(self, pid, hyp_a, hyp_b, metrics,
                              divergent_predictions, **kw):
        """§20: experiment where competing hypotheses predict different
        outcomes."""
        a, b = self.hyp._h(hyp_a), self.hyp._h(hyp_b)
        if not divergent_predictions:
            raise ExperimentError("discrimination requires divergent "
                                  "predictions between the hypotheses")
        return self.design(
            pid, f"discriminate {hyp_a} vs {hyp_b}", "A_B_COMPARISON"
            if "baseline_id" in kw else "UNIT_EXPERIMENT",
            [hyp_a, hyp_b], metrics,
            success_criteria=[f"observation matches exactly one "
                              f"hypothesis: {divergent_predictions}"],
            failure_criteria=["observation matches neither prediction"],
            falsification_conditions=list(divergent_predictions),
            stop_conditions=["single discriminating observation"],
            **kw)
