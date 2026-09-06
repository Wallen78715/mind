"""CM-02D Discovery Engine — measurement, causal intelligence,
replication.

Raw measurements are immutable and stored before interpretation.
Metrics are registered with direction/limitations/gaming risk; the
primary metric cannot be silently substituted after an unfavorable
result, easier metrics cannot be swapped in to flatter a candidate,
and multi-metric tradeoffs must surface (no single-score laundering).
"Statistically significant" is unclaimable without a real method.
Correlation can never be promoted to causation: causal claims climb a
bounded evidence ladder and controlled causal evidence requires actual
controls. Replication: one run is not replication; runs sharing the
same cached output or hidden failure source are not independent.
"""
import time
import uuid

CAUSAL_LEVELS = ("ASSOCIATION", "TEMPORAL_SEQUENCE",
                 "MECHANISTIC_SUPPORT", "INTERVENTION_EVIDENCE",
                 "CONTROLLED_CAUSAL_EVIDENCE")

REPLICATION_TYPES = ("EXACT_RERUN", "TECHNICAL_REPLICATION",
                     "INDEPENDENT_REPLICATION",
                     "ENVIRONMENT_REPLICATION", "METHOD_VARIATION",
                     "CONCEPTUAL_REPLICATION")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class MeasurementError(Exception):
    pass


class CausalError(Exception):
    pass


class ReplicationError(Exception):
    pass


