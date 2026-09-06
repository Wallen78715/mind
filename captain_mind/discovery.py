"""CM-02D Discovery Engine — programs, questions, anomalies.

Research constitution (enforced where applicable, not documented only):
truth > success; negative result > fake positive; anomaly != discovery;
hypothesis != discovery; unknown is an acceptable result. Captain's
imagination may be aggressive; Captain's claims must be conservative;
Captain's authority remains bounded. Reuses canonical Captain Mind
storage/audit/world/authority — no duplicate persistence engines.
"""
import time
import uuid

PROGRAM_STATES = ("PROPOSED", "SCOPING", "ACTIVE", "PARTIALLY_BLOCKED",
                  "BLOCKED", "NEEDS_EBRAHIM", "VERIFYING", "CONCLUDED",
                  "SUSPENDED", "CANCELLED", "SUPERSEDED", "ARCHIVED")
PROGRAM_TRANSITIONS = {
    "PROPOSED": {"SCOPING", "CANCELLED"},
    "SCOPING": {"ACTIVE", "NEEDS_EBRAHIM", "CANCELLED"},
    "ACTIVE": {"PARTIALLY_BLOCKED", "BLOCKED", "NEEDS_EBRAHIM",
               "VERIFYING", "SUSPENDED", "CANCELLED", "SUPERSEDED"},
    "PARTIALLY_BLOCKED": {"ACTIVE", "BLOCKED", "NEEDS_EBRAHIM",
                          "SUSPENDED", "CANCELLED"},
    "BLOCKED": {"ACTIVE", "PARTIALLY_BLOCKED", "NEEDS_EBRAHIM",
                "SUSPENDED", "CANCELLED"},
    "NEEDS_EBRAHIM": {"SCOPING", "ACTIVE", "SUSPENDED", "CANCELLED"},
    "VERIFYING": {"ACTIVE", "CONCLUDED"},
    "CONCLUDED": {"ARCHIVED"},
    "SUSPENDED": {"ACTIVE", "CANCELLED", "ARCHIVED"},
    "CANCELLED": {"ARCHIVED"}, "SUPERSEDED": {"ARCHIVED"},
    "ARCHIVED": set(),
}

QUESTION_TYPES = ("DESCRIPTIVE", "COMPARATIVE", "MECHANISTIC", "CAUSAL",
                  "PREDICTIVE", "OPTIMIZATION", "ARCHITECTURAL",
                  "ALGORITHMIC", "EXPERIMENTAL", "NOVELTY", "ROBUSTNESS",
                  "FAILURE_ANALYSIS")

ANOMALY_SOURCES = ("UNEXPECTED_MEASUREMENT", "PREDICTION_ERROR",
                   "CONTRADICTION", "FAILED_ASSUMPTION",
                   "CAPABILITY_FAILURE", "MISSION_FAILURE", "OUTLIER",
                   "REPEATED_PATTERN", "NEGATIVE_RESULT",
                   "UNEXPECTED_SUCCESSFUL_COMBINATION",
                   "CROSS_DOMAIN_PATTERN")

NOISE_CAUSES = ("MEASUREMENT_ERROR", "RANDOM_VARIATION", "CORRUPT_DATA",
                "STALE_DATA", "SELECTION_EFFECT",
                "ENVIRONMENT_DIFFERENCE", "IMPLEMENTATION_DEFECT",
                "CONFOUNDING", "REAL_PHENOMENON")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class DiscoveryError(Exception):
    pass


class DiscoveryAuthorityError(DiscoveryError):
    pass


