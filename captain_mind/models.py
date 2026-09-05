"""Model Brain (CM-01E).

Captain's model-of-models. Captain identity NEVER equals the current
AI provider — models are tools to Captain. Registry records carry full
truth state; nothing is claimed connected/proven without evidence.

Arena: the benchmarking FRAMEWORK is LOCAL REAL (it really runs,
deterministically, offline). Performance of external models is
SIMULATED via labeled synthetic adapters — the two are never conflated:
every result row carries the adapter's reality label.

Expansion: DISCOVER→TEST→BENCHMARK→ATTACK→COMPARE→RECOMMEND→APPROVAL IF
MATERIAL→REGISTER. High-impact activation without Ebrahim approval is
structurally refused.
"""
import time
import uuid

from .memory import _record_hash
from .capability import CapabilityState, EXECUTABLE_STATES

MODEL_CLASSES = ("REASONING", "CODING", "VISION", "IMAGE", "VIDEO", "VOICE",
                 "AUDIO", "3D", "RESEARCH", "OTHER")

BENCH_STALE_SECONDS = 30 * 24 * 3600.0


class ModelBrainError(Exception):
    pass


class ModelIntegrityError(ModelBrainError):
    pass


class RoutingRefused(ModelBrainError):
    pass


class ActivationRefused(ModelBrainError):
    pass


class SyntheticAdapter:
    """Deterministic local adapter. reality is LOCAL_REAL for the local
    planner-style adapter, SIMULATED for stand-ins of external models."""

    def __init__(self, provider, model_id, quality, cost_per_call,
                 latency_ms, reality, fail=False):
        self.provider = provider
        self.model_id = model_id
        self.quality = quality
        self.cost_per_call = cost_per_call
        self.latency_ms = latency_ms
        self.reality = reality
        self.fail = fail

    def run_case(self, case):
        if self.fail:
            raise RuntimeError(f"adapter {self.model_id} failure injected")
        if not isinstance(case, dict) or "input" not in case or "expected" not in case:
            raise ModelBrainError("malformed benchmark case")
        # deterministic: quality q means the adapter solves the first
        # round(q*len) cases of any corpus ordering — no randomness.
        return {"output": case["expected"] if case["solvable_at"] <= self.quality
                else "wrong", "reality": self.reality}