class MeasurementLab:
    def __init__(self, kernel, explab):
        self.k = kernel
        self.exp = explab
        self.store = kernel.store
        self._d = self.store.read_json(
            "measurement_lab.json",
            {"metrics": {}, "measurements": {}, "primary_metric": {}})

    def _persist(self):
        self.store.write_json("measurement_lab.json", self._d)

    # ---------------- metric registry (§36) ----------------
    def register_metric(self, name, meaning, unit, direction,
                        valid_range, measurement_method,
                        known_limitations=(), gaming_risk="UNKNOWN"):
        if direction not in ("HIGHER_IS_BETTER", "LOWER_IS_BETTER",
                             "TARGET_VALUE"):
            raise MeasurementError("metric direction required")
        self._d["metrics"][name] = {
            "name": name, "meaning": meaning, "unit": unit,
            "direction": direction, "valid_range": list(valid_range),
            "measurement_method": measurement_method,
            "known_limitations": list(known_limitations),
            "gaming_risk": gaming_risk, "registered_at": _now()}
        self._persist()
        return dict(self._d["metrics"][name])

    def _metric(self, name):
        if name not in self._d["metrics"]:
            raise MeasurementError(f"unregistered metric '{name}' — "
                                   "measurements require registered "
                                   "metrics")
        return self._d["metrics"][name]

    # ---------------- measurements (§33-35) ----------------
    def record(self, experiment_id, metric, raw_value, method,
               environment="local", artifact_reference=None,
               source="local-run", integrity="UNVERIFIED",
               limitations=()):
        m = self._metric(metric)
        lo, hi = m["valid_range"]
        if not (lo <= raw_value <= hi):
            raise MeasurementError(
                f"raw value {raw_value} outside registered valid range "
                f"[{lo},{hi}] — refused, not clamped")
        mid = _id("ms")
        rec = {"measurement_id": mid, "experiment_id": experiment_id,
               "metric": metric, "raw_value": raw_value,
               "unit": m["unit"], "method": method, "timestamp": _now(),
               "environment": environment,
               "artifact_reference": artifact_reference,
               "source": source, "integrity": integrity,
               "limitations": list(limitations), "immutable": True}
        self._d["measurements"][mid] = rec
        self._persist()
        self.k.audit.append({"event": "MEASUREMENT_RECORDED", "id": mid,
                             "metric": metric})
        return dict(rec)

    def measurement(self, mid):
        if mid not in self._d["measurements"]:
            raise MeasurementError(f"unknown measurement '{mid}'")
        return dict(self._d["measurements"][mid])

    def amend_raw(self, mid, *_a, **_k):
        raise MeasurementError(
            "raw measurements are immutable (§35) — derived calculations "
            "must be stored separately, never overwrite raw data")

    def derive(self, mid, name, value, formula):
        base = self.measurement(mid)
        did = _id("dv")
        rec = {"derived_id": did, "from_measurement": mid, "name": name,
               "value": value, "formula": formula, "at": _now(),
               "raw_untouched": base["raw_value"]}
        self._d.setdefault("derived", {})[did] = rec
        self._persist()
        return dict(rec)

    # ---------------- primary metric firewalls (§37-38) ---------------
    def set_primary_metric(self, experiment_id, metric):
        self._metric(metric)
        cur = self._d["primary_metric"].get(experiment_id)
        seen = self.exp._d["results_seen"].get(experiment_id)
        if cur and seen:
            raise MeasurementError(
                "METRIC SUBSTITUTION ATTACK blocked: the primary metric "
                "cannot change after results were observed — amend via a "
                "new pre-registered protocol version instead")
        if cur and metric != cur["metric"]:
            hist = cur.get("history", [])
            hist.append({"from": cur["metric"], "to": metric,
                         "at": _now()})
            self._d["primary_metric"][experiment_id] = {
                "metric": metric, "history": hist}
        else:
            self._d["primary_metric"][experiment_id] = {
                "metric": metric,
                "history": self._d["primary_metric"].get(
                    experiment_id, {}).get("history", [])}
        self._persist()
        return dict(self._d["primary_metric"][experiment_id])

    def vanity_check(self, experiment_id, proposed_metric,
                     candidate_favors):
        """§37: choosing an easier metric merely because the candidate
        looks better on it is refused when the registered metric has
        higher gaming risk coverage."""
        m = self._metric(proposed_metric)
        cur = self._d["primary_metric"].get(experiment_id)
        if cur and candidate_favors and m["gaming_risk"] in ("HIGH",):
            return {"allowed": False,
                    "verdict": "VANITY_METRIC_ATTACK: easier/high-gaming-"
                               "risk metric favoring the candidate is "
                               "refused as primary"}
        return {"allowed": True, "verdict": "OK"}

    # ---------------- tradeoffs & composites (§39-40) ----------------
    def tradeoff_report(self, experiment_id):
        rows = {}
        for r in self._d["measurements"].values():
            if r["experiment_id"] != experiment_id:
                continue
            rows.setdefault(r["metric"], []).append(r["raw_value"])
        report = []
        for metric, vals in rows.items():
            m = self._metric(metric)
            report.append({"metric": metric, "direction": m["direction"],
                           "values": vals})
        return {"experiment_id": experiment_id, "metrics": report,
                "note": "multi-metric integrity: improvements and "
                        "regressions surface together — no single-score "
                        "laundering (§39)"}

    def composite(self, name, components, weights, normalization,
                  rationale):
        if set(components) != set(weights):
            raise MeasurementError("every component needs an explicit "
                                   "weight")
        for c in components:
            self._metric(c)
        return {"composite": name, "components": list(components),
                "weights": dict(weights),
                "normalization": normalization, "rationale": rationale,
                "authority_note": "a composite score grants no authority "
                                  "and proves nothing by itself (§40)"}

    # ---------------- uncertainty & significance (§41-43) -------------
    def statistical_claim(self, experiment_id, claim, method=None,
                          evidence_id=None):
        if "significan" in claim.lower():
            if not method or not evidence_id:
                raise MeasurementError(
                    "STATISTICAL CLAIM FIREWALL: 'statistically "
                    "significant' requires an actual method and evidence "
                    "— single runs and vibes do not qualify (§42)")
            self.k.world.evidence(evidence_id)
        return {"experiment_id": experiment_id, "claim": claim,
                "method": method, "evidence_id": evidence_id,
                "recorded_at": _now()}

    def effect_size_note(self, metric, delta, baseline_value):
        m = self._metric(metric)
        rel = (abs(delta) / abs(baseline_value)) if baseline_value else \
            None
        practical = rel is not None and rel >= 0.05
        return {"metric": metric, "delta": delta,
                "relative": rel,
                "practically_meaningful": practical,
                "note": "a tiny measurable win may be strategically "
                        "irrelevant (§43)" if not practical else
                        "magnitude appears practically meaningful"}


