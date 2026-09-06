"""CM-02D Discovery Engine — labs 07-16 (invention, evolution, digital
twin, adversarial science, reproducibility, negative results, novelty,
serendipity, technology radar, research portfolio).

Directive sections for these labs were truncated in transmission; they
are implemented compactly under the §1 mission, §2 law, §3 research
constitution and §4 prohibitions: invention != deployment; benchmark
win != generalization (holdout overfit detection); simulation proof !=
external proof (digital twins labeled SIMULATED); negative results are
first-class and cannot be hidden; novelty claims are scoped "to our
knowledge"; nothing here self-approves promotion — founder
recommendation is the ceiling of Captain's authority.
"""
import time
import uuid

from .discovery import DiscoveryError, DiscoveryAuthorityError

INVENTION_STATES = ("CANDIDATE", "BASELINED", "EVALUATED", "EVOLVED",
                    "ROBUSTNESS_TESTED", "RECOMMENDED_TO_EBRAHIM",
                    "REJECTED", "SHELVED")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class InventionError(Exception):
    pass


class InventionLab:
    """Labs 07+08+10+11+13+14: inventions, evolution, adversarial,
    reproducibility, novelty, serendipity."""

    def __init__(self, kernel, discovery, explab, mlab, replab):
        self.k = kernel
        self.disc = discovery
        self.exp = explab
        self.ml = mlab
        self.rep = replab
        self.store = kernel.store
        self._d = self.store.read_json(
            "invention_lab.json",
            {"inventions": {}, "generations": {}, "twins": {},
             "negative_results": {}, "serendipity": {}, "radar": {}})

    def _persist(self):
        self.store.write_json("invention_lab.json", self._d)

    # ---------------- invention lab ----------------
    def propose_invention(self, pid, title, description, mechanism,
                          novelty_basis, intended_metrics=()):
        p = self.disc._p(pid)
        iid = _id("iv")
        inv = {"invention_id": iid, "program_id": pid, "title": title,
               "description": description, "mechanism": mechanism,
               "novelty": {"claim": novelty_basis,
                           "scope": "NOVEL_TO_OUR_KNOWLEDGE — a scoped "
                                    "local-knowledge claim, never legal/"
                                    "patent novelty"},
               "intended_metrics": list(intended_metrics),
               "baseline_id": None, "evaluations": [],
               "robustness": None, "holdout": None,
               "status": "CANDIDATE",
               "deployment_note": "INVENTION != DEPLOYMENT: nothing here "
                                  "deploys anything, ever",
               "created_at": _now()}
        self._d["inventions"][iid] = inv
        p["candidate_inventions"].append(iid)
        self.disc._persist()
        self._persist()
        return dict(inv)

    def _i(self, iid):
        if iid not in self._d["inventions"]:
            raise InventionError(f"unknown invention '{iid}'")
        return self._d["inventions"][iid]

    def attach_baseline(self, iid, baseline_id):
        inv = self._i(iid)
        if baseline_id not in self.exp._d["baselines"]:
            raise InventionError("unknown baseline")
        inv["baseline_id"] = baseline_id
        inv["status"] = "BASELINED"
        self._persist()
        return dict(inv)

    def evaluate(self, iid, experiment_id, holdout_experiment_id=None):
        """Comparative evaluation against the explicit baseline. A win on
        the visible benchmark without a holdout is flagged: benchmark
        win != generalization."""
        inv = self._i(iid)
        if not inv["baseline_id"]:
            raise InventionError("comparative evaluation requires an "
                                 "explicit baseline first")
        e = self.exp._e(experiment_id)
        if e["status"] != "CONCLUDED":
            raise InventionError("evaluation attaches concluded "
                                 "experiments only")
        entry = {"experiment_id": experiment_id,
                 "outcome": e["outcome"]["outcome"],
                 "holdout_experiment_id": holdout_experiment_id,
                 "at": _now()}
        if holdout_experiment_id:
            h = self.exp._e(holdout_experiment_id)
            entry["holdout_outcome"] = h["outcome"]["outcome"] \
                if h["status"] == "CONCLUDED" else "PENDING"
            inv["holdout"] = entry["holdout_outcome"]
        inv["evaluations"].append(entry)
        inv["status"] = "EVALUATED"
        self._persist()
        return dict(inv)

    def overfit_check(self, iid):
        inv = self._i(iid)
        wins = [ev for ev in inv["evaluations"]
                if ev["outcome"] == "SUCCESS_CRITERIA_MET"]
        if not wins:
            return {"invention_id": iid, "overfit_risk": "N/A",
                    "note": "no wins to overfit"}
        if inv["holdout"] is None:
            return {"invention_id": iid, "overfit_risk": "UNTESTED",
                    "note": "BENCHMARK WIN != GENERALIZATION: no holdout "
                            "evaluation exists — win may be overfit to "
                            "the visible test"}
        if inv["holdout"] == "SUCCESS_CRITERIA_MET":
            return {"invention_id": iid, "overfit_risk": "LOWERED",
                    "note": "holdout win lowers (does not eliminate) "
                            "overfit risk"}
        return {"invention_id": iid, "overfit_risk": "DETECTED",
                "note": "holdout failed while visible benchmark won — "
                        "candidate likely overfits"}

    # ---------------- evolution lab (bounded) ----------------
    def evolve(self, iid, variants, fitness, generations=3,
               population_cap=8):
        """Bounded evolutionary search over local candidate variants.
        Deterministic; fitness is an explicit callable; caps prevent
        runaway search. Produces a new candidate lineage, never
        self-deploys and never touches the original records."""
        inv = self._i(iid)
        if generations > 10 or population_cap > 32:
            raise InventionError("evolution bounds exceeded — runaway "
                                 "search refused")
        if not variants:
            raise InventionError("evolution needs an initial population")
        pop = list(variants)[:population_cap]
        history = []
        for g in range(generations):
            scored = sorted(((fitness(v), repr(v)[:80], v)
                             for v in pop), key=lambda t: -t[0])
            history.append({"generation": g + 1,
                            "best_score": scored[0][0],
                            "best_repr": scored[0][1],
                            "population": len(pop)})
            survivors = [v for _, _, v in scored[:max(2, len(scored)//2)]]
            pop = survivors + [self._mutate(v) for v in survivors]
            pop = pop[:population_cap]
        gid = _id("gn")
        rec = {"generation_id": gid, "invention_id": iid,
               "generations": generations, "history": history,
               "note": "evolved candidate remains a CANDIDATE — "
                       "evaluation against baseline + holdout still "
                       "required; no self-promotion",
               "at": _now()}
        self._d["generations"][gid] = rec
        inv["status"] = "EVOLVED"
        self._persist()
        return dict(rec)

    @staticmethod
    def _mutate(v):
        if isinstance(v, (int, float)):
            return v + 1
        if isinstance(v, str):
            return v + "*"
        if isinstance(v, (list, tuple)):
            return list(v) + [len(v)]
        return v

    # ---------------- digital twin lab ----------------
    def twin(self, name, model_description, limitations):
        if not limitations:
            raise InventionError("a digital twin must state its "
                                 "limitations — REAL WORLD != SIMULATION")
        tid = _id("tw")
        self._d["twins"][tid] = {
            "twin_id": tid, "name": name,
            "model_description": model_description,
            "limitations": list(limitations),
            "label": "SIMULATED — simulation proof is not external "
                     "proof; twin results never satisfy real-world "
                     "evidence requirements",
            "at": _now()}
        self._persist()
        return dict(self._d["twins"][tid])

    def twin_result_evidence(self, tid, description):
        t = self._d["twins"].get(tid)
        if not t:
            raise InventionError("unknown twin")
        ev = self.k.world.add_evidence(
            "RUNTIME_EVIDENCE", f"twin:{tid}",
            description=f"[SIMULATED twin result] {description}",
            limitation="SIMULATION — not external/real-world proof")
        return ev

    # ---------------- adversarial science lab ----------------
    def adversarial_review(self, experiment_id):
        """Attack the measurement/design, not the conclusion's appeal."""
        e = self.exp._e(experiment_id)
        findings = []
        if not e["controls"]:
            findings.append("NO_CONTROLS: causal language must be "
                            "avoided")
        if "single-run" in e["sample_plan"]:
            findings.append("SINGLE_RUN: no statistical claims; "
                            "replication required")
        ms = [m for m in self.ml._d["measurements"].values()
              if m["experiment_id"] == experiment_id]
        if not ms:
            findings.append("NO_RAW_MEASUREMENTS: conclusions would "
                            "float free of data")
        for m in ms:
            if m["integrity"] == "UNVERIFIED":
                findings.append(f"UNVERIFIED_MEASUREMENT:"
                                f"{m['measurement_id']}")
        rs = self.rep.replication_status(experiment_id)
        if not rs["replicated"]:
            findings.append("NOT_REPLICATED: one run is not replication")
        return {"experiment_id": experiment_id, "findings": findings,
                "verdict": "OBJECTIONS" if findings else "CLEAN",
                "note": "adversarial science attacks measurements and "
                        "design; it carries no authority"}

    # ---------------- reproducibility lab ----------------
    def repro_package(self, experiment_id):
        e = self.exp._e(experiment_id)
        ms = [m["measurement_id"] for m in
              self.ml._d["measurements"].values()
              if m["experiment_id"] == experiment_id]
        missing = []
        if not e["procedure"]:
            missing.append("procedure")
        if not e["inputs"]:
            missing.append("inputs")
        return {"experiment_id": experiment_id,
                "protocol_hash": e["pre_registration_hash"],
                "environment": e["environment"],
                "procedure": e["procedure"], "inputs": e["inputs"],
                "randomization_plan": e["randomization_plan"],
                "measurement_ids": ms,
                "complete": not missing,
                "missing": missing,
                "note": "reproducibility package: everything needed to "
                        "rerun; incomplete packages are labeled, not "
                        "hidden"}

    # ---------------- negative results vault ----------------
    def vault_negative(self, pid, description, evidence_id,
                       lesson_hint=None):
        p = self.disc._p(pid)
        self.k.world.evidence(evidence_id)
        nid = _id("ng")
        rec = {"negative_id": nid, "program_id": pid,
               "description": description, "evidence_id": evidence_id,
               "lesson_hint": lesson_hint,
               "value_note": "NEGATIVE RESULT > FAKE POSITIVE — this is "
                             "information, permanently retained",
               "at": _now()}
        self._d["negative_results"][nid] = rec
        p["negative_results"].append(nid)
        self.disc._persist()
        self._persist()
        self.k.audit.append({"event": "NEGATIVE_RESULT_VAULTED",
                             "id": nid})
        return dict(rec)

    def delete_negative(self, *_a, **_k):
        raise DiscoveryAuthorityError(
            "hiding negative results is forbidden — the vault is "
            "append-only")

    # ---------------- serendipity lab ----------------
    def serendipity(self, observation, context, evidence_id=None):
        sid = _id("sr")
        if evidence_id:
            self.k.world.evidence(evidence_id)
        rec = {"serendipity_id": sid, "observation": observation,
               "context": context, "evidence_id": evidence_id,
               "status": "LOGGED",
               "note": "unexpected observation logged for anomaly "
                       "triage — not a discovery", "at": _now()}
        self._d["serendipity"][sid] = rec
        self._persist()
        return dict(rec)

    # ---------------- technology radar ----------------
    def radar_entry(self, name, ring, rationale, evidence_id=None):
        if ring not in ("OBSERVE", "ASSESS", "TRIAL_LOCAL", "RECOMMEND"):
            raise InventionError("radar rings: OBSERVE/ASSESS/"
                                 "TRIAL_LOCAL/RECOMMEND")
        if ring == "RECOMMEND" and not evidence_id:
            raise InventionError("RECOMMEND ring requires evidence")
        if evidence_id:
            self.k.world.evidence(evidence_id)
        self._d["radar"][name] = {
            "name": name, "ring": ring, "rationale": rationale,
            "evidence_id": evidence_id,
            "note": "radar informs; adoption of material technology "
                    "requires founder decision", "at": _now()}
        self._persist()
        return dict(self._d["radar"][name])

    # ---------------- robustness + recommendation gate ----------------
    def robustness_test(self, iid, experiment_id):
        inv = self._i(iid)
        e = self.exp._e(experiment_id)
        if e["experiment_type"] not in ("ROBUSTNESS_TEST", "STRESS_TEST",
                                        "FAULT_INJECTION"):
            raise InventionError("robustness requires a robustness/"
                                 "stress/fault experiment")
        if e["status"] != "CONCLUDED":
            raise InventionError("robustness experiment must conclude")
        inv["robustness"] = {"experiment_id": experiment_id,
                             "outcome": e["outcome"]["outcome"]}
        inv["status"] = "ROBUSTNESS_TESTED"
        self._persist()
        return dict(inv)

    def recommend_to_ebrahim(self, iid):
        """The ceiling of Captain's authority over an invention: a
        recommendation. Requires baseline win, holdout, robustness and
        replication — and even then it is NOT approval, NOT deployment."""
        inv = self._i(iid)
        problems = []
        if not inv["baseline_id"]:
            problems.append("no explicit baseline")
        wins = [ev for ev in inv["evaluations"]
                if ev["outcome"] == "SUCCESS_CRITERIA_MET"]
        if not wins:
            problems.append("never beat the baseline")
        oc = self.overfit_check(iid)
        if oc["overfit_risk"] in ("UNTESTED", "DETECTED"):
            problems.append(f"overfit risk {oc['overfit_risk']}")
        if not inv["robustness"] or \
                inv["robustness"]["outcome"] != "SUCCESS_CRITERIA_MET":
            problems.append("robustness untested or failed")
        replicated = any(
            self.rep.replication_status(ev["experiment_id"])["replicated"]
            for ev in wins)
        if not replicated:
            problems.append("winning result never replicated")
        if problems:
            raise InventionError(
                f"recommendation refused — conservative claims law: "
                f"{problems}")
        inv["status"] = "RECOMMENDED_TO_EBRAHIM"
        inv["recommendation_note"] = (
            "CAPTAIN RECOMMENDATION != EBRAHIM APPROVAL; "
            "INVENTION != DEPLOYMENT — this record grants nothing")
        self._persist()
        self.k.audit.append({"event": "INVENTION_RECOMMENDED",
                             "id": iid})
        return dict(inv)


class ResearchPortfolio:
    """Lab 16: stop/continue/next intelligence across programs."""

    def __init__(self, kernel, discovery, invlab):
        self.k = kernel
        self.disc = discovery
        self.inv = invlab

    def report(self):
        programs = []
        stop_candidates = []
        for p in self.disc._d["programs"].values():
            entry = {"program_id": p["program_id"], "title": p["title"],
                     "status": p["status"],
                     "questions": len(p["research_questions"]),
                     "experiments": len(p["experiments"]),
                     "negative_results": len(p["negative_results"]),
                     "candidate_inventions":
                         len(p["candidate_inventions"])}
            programs.append(entry)
            if p["status"] == "ACTIVE" and \
                    len(p["negative_results"]) >= 3 and \
                    not p["candidate_discoveries"] and \
                    not p["candidate_inventions"]:
                stop_candidates.append(
                    {"program_id": p["program_id"],
                     "reason": "repeated negative results with no "
                               "candidates — consider stopping; the "
                               "negatives remain valuable information"})
        recommended = [i["invention_id"] for i in
                       self.inv._d["inventions"].values()
                       if i["status"] == "RECOMMENDED_TO_EBRAHIM"]
        return {"programs": programs,
                "stop_candidates": stop_candidates,
                "inventions_recommended_to_ebrahim": recommended,
                "experimental_note": "everything above remains "
                                     "experimental until Ebrahim decides "
                                     "otherwise",
                "derived_from": "persisted discovery/invention state"}
