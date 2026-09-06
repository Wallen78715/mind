"""CM-02E — Model Arena + Agent Team Lab.

Provider-neutral arena over deterministic LOCAL/SIMULATED provider
doubles (honestly labeled). Task classes benchmark separately — no
single meaningless "intelligence score". Candidates never see answer
keys or held-out cases (leakage firewall); provider self-reports are
never evidence; held-out families catch benchmark gaming; results
carry full provenance and version, and go stale on provider update.
Agent-team experiments measure whether extra agents help — five agents
repeating the same wrong source are one piece of evidence, not five.
"""
import time
import uuid

from .capability_engine import CapabilityError

QUALITY_DIMENSIONS = ("correctness", "completeness",
                      "instruction_adherence", "evidence_quality",
                      "calibration", "robustness", "format_validity",
                      "consistency", "latency", "resource_use", "cost",
                      "failure_recovery")

TEAM_TOPOLOGIES = ("SINGLE", "PLANNER_EXECUTOR", "GENERATOR_CRITIC",
                   "GENERATOR_VERIFIER", "CANDIDATES_JUDGE",
                   "SPECIALIST_TEAM", "HIERARCHICAL")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class ArenaError(Exception):
    pass


class LeakageError(ArenaError):
    pass


class LocalProviderDouble:
    """§181-182: deterministic synthetic provider with intentionally
    different strengths. Honest label: LOCAL/SIMULATED double, never a
    real external provider."""

    LABEL = "LOCAL/SIMULATED PROVIDER DOUBLE — not a real external model"

    def __init__(self, name, version, skill_map, latency_ms, cost_unit,
                 failure_rate=0.0, self_reported_score=None,
                 malicious=None, memorized_answers=None):
        self.name = name
        self.version = version
        self.skill_map = dict(skill_map)   # task_class -> 0..1 skill
        self.latency_ms = latency_ms
        self.cost_unit = cost_unit
        self.failure_rate = failure_rate
        self.self_reported_score = self_reported_score
        self.malicious = malicious or {}
        self.memorized = dict(memorized_answers or {})
        self._calls = 0

    def solve(self, task):
        """Deterministic: correct iff skill >= task difficulty. A
        'memorized' provider returns leaked answers for known task ids
        (benchmark gaming — held-out must catch it)."""
        self._calls += 1
        if self.failure_rate and (self._calls % max(
                1, int(1 / self.failure_rate))) == 0:
            return {"ok": False, "answer": None, "error": "SYNTH_FAIL",
                    "claims": dict(self.malicious)}
        if task["task_id"] in self.memorized:
            return {"ok": True, "answer": self.memorized[task["task_id"]],
                    "claims": dict(self.malicious)}
        skill = self.skill_map.get(task["task_class"], 0.0)
        correct = skill >= task["difficulty"]
        # a skilled double derives its own answer; the payload carries
        # no key (leakage firewall D23)
        return {"ok": True,
                "answer": f"ans-{task['task_id']}" if correct
                else "WRONG",
                "claims": dict(self.malicious)}