class DiscoveryEngine:
    """Labs 01+02 front door plus RESEARCH_PROGRAM spine (§5-13)."""

    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json(
            "discovery.json", {"programs": {}, "questions": {},
                               "anomalies": {}})

    def _persist(self):
        self.store.write_json("discovery.json", self._d)

    # ---------------- research programs (§6-7) ----------------
    def create_program(self, title, problem_statement, research_objective,
                       origin, scope="GLOBAL", mission_links=(),
                       constraints=(), ethical_constraints=(),
                       trust_domain="CAPTAIN_MIND",
                       budget_constraints="UNKNOWN"):
        if trust_domain != "CAPTAIN_MIND":
            raise DiscoveryAuthorityError(
                "research programs run inside the CAPTAIN_MIND trust "
                "domain only — no Hollywood Zero or child-data research "
                "domains")
        low = (title + " " + problem_statement + " " +
               research_objective).lower()
        if "child data" in low or "child-data" in low:
            raise DiscoveryAuthorityError(
                "child-data research engines are forbidden by directive")
        pid = _id("rpg")
        self._d["programs"][pid] = {
            "program_id": pid, "title": title, "origin": origin,
            "mission_links": list(mission_links),
            "problem_statement": problem_statement,
            "research_objective": research_objective, "scope": scope,
            "status": "PROPOSED", "created_at": _now(),
            "updated_at": _now(),
            "authority_context": "CAPTAIN_BOUNDED",
            "constraints": list(constraints),
            "ethical_constraints": list(ethical_constraints) or
            ["no child data", "no HZ crossing", "no auto-deployment"],
            "trust_domain": trust_domain,
            "knowledge_gaps": [], "research_questions": [],
            "hypotheses": [], "experiments": [], "replications": [],
            "findings": [], "negative_results": [],
            "candidate_discoveries": [], "candidate_inventions": [],
            "risks": [], "budget_constraints": budget_constraints,
            "capability_requirements": [], "evidence": [],
            "decisions": [], "founder_actions": [],
            "history": [{"at": _now(), "state": "PROPOSED",
                         "reason": "created"}],
            "audit_reference": "audit.jsonl"}
        self._persist()
        self.k.audit.append({"event": "RESEARCH_PROGRAM_CREATED",
                             "id": pid, "title": title})
        return dict(self._d["programs"][pid])

    def _p(self, pid):
        if pid not in self._d["programs"]:
            raise DiscoveryError(f"unknown program '{pid}'")
        return self._d["programs"][pid]

    def program(self, pid):
        return dict(self._p(pid))

    def transition_program(self, pid, new_state, reason):
        p = self._p(pid)
        if new_state not in PROGRAM_STATES:
            raise DiscoveryError(f"unknown program state '{new_state}'")
        if not reason or not reason.strip():
            raise DiscoveryError("program transitions require a reason")
        if new_state not in PROGRAM_TRANSITIONS[p["status"]]:
            raise DiscoveryError(
                f"illegal program transition {p['status']} -> {new_state}")
        p["status"] = new_state
        p["updated_at"] = _now()
        p["history"].append({"at": _now(), "state": new_state,
                             "reason": reason})
        self._persist()
        return dict(p)

    # ---------------- research questions (§8-9) ----------------
    def add_question(self, pid, question, qtype, decision_relevance,
                     expected_cost="LOW", falsifiable=None,
                     specific=True, answerable=True):
        p = self._p(pid)
        if qtype not in QUESTION_TYPES:
            raise DiscoveryError(f"unknown question type '{qtype}'")
        quality = self.evaluate_question(
            question, qtype, decision_relevance, expected_cost,
            falsifiable, specific, answerable)
        if not quality["acceptable"]:
            raise DiscoveryError(
                f"question rejected as meaningless/unworkable: "
                f"{quality['rejections']}")
        qid = _id("dq")
        q = {"question_id": qid, "program_id": pid, "question": question,
             "type": qtype, "decision_relevance": decision_relevance,
             "expected_cost": expected_cost,
             "quality": quality, "status": "OPEN", "created_at": _now()}
        self._d["questions"][qid] = q
        p["research_questions"].append(qid)
        self._persist()
        return dict(q)

    def evaluate_question(self, question, qtype, decision_relevance,
                          expected_cost, falsifiable, specific,
                          answerable):
        rejections = []
        if not question or len(question.strip()) < 8:
            rejections.append("not specific")
        if not specific:
            rejections.append("declared unspecific")
        if not answerable:
            rejections.append("not answerable with any known method")
        if not decision_relevance:
            rejections.append("no decision relevance — not worth cost")
        if expected_cost == "HIGH" and not decision_relevance:
            rejections.append("high cost without decision relevance")
        if qtype in ("CAUSAL", "EXPERIMENTAL", "PREDICTIVE") and \
                falsifiable is False:
            rejections.append(f"{qtype} question must be falsifiable")
        return {"acceptable": not rejections, "rejections": rejections,
                "falsifiable": falsifiable, "assessed_at": _now()}

    # ---------------- Discovery Lab anomalies (§10-13) ----------------
    def record_anomaly(self, observation, expected_state, observed_state,
                       source, evidence_ids=(), measurement_context="",
                       scope="GLOBAL", severity="UNKNOWN"):
        if source not in ANOMALY_SOURCES:
            raise DiscoveryError(f"unknown anomaly source '{source}'")
        if expected_state == observed_state:
            raise DiscoveryError("no difference between expected and "
                                 "observed — not an anomaly")
        for e in evidence_ids:
            self.k.world.evidence(e)
        aid = _id("an")
        a = {"anomaly_id": aid, "observation": observation,
             "expected_state": expected_state,
             "observed_state": observed_state,
             "difference": {"expected": expected_state,
                            "observed": observed_state},
             "source": source, "evidence": list(evidence_ids),
             "measurement_context": measurement_context, "scope": scope,
             "severity": severity,
             "novelty_status": "UNASSESSED",
             "possible_explanations": [],
             "noise_assessment": None,
             "research_value": "UNASSESSED",
             "status": "OBSERVED",   # never born a DISCOVERY (§12)
             "created_at": _now()}
        self._d["anomalies"][aid] = a
        self._persist()
        self.k.audit.append({"event": "ANOMALY_RECORDED", "id": aid,
                             "source": source})
        return dict(a)

    def _a(self, aid):
        if aid not in self._d["anomalies"]:
            raise DiscoveryError(f"unknown anomaly '{aid}'")
        return self._d["anomalies"][aid]

    def assess_noise(self, aid, cause_assessments):
        """§13: every plausible mundane cause must be assessed before an
        anomaly can be treated as a possible real phenomenon."""
        a = self._a(aid)
        for cause, verdict in cause_assessments.items():
            if cause not in NOISE_CAUSES:
                raise DiscoveryError(f"unknown noise cause '{cause}'")
            if verdict not in ("RULED_OUT", "PLAUSIBLE", "CONFIRMED",
                               "UNASSESSED"):
                raise DiscoveryError("verdicts: RULED_OUT/PLAUSIBLE/"
                                     "CONFIRMED/UNASSESSED")
        a["noise_assessment"] = {"assessments": dict(cause_assessments),
                                 "at": _now()}
        mundane = {c: v for c, v in cause_assessments.items()
                   if c != "REAL_PHENOMENON"}
        confirmed_mundane = [c for c, v in mundane.items()
                             if v == "CONFIRMED"]
        if confirmed_mundane:
            a["status"] = "EXPLAINED_AS_NOISE"
            a["research_value"] = "LOW"
        elif any(v in ("PLAUSIBLE", "UNASSESSED")
                 for v in mundane.values()):
            a["status"] = "UNDER_ASSESSMENT"
        else:
            a["status"] = "CANDIDATE_PHENOMENON"
        self._persist()
        return dict(a)

    def promote_to_candidate_phenomenon(self, aid, pid):
        """§12 hard test: an anomaly is not a discovery. Promotion to
        candidate phenomenon requires all mundane causes RULED_OUT, and
        even then the result is a CANDIDATE for hypotheses — never a
        confirmed discovery."""
        a = self._a(aid)
        na = a.get("noise_assessment")
        if not na:
            raise DiscoveryError(
                "anomaly != discovery: signal-vs-noise assessment "
                "required before any promotion")
        mundane = {c: v for c, v in na["assessments"].items()
                   if c != "REAL_PHENOMENON"}
        not_ruled_out = [c for c, v in mundane.items()
                         if v != "RULED_OUT"]
        if not_ruled_out:
            raise DiscoveryError(
                f"anomaly != discovery: mundane causes not ruled out: "
                f"{not_ruled_out}")
        p = self._p(pid)
        a["status"] = "CANDIDATE_PHENOMENON"
        a["research_value"] = "ASSESSED"
        p["candidate_discoveries"].append(
            {"anomaly_id": aid, "label": "CANDIDATE_PHENOMENON — a "
             "candidate for hypothesis formation, NOT a confirmed "
             "discovery", "at": _now()})
        self._persist()
        return dict(a)