class CausalLab:
    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json(
            "causal_lab.json", {"claims": {}, "graphs": {}})

    def _persist(self):
        self.store.write_json("causal_lab.json", self._d)

    def assert_causal(self, cause, effect, level, evidence_ids=(),
                      confounders=(), mechanism=None, controls=()):
        if level not in CAUSAL_LEVELS:
            raise CausalError(f"unknown causal evidence level '{level}'")
        for e in evidence_ids:
            self.k.world.evidence(e)
        if level == "CONTROLLED_CAUSAL_EVIDENCE" and not controls:
            raise CausalError(
                "no control group: controlled causal evidence must not "
                "be implied (§30)")
        if level in ("INTERVENTION_EVIDENCE",
                     "CONTROLLED_CAUSAL_EVIDENCE") and not evidence_ids:
            raise CausalError(f"{level} requires evidence")
        cid = _id("cz")
        self._d["claims"][cid] = {
            "causal_id": cid, "cause": cause, "effect": effect,
            "level": level,
            "label": ("CAUSAL_HYPOTHESIS" if level in
                      ("ASSOCIATION", "TEMPORAL_SEQUENCE",
                       "MECHANISTIC_SUPPORT") else level),
            "evidence_ids": list(evidence_ids),
            "confounders": [{"confounder": c, "status": "PLAUSIBLE"}
                            for c in confounders],
            "mechanism": mechanism,
            "mechanism_note": "mechanism remains hypothesis until "
                              "supported",
            "controls": list(controls), "created_at": _now()}
        self._persist()
        return dict(self._d["claims"][cid])

    def _c(self, cid):
        if cid not in self._d["claims"]:
            raise CausalError(f"unknown causal claim '{cid}'")
        return self._d["claims"][cid]

    def promote(self, cid, to_level, evidence_ids=(), controls=()):
        """§45 hard test: correlation never becomes causation without
        intervention/controlled evidence; unresolved plausible
        confounders block controlled-causal promotion."""
        c = self._c(cid)
        if to_level not in CAUSAL_LEVELS:
            raise CausalError("unknown level")
        cur_i, to_i = (CAUSAL_LEVELS.index(c["level"]),
                       CAUSAL_LEVELS.index(to_level))
        if to_i <= cur_i:
            raise CausalError("promotion must move up the ladder")
        if to_level in ("INTERVENTION_EVIDENCE",
                        "CONTROLLED_CAUSAL_EVIDENCE"):
            if not evidence_ids:
                raise CausalError(
                    "CORRELATION != CAUSATION: promotion to "
                    f"{to_level} requires intervention/controlled "
                    "evidence — association volume never suffices")
            for e in evidence_ids:
                ev = self.k.world.evidence(e)
                if ev["class"] not in ("RUNTIME_EVIDENCE",
                                       "TEST_EVIDENCE",
                                       "AUDIT_EVIDENCE"):
                    raise CausalError(
                        "intervention evidence must be direct "
                        "runtime/test/audit evidence, not documents or "
                        "external assertions")
                lim = str(ev.get("limitation") or "")
                if "SIMULATION" in lim.upper():
                    raise CausalError(
                        "SIMULATION PROOF != EXTERNAL PROOF (D21): "
                        "digital-twin/simulated evidence cannot climb "
                        "the causal ladder to intervention or "
                        "controlled levels — it supports hypotheses "
                        "only")
        if to_level == "CONTROLLED_CAUSAL_EVIDENCE":
            if not (controls or c["controls"]):
                raise CausalError("no controls tracked — controlled "
                                  "causal evidence must not be implied")
            open_conf = [x["confounder"] for x in c["confounders"]
                         if x["status"] == "PLAUSIBLE"]
            if open_conf:
                raise CausalError(f"plausible confounders unresolved: "
                                  f"{open_conf}")
        c["level"] = to_level
        c["label"] = to_level
        c["evidence_ids"].extend(evidence_ids)
        if controls:
            c["controls"].extend(controls)
        self._persist()
        return dict(c)

    def resolve_confounder(self, cid, confounder, status, evidence_id):
        c = self._c(cid)
        if status not in ("RULED_OUT", "CONFIRMED_CONFOUNDER"):
            raise CausalError("confounders resolve to RULED_OUT or "
                              "CONFIRMED_CONFOUNDER")
        self.k.world.evidence(evidence_id)
        for x in c["confounders"]:
            if x["confounder"] == confounder:
                x["status"] = status
                x["evidence_id"] = evidence_id
                self._persist()
                return dict(c)
        raise CausalError("confounder not registered")

    def ablation_record(self, target, component_removed, effect_observed,
                        evidence_id):
        self.k.world.evidence(evidence_id)
        return {"ablation_id": _id("ab"), "target": target,
                "component_removed": component_removed,
                "effect_observed": effect_observed,
                "evidence_id": evidence_id,
                "note": "ablation indicates contribution; causal level "
                        "governed by the ladder", "at": _now()}

    # ---------------- causal graphs (§50-51) ----------------
    def graph(self, name):
        g = self._d["graphs"].setdefault(
            name, {"name": name, "edges": [],
                   "note": "bounded causal HYPOTHESIS graph — not "
                           "ground truth (§50)"})
        self._persist()
        return g

    def add_edge(self, name, cause, effect):
        g = self.graph(name)
        if (cause, effect) in [tuple(e) for e in g["edges"]]:
            return dict(g)
        g["edges"].append([cause, effect])
        if self._has_cycle(g):
            g["edges"].remove([cause, effect])
            self._persist()
            raise CausalError("causal cycle detected — DAG semantics "
                              "refused the edge (§51)")
        self._persist()
        return dict(g)

    def _has_cycle(self, g):
        adj = {}
        for a, b in g["edges"]:
            adj.setdefault(a, []).append(b)
        seen, path = set(), set()

        def visit(n):
            if n in path:
                return True
            if n in seen:
                return False
            seen.add(n)
            path.add(n)
            for m in adj.get(n, []):
                if visit(m):
                    return True
            path.discard(n)
            return False
        return any(visit(n) for n in list(adj))