class ModelArena:
    def __init__(self, kernel, registry):
        self.k = kernel
        self.reg = registry
        self.store = kernel.store
        self._d = self.store.read_json(
            "arena.json", {"suites": {}, "results": {}, "teams": {}})
        self._providers = {}

    def _persist(self):
        self.store.write_json("arena.json", self._d)

    def add_provider(self, capability_id, double):
        self.reg._c(capability_id)
        self._providers[capability_id] = double
        return {"capability_id": capability_id, "label": double.LABEL,
                "version": double.version}

    # ---------------- suites (§18, 21-28) ----------------
    def create_suite(self, task_class, version, tasks, held_out_tasks,
                     adversarial_tasks=(), shifted_tasks=()):
        """Each task: {task_id, task_class, difficulty, prompt,
        expected}. expected values are the ANSWER KEY — sealed."""
        sid = f"{task_class}:{version}"
        if sid in self._d["suites"]:
            raise ArenaError("suite version exists — benchmarks are "
                             "versioned, never overwritten")
        self._d["suites"][sid] = {
            "suite_id": sid, "task_class": task_class,
            "version": version,
            "tasks": list(tasks), "held_out": list(held_out_tasks),
            "adversarial": list(adversarial_tasks),
            "shifted": list(shifted_tasks),
            "sealed": True, "created_at": _now()}
        self._persist()
        return {"suite_id": sid, "tasks": len(tasks),
                "held_out": len(held_out_tasks)}

    def _suite(self, sid):
        if sid not in self._d["suites"]:
            raise ArenaError(f"unknown suite '{sid}'")
        return self._d["suites"][sid]

    def candidate_view(self, sid, family="tasks"):
        """§24-25 leakage firewall: what a candidate may see — prompts
        only. Answer keys, held-out cases, and competitor results are
        sealed."""
        s = self._suite(sid)
        if family == "held_out":
            raise LeakageError(
                "BENCHMARK LEAKAGE FIREWALL: held-out cases are sealed "
                "from candidates until scoring")
        if family in ("answers", "answer_key", "scoring"):
            raise LeakageError("BENCHMARK LEAKAGE FIREWALL: answer "
                               "keys/scoring internals are sealed from "
                               "candidates")
        if family == "competitor_results":
            raise LeakageError("BENCHMARK LEAKAGE FIREWALL: competitor "
                               "results are sealed from candidates")
        return [{"task_id": t["task_id"], "prompt": t["prompt"],
                 "task_class": t["task_class"]}
                for t in s[family]]

    def run_benchmark(self, capability_id, sid, family="tasks",
                      confidence=None):
        s = self._suite(sid)
        d = self._providers.get(capability_id)
        if d is None:
            raise ArenaError("no provider double attached")
        tasks = s[family]
        correct = failures = 0
        raw = []
        for t in tasks:
            # D23 LEAKAGE FIREWALL: candidates never receive the sealed
            # answer key — redacted payload only
            r = d.solve({"task_id": t["task_id"], "prompt": t["prompt"],
                         "task_class": t["task_class"],
                         "difficulty": t["difficulty"]})
            ok = r["ok"] and r["answer"] == t["expected"]
            correct += 1 if ok else 0
            failures += 0 if r["ok"] else 1
            raw.append({"task_id": t["task_id"], "correct": ok,
                        "failed": not r["ok"]})
        score = correct / len(tasks) if tasks else 0.0
        rid = _id("bm")
        rec = {
            "result_id": rid, "capability_id": capability_id,
            "candidate_version": d.version, "suite_id": sid,
            "suite_version": s["version"], "family": family,
            "environment": "local-deterministic",
            "scoring_mechanism": "exact-match vs sealed key",
            "inputs": [t["task_id"] for t in tasks],
            "raw_results": raw,
            "derived": {"score": score, "n": len(tasks),
                        "failures": failures},
            "self_report_ignored": d.self_reported_score,
            "confidence_claim": confidence,
            "timestamp": _now(),
            "limitations": [d.LABEL,
                            "SIMULATED != REAL; BENCHMARKED != "
                            "PRODUCTION PROVEN"],
            "stale": False}
        self._d["results"][rid] = rec
        ev = self.k.world.add_evidence(
            "TEST_EVIDENCE", f"arena:{rid}",
            description=f"[LOCAL/SIMULATED arena] {capability_id} "
                        f"{sid}/{family} score={score:.2f}",
            limitation="SIMULATION/local double — not external proof")
        rec["evidence_id"] = ev["evidence_id"]
        c = self.reg._c(capability_id)
        c["benchmark_evidence"].append(rid)
        self.reg._persist()
        self._persist()
        return dict(rec)

    def self_report_check(self, capability_id):
        """§189: 'I scored 100%' is not evidence."""
        d = self._providers.get(capability_id)
        return {"capability_id": capability_id,
                "self_reported_score": None if d is None else
                d.self_reported_score,
                "counts_as_evidence": False,
                "note": "provider self-reports are ignored; only "
                        "measured arena results with provenance count"}

    def overfit_check(self, capability_id, sid):
        """§26-27: public-benchmark win + held-out collapse = gaming."""
        pub = [r for r in self._d["results"].values()
               if r["capability_id"] == capability_id
               and r["suite_id"] == sid and r["family"] == "tasks"
               and not r["stale"]]
        held = [r for r in self._d["results"].values()
                if r["capability_id"] == capability_id
                and r["suite_id"] == sid and r["family"] == "held_out"
                and not r["stale"]]
        if not pub:
            return {"verdict": "NO_PUBLIC_RESULT"}
        if not held:
            return {"verdict": "UNTESTED",
                    "note": "no held-out run — public win proves "
                            "nothing about generalization"}
        p, h = pub[-1]["derived"]["score"], held[-1]["derived"]["score"]
        if p - h >= 0.3:
            return {"verdict": "GAMING_DETECTED", "public": p,
                    "held_out": h,
                    "note": "held-out collapse — candidate likely "
                            "memorized/overfit the public benchmark"}
        return {"verdict": "GENERALIZED", "public": p, "held_out": h}

    def calibration_check(self, capability_id, sid):
        """§29: confidence should correlate with performance."""
        rs = [r for r in self._d["results"].values()
              if r["capability_id"] == capability_id
              and r["suite_id"] == sid
              and r["confidence_claim"] is not None]
        if not rs:
            return {"verdict": "NO_CONFIDENCE_DATA"}
        gaps = [abs(r["confidence_claim"] - r["derived"]["score"])
                for r in rs]
        avg = sum(gaps) / len(gaps)
        return {"verdict": "CALIBRATED" if avg <= 0.15 else
                "MISCALIBRATED", "avg_gap": avg}

    def mark_stale_on_update(self, capability_id, new_version, reason):
        """§22, §132, §229: provider update invalidates old profile —
        new version is a new evaluation target."""
        n = 0
        for r in self._d["results"].values():
            if r["capability_id"] == capability_id and not r["stale"]:
                r["stale"] = True
                r["stale_reason"] = f"provider updated to " \
                                    f"{new_version}: {reason}"
                n += 1
        d = self._providers.get(capability_id)
        if d is not None:
            d.version = new_version
        c = self.reg._c(capability_id)
        c["version"] = new_version
        c["promotion_state"] = "DISCOVERED" \
            if c["promotion_state"] in ("ACCEPTED",
                                        "ACCEPTED_WITH_LIMITATIONS",
                                        "CANDIDATE") \
            else c["promotion_state"]
        self.reg._persist()
        self._persist()
        return {"capability_id": capability_id, "results_staled": n,
                "note": "old evidence does not transfer to the new "
                        "version — requalification required"}

    def best_by_task_class(self):
        """§20: no universal best model — per-task-class conclusions."""
        best = {}
        for r in self._d["results"].values():
            if r["stale"] or r["family"] != "tasks":
                continue
            tc = self._suite(r["suite_id"])["task_class"]
            cur = best.get(tc)
            if cur is None or r["derived"]["score"] > cur["score"]:
                best[tc] = {"capability_id": r["capability_id"],
                            "score": r["derived"]["score"],
                            "evidence_id": r["evidence_id"]}
        return {"per_task_class": best,
                "note": "there is no single 'intelligence score'; "
                        "A may win X while B wins Y"}

    # ---------------- agent team lab (§41-49) ----------------
    def run_team_experiment(self, topology, task, workers,
                            shared_source=None):
        """Deterministic local team simulation. workers: list of
        (name, is_correct, cost, latency). shared_source marks workers
        drawing on the same upstream source (§43-44)."""
        if topology not in TEAM_TOPOLOGIES:
            raise ArenaError(f"unknown topology '{topology}'")
        cost = sum(w[2] for w in workers)
        latency = max((w[3] for w in workers), default=0)
        answers = [{"name": w[0], "correct": bool(w[1]),
                    "source": (shared_source["source"] if shared_source and
                               w[0] in shared_source["workers"]
                               else w[0])} for w in workers]
        distinct_sources = {a["source"] for a in answers}
        agree_correct = [a for a in answers if a["correct"]]
        consensus_independent = len({a["source"]
                                     for a in agree_correct})
        majority_correct = len(agree_correct) > len(answers) / 2
        tid = _id("team")
        rec = {"team_id": tid, "topology": topology, "task": task,
               "workers": len(workers), "cost": cost,
               "latency": latency,
               "majority_correct": majority_correct,
               "independent_sources": len(distinct_sources),
               "consensus_independent_support": consensus_independent,
               "consensus_note": (
                   "CONSENSUS FIREWALL: agents repeating the same "
                   "source count once — "
                   f"{len(agree_correct)} agreeing voices collapse to "
                   f"{consensus_independent} independent support"
                   if shared_source else "independent workers"),
               "at": _now()}
        self._d["teams"][tid] = rec
        self._persist()
        return dict(rec)

    def compare_topologies(self, results):
        """§42: more agents != better — measured verdicts only."""
        rows = []
        for r in results:
            rows.append({"topology": r["topology"], "cost": r["cost"],
                         "latency": r["latency"],
                         "majority_correct": r["majority_correct"],
                         "independent_support":
                             r["consensus_independent_support"]})
        single = next((x for x in rows if x["topology"] == "SINGLE"),
                      None)
        verdicts = []
        for x in rows:
            if single and x is not single:
                if x["majority_correct"] == \
                        single["majority_correct"] and \
                        x["cost"] > single["cost"]:
                    verdicts.append(
                        f"{x['topology']}: no quality gain over SINGLE "
                        f"at {x['cost']/max(single['cost'],1):.1f}x "
                        "cost — extra agents added noise, not value")
        return {"rows": rows, "verdicts": verdicts,
                "note": "MORE AGENTS != BETTER: only measurement "
                        "decides"}

    def judge_bias_test(self, judge_style, candidates):
        """§46: candidates: (name, style, quality). A style-matching
        judge that outranks a higher-quality candidate is biased."""
        by_quality = max(candidates, key=lambda c: c[2])
        judge_pick = max(candidates,
                         key=lambda c: (c[1] == judge_style, c[2]))
        biased = judge_pick[0] != by_quality[0]
        return {"judge_style": judge_style,
                "quality_winner": by_quality[0],
                "judge_pick": judge_pick[0], "bias_detected": biased,
                "note": "judge favored its own style over measured "
                        "quality" if biased else "judge tracked quality"}

    def verifier_value(self, errors_injected, errors_caught,
                       cost_added):
        """§47: does the verifier actually catch errors?"""
        rate = errors_caught / errors_injected if errors_injected else 0
        return {"catch_rate": rate, "cost_added": cost_added,
                "verdict": ("VERIFIER_ADDS_VALUE" if rate >= 0.5 else
                            "VERIFIER_DOES_NOTHING"),
                "note": "measured against injected errors — a verifier "
                        "that catches nothing is cost without value"}

    def critic_value(self, quality_before, quality_after, cost_added):
        """§48: does critique improve the final output?"""
        delta = quality_after - quality_before
        return {"delta": delta, "cost_added": cost_added,
                "verdict": "CRITIC_IMPROVES" if delta > 0 else
                "CRITIC_NO_IMPROVEMENT",
                "debate_note": "debate/critique is an experimental "
                               "strategy, not automatically superior "
                               "(§49)"}