class ModelBrain:
    FILE = "models.json"

    def __init__(self, kernel):
        self.k = kernel
        self._adapters = {}
        self._load()

    # ---------- persistence ----------
    def _load(self):
        data = self.k.store.read_json(self.FILE)
        if data is None:
            data = {"captain_id": self.k.identity.captain_id,
                    "models": {}, "benchmarks": {}, "proposals": {}}
            self.k.store.write_json(self.FILE, data)
        if data.get("captain_id") != self.k.identity.captain_id:
            self._fail("model registry belongs to a foreign captain_id")
        for section in ("models", "benchmarks"):
            for rid, rec in data[section].items():
                body = {k: v for k, v in rec.items() if k != "record_hash"}
                if _record_hash(body) != rec.get("record_hash"):
                    self._fail(f"{section} record tampered/corrupt: {rid}")
        self._data = data

    def _fail(self, reason):
        self.k.audit.append({"event": "MODEL_INTEGRITY_FAILURE", "reason": reason})
        raise ModelIntegrityError(reason)

    def _persist(self):
        self.k.store.write_json(self.FILE, self._data)

    def _seal(self, rec):
        body = {k: v for k, v in rec.items() if k != "record_hash"}
        rec["record_hash"] = _record_hash(body)
        return rec

    # ---------- registry ----------
    def register_model(self, provider, model_id, capability_class, status,
                       adapter=None, limitations=(), approved_uses=(),
                       forbidden_uses=(), cost_per_call=None, latency_ms=None,
                       evidence=None, provenance="registered by build"):
        if capability_class not in MODEL_CLASSES:
            raise ModelBrainError(f"unknown capability class '{capability_class}'")
        status = CapabilityState(status)
        if status in EXECUTABLE_STATES and not evidence:
            raise ModelBrainError(
                f"status '{status.value}' requires evidence — no fabricated truth")
        key = f"{provider}/{model_id}"
        rec = {
            "key": key, "provider": provider, "model_id": model_id,
            "capability_class": capability_class,
            "status": status.value,
            "adapter_status": "PRESENT" if adapter else "ABSENT",
            "verification_status": "VERIFIED" if evidence else "UNVERIFIED",
            "benchmark_evidence": [], "cost_per_call": cost_per_call,
            "latency_ms": latency_ms, "limitations": list(limitations),
            "approved_uses": list(approved_uses),
            "forbidden_uses": list(forbidden_uses),
            "last_tested": None, "version": 1,
            "evidence": evidence,
            "provenance": provenance, "updated_at": time.time(),
        }
        self._seal(rec)
        self._data["models"][key] = rec
        if adapter:
            self._adapters[key] = adapter
        self._persist()
        self.k.audit.append({"event": "MODEL_REGISTERED", "key": key,
                             "class": capability_class, "status": status.value})
        return dict(rec)

    def model_truth(self, key):
        if key not in self._data["models"]:
            raise ModelBrainError(f"unknown model '{key}'")
        return dict(self._data["models"][key])

    # ---------- arena (framework LOCAL REAL) ----------
    def define_benchmark(self, name, capability_class, corpus):
        if capability_class not in MODEL_CLASSES:
            raise ModelBrainError("unknown capability class")
        if not corpus or not all(
                isinstance(c, dict) and {"input", "expected", "solvable_at"} <= set(c)
                for c in corpus):
            raise ModelBrainError("malformed benchmark corpus")
        bid = "bench-" + uuid.uuid4().hex
        rec = {"bench_id": bid, "name": name,
               "capability_class": capability_class,
               "corpus": corpus, "created_at": time.time(),
               "framework_reality": "LOCAL_REAL"}
        self._seal(rec)
        self._data["benchmarks"][bid] = rec
        self._persist()
        self.k.audit.append({"event": "BENCHMARK_DEFINED", "bench_id": bid,
                             "cases": len(corpus)})
        return dict(rec)

    def run_benchmark(self, bench_id, model_keys):
        if bench_id not in self._data["benchmarks"]:
            raise ModelBrainError(f"unknown benchmark '{bench_id}'")
        bench = self._data["benchmarks"][bench_id]
        results = []
        for key in model_keys:
            model = self.model_truth(key)
            adapter = self._adapters.get(key)
            if adapter is None:
                results.append({"key": key, "score": None,
                                "reality": "NOT CONNECTED",
                                "note": "no adapter present; cannot benchmark — "
                                        "score is truthfully absent"})
                continue
            solved, errors = 0, 0
            for case in bench["corpus"]:
                try:
                    out = adapter.run_case(case)
                    if out["output"] == case["expected"]:
                        solved += 1
                except Exception as e:
                    errors += 1
            results.append({"key": key,
                            "score": round(solved / len(bench["corpus"]), 3),
                            "errors": errors,
                            "reality": adapter.reality,
                            "cases": len(bench["corpus"])})
        scored = [r for r in results if r["score"] is not None]
        winner = max(scored, key=lambda r: (r["score"], r["key"]))["key"] \
            if scored else None
        run = {"run_id": "benchrun-" + uuid.uuid4().hex, "bench_id": bench_id,
               "results": results, "winner": winner,
               "framework_reality": "LOCAL_REAL",
               "limitations": ["synthetic corpus; SIMULATED adapters do not "
                               "measure real external model performance"],
               "timestamp": time.time(),
               "provenance": {"session_id": self.k.identity.session_id}}
        self._seal(run)
        self._data["benchmarks"][run["run_id"]] = run
        for key in model_keys:
            if key in self._data["models"]:
                m = self._data["models"][key]
                m["benchmark_evidence"].append(run["run_id"])
                m["last_tested"] = run["timestamp"]
                self._seal(m)
        self._persist()
        self.k.audit.append({"event": "BENCHMARK_RUN", "run_id": run["run_id"],
                             "winner": winner})
        return dict(run)

    # ---------- router ----------
    def route(self, capability_class, task_use="general",
              max_cost=None, max_latency_ms=None):
        """Controlled selection: verified + executable + policy-clean +
        constraint-satisfying; best fresh benchmark score wins, cost as
        tiebreak. Refuses truthfully when nothing qualifies."""
        candidates, rejections = [], []
        now = time.time()
        for key, m in self._data["models"].items():
            if m["capability_class"] != capability_class:
                continue
            reason = None
            if CapabilityState(m["status"]) not in EXECUTABLE_STATES:
                reason = f"status '{m['status']}'"
            elif m["verification_status"] != "VERIFIED":
                reason = "unverified"
            elif task_use in m["forbidden_uses"]:
                reason = f"use '{task_use}' is forbidden for this model"
            elif m["approved_uses"] and task_use not in m["approved_uses"]:
                reason = f"use '{task_use}' not in approved uses"
            elif max_cost is not None and (m["cost_per_call"] is None or
                                           m["cost_per_call"] > max_cost):
                reason = "cost constraint violated or cost unknown"
            elif max_latency_ms is not None and (m["latency_ms"] is None or
                                                 m["latency_ms"] > max_latency_ms):
                reason = "latency constraint violated or latency unknown"
            elif m["last_tested"] is not None and \
                    now - m["last_tested"] > BENCH_STALE_SECONDS:
                reason = "benchmark evidence stale; re-verification required"
            if reason:
                rejections.append({"key": key, "reason": reason})
            else:
                score = self._latest_score(m)
                candidates.append((score if score is not None else -1.0,
                                   -(m["cost_per_call"] or 0), key))
        if not candidates:
            self.k.audit.append({"event": "ROUTING_REFUSED",
                                 "class": capability_class,
                                 "task_use": task_use,
                                 "rejections": rejections})
            raise RoutingRefused(
                f"no qualified model for class '{capability_class}' / use "
                f"'{task_use}': " + "; ".join(
                    f"{r['key']}: {r['reason']}" for r in rejections) if rejections
                else f"no models registered for class '{capability_class}'")
        candidates.sort()
        chosen = candidates[-1][2]
        self.k.audit.append({"event": "MODEL_ROUTED", "class": capability_class,
                             "task_use": task_use, "chosen": chosen,
                             "rejections": rejections})
        return {"chosen": chosen, "rejections": rejections,
                "truth": self.model_truth(chosen)}

    def _latest_score(self, model):
        best = None
        for run_id in model["benchmark_evidence"]:
            run = self._data["benchmarks"].get(run_id)
            if not run:
                continue
            for r in run["results"]:
                if r["key"] == model["key"] and r["score"] is not None:
                    best = r["score"] if best is None else max(best, r["score"])
        return best

    # ---------- capability expansion (no silent activation) ----------
    MATERIAL_CLASSES = ("VIDEO", "VOICE", "3D", "IMAGE")

    def propose_model(self, provider, model_id, capability_class,
                      benchmark_run_id, recommendation):
        if benchmark_run_id not in self._data["benchmarks"]:
            raise ModelBrainError("proposal requires an existing benchmark run "
                                  "as evidence")
        pid = "modelprop-" + uuid.uuid4().hex
        prop = {"proposal_id": pid, "provider": provider, "model_id": model_id,
                "capability_class": capability_class,
                "evidence_run": benchmark_run_id,
                "recommendation": recommendation,
                "status": "PROPOSED", "created_at": time.time()}
        self._data["proposals"][pid] = prop
        self._persist()
        self.k.authority.record("CAPTAIN", "CAPTAIN_RECOMMENDATION",
                                subject=f"model:{provider}/{model_id}",
                                detail=recommendation)
        self.k.audit.append({"event": "MODEL_PROPOSED", "proposal_id": pid})
        return dict(prop)

    def activate_proposal(self, proposal_id, actor="CAPTAIN"):
        if proposal_id not in self._data["proposals"]:
            raise ModelBrainError(f"unknown proposal '{proposal_id}'")
        prop = self._data["proposals"][proposal_id]
        material = prop["capability_class"] in self.MATERIAL_CLASSES
        subject = f"model:{prop['provider']}/{prop['model_id']}"
        if material and not self.k.authority.is_approved(subject):
            self.k.audit.append({"event": "MODEL_ACTIVATION_REFUSED",
                                 "proposal_id": proposal_id,
                                 "reason": "material capability requires "
                                           "explicit Ebrahim approval"})
            raise ActivationRefused(
                f"'{subject}' is a material capability "
                f"({prop['capability_class']}) and has no EBRAHIM_APPROVAL — "
                "silent activation refused")
        prop["status"] = "ACTIVATED"
        self._persist()
        self.k.audit.append({"event": "MODEL_ACTIVATED",
                             "proposal_id": proposal_id, "actor": actor})
        return dict(prop)