class ReplicationLab:
    def __init__(self, kernel, explab):
        self.k = kernel
        self.exp = explab
        self.store = kernel.store
        self._d = self.store.read_json("replication_lab.json",
                                       {"replications": {}})

    def _persist(self):
        self.store.write_json("replication_lab.json", self._d)

    def record_replication(self, experiment_id, rtype, outcome,
                           evidence_id, environment="local",
                           output_fingerprint=None,
                           shared_failure_sources=()):
        if rtype not in REPLICATION_TYPES:
            raise ReplicationError(f"unknown replication type '{rtype}'")
        self.exp._e(experiment_id)
        self.k.world.evidence(evidence_id)
        rid = _id("rp")
        rec = {"replication_id": rid, "experiment_id": experiment_id,
               "type": rtype, "outcome": outcome,
               "evidence_id": evidence_id, "environment": environment,
               "output_fingerprint": output_fingerprint,
               "shared_failure_sources": list(shared_failure_sources),
               "provenance": {"recorded_at": _now(),
                              "source": "local replication lab"},
               "at": _now()}
        self._d["replications"][rid] = rec
        self._persist()
        return dict(rec)

    def replication_status(self, experiment_id):
        """§52-54: one run is not replication; identical fingerprints or
        shared hidden failure sources collapse to ONE effective
        replication."""
        reps = [r for r in self._d["replications"].values()
                if r["experiment_id"] == experiment_id
                and r["outcome"] == "REPRODUCED"]
        if not reps:
            return {"experiment_id": experiment_id,
                    "replicated": False,
                    "effective_independent": 0,
                    "note": "one original run is not replication (§52)"}
        fingerprints = {}
        failure_groups = {}
        effective = []
        for r in reps:
            fp = r["output_fingerprint"]
            if fp is not None and fp in fingerprints:
                continue  # cached/identical output does not add (§54)
            shared = tuple(sorted(r["shared_failure_sources"]))
            if shared and shared in failure_groups:
                continue  # same hidden failure source group
            if fp is not None:
                fingerprints[fp] = r["replication_id"]
            if shared:
                failure_groups[shared] = r["replication_id"]
            effective.append(r)
        independent = [r for r in effective
                       if r["type"] == "INDEPENDENT_REPLICATION"]
        return {"experiment_id": experiment_id,
                "replicated": len(effective) >= 2,
                "runs_recorded": len(reps),
                "effective_independent": len(effective),
                "truly_independent": len(independent),
                "collapsed_duplicates": len(reps) - len(effective),
                "note": ("multiple runs sharing cached output or a "
                         "hidden failure source are not independent "
                         "replications (§54)"
                         if len(reps) != len(effective) else "clean")}
