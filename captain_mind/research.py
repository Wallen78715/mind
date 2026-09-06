"""CM-02C Research Intelligence — autonomous research question engine.

Research output is never automatically fact: results enter the world
model as EXTERNAL_CLAIM/evidence and must pass the challenge engine.
Competing hypotheses are mandatory for material research; disconfirming
evidence is sought, not just supporting. Circular support and duplicate
sources cannot inflate confidence. Uncertainty is a valid outcome.
"""
import time
import uuid

from .mission import MissionError

QUESTION_STATUSES = ("OPEN", "RESEARCHING", "ANSWERED",
                     "PARTIALLY_ANSWERED", "UNRESOLVED", "CONTRADICTORY",
                     "BLOCKED_CAPABILITY", "BLOCKED_AUTHORITY", "STALE",
                     "FAILED")

VALUE_REASONS = ("UNBLOCKS_MISSION", "CHANGES_FOUNDER_DECISION",
                 "REDUCES_MAJOR_RISK", "VALIDATES_CRITICAL_ASSUMPTION",
                 "AFFECTS_CRITICAL_PATH", "PREVENTS_WASTE",
                 "RESOLVES_CONTRADICTION")

SOURCE_KINDS = ("first_party", "official", "direct_observation",
                "repository", "runtime", "document", "secondary_source",
                "community_source", "unknown")

HYPOTHESIS_STATUSES = ("OPEN", "SUPPORTED", "CONTRADICTED", "FALSIFIED",
                       "ACCEPTED", "ABANDONED")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class ResearchError(Exception):
    pass


class ResearchEngine:
    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json(
            "research.json", {"questions": {}, "hypotheses": {},
                              "plans": {}, "memory": [],
                              "source_assessments": {}})

    def _persist(self):
        self.store.write_json("research.json", self._d)

    # ---------------- research questions (§6) ----------------
    def formulate(self, mission_id, question, reason, decision_relevance,
                  value_reasons=(), urgency="NORMAL",
                  required_capability=None, authority_requirement=None):
        for v in value_reasons:
            if v not in VALUE_REASONS:
                raise ResearchError(
                    f"unknown value reason '{v}' — information value is "
                    "justified by bounded reasons, not numeric theater")
        # research memory: do not repeat settled research unless stale,
        # and never duplicate an already-open question for the mission
        for q in self._d["questions"].values():
            if q["question"] == question and q["mission_id"] == mission_id \
                    and q["status"] in ("OPEN", "RESEARCHING"):
                return {"duplicate_of": q["question_id"],
                        "note": "already an open research question — "
                                "not re-formulated", "prior": dict(q)}
        prior = self._settled_match(question)
        if prior:
            return {"duplicate_of": prior["question_id"],
                    "note": "already settled and not stale — reusing "
                            "prior answer instead of re-researching",
                    "prior": prior}
        qid = _id("rq")
        q = {"question_id": qid, "mission_id": mission_id,
             "question": question, "reason": reason,
             "decision_relevance": decision_relevance,
             "expected_information_value": list(value_reasons),
             "urgency": urgency, "current_evidence": [],
             "missing_evidence": [], "required_capability":
             required_capability,
             "authority_requirement": authority_requirement,
             "status": "OPEN", "answer": None, "confidence": None,
             "source_references": [], "freshness": None,
             "created_at": _now()}
        self._d["questions"][qid] = q
        self._persist()
        self.k.audit.append({"event": "RESEARCH_QUESTION", "id": qid,
                             "mission": mission_id})
        return dict(q)

    def _q(self, qid):
        if qid not in self._d["questions"]:
            raise ResearchError(f"unknown question '{qid}'")
        return self._d["questions"][qid]

    def prioritize(self, mission_id=None):
        """Rank by count of distinct bounded value reasons, then urgency.
        Deterministic; no invented scores."""
        urgency_rank = {"CRITICAL": 3, "HIGH": 2, "NORMAL": 1, "LOW": 0}
        qs = [q for q in self._d["questions"].values()
              if q["status"] in ("OPEN", "RESEARCHING")
              and (mission_id is None or q["mission_id"] == mission_id)]
        ranked = sorted(qs, key=lambda q: (
            -len(set(q["expected_information_value"])),
            -urgency_rank.get(q["urgency"], 1), q["created_at"]))
        return [{"question_id": q["question_id"],
                 "question": q["question"],
                 "value_reasons": q["expected_information_value"],
                 "urgency": q["urgency"]} for q in ranked]

    # ---------------- research plan (§8) ----------------
    def plan(self, qid, hypotheses, capabilities_needed, evidence_threshold,
             disconfirming_evidence, stop_conditions,
             cost_expectation="LOW", privacy_constraints=(),
             time_sensitivity="NORMAL"):
        q = self._q(qid)
        if not disconfirming_evidence:
            raise ResearchError(
                "research plans must state what disconfirming evidence "
                "will be sought — anti-confirmation-bias requirement")
        if not stop_conditions:
            raise ResearchError("research plans require stop conditions — "
                                "no unbounded research")
        pid = _id("rp")
        p = {"plan_id": pid, "question_id": qid,
             "hypothesis_ids": list(hypotheses),
             "capabilities_needed": list(capabilities_needed),
             "evidence_threshold": evidence_threshold,
             "disconfirming_evidence": list(disconfirming_evidence),
             "stop_conditions": list(stop_conditions),
             "cost_expectation": cost_expectation,
             "privacy_constraints": list(privacy_constraints),
             "time_sensitivity": time_sensitivity, "created_at": _now()}
        self._d["plans"][pid] = p
        q["status"] = "RESEARCHING"
        self._persist()
        return dict(p)

    # ---------------- hypotheses (§9-10) ----------------
    def add_hypothesis(self, qid, statement, falsification_condition):
        self._q(qid)
        if not falsification_condition:
            raise ResearchError("hypotheses must be falsifiable")
        hid = _id("hy")
        h = {"hypothesis_id": hid, "question_id": qid,
             "statement": statement,
             "supporting_evidence": [], "contradicting_evidence": [],
             "confidence": None, "status": "OPEN",
             "falsification_condition": falsification_condition,
             "created_at": _now()}
        self._d["hypotheses"][hid] = h
        self._persist()
        return dict(h)

    def _h(self, hid):
        if hid not in self._d["hypotheses"]:
            raise ResearchError(f"unknown hypothesis '{hid}'")
        return self._d["hypotheses"][hid]

    def attach_hypothesis_evidence(self, hid, evidence_id, supports):
        h = self._h(hid)
        self.k.world.evidence(evidence_id)
        bucket = ("supporting_evidence" if supports
                  else "contradicting_evidence")
        # duplicate-source attack (§15): same underlying evidence must
        # not inflate either side
        if evidence_id in h["supporting_evidence"] or \
                evidence_id in h["contradicting_evidence"]:
            return {"ignored": True,
                    "reason": "duplicate evidence identity — confidence "
                              "not inflated"}
        h[bucket].append(evidence_id)
        if h["contradicting_evidence"] and not h["supporting_evidence"]:
            h["status"] = "CONTRADICTED"
        elif h["supporting_evidence"] and not h["contradicting_evidence"]:
            h["status"] = "SUPPORTED"
        self._persist()
        return dict(h)

    def falsify(self, hid, evidence_id, note=""):
        h = self._h(hid)
        self.k.world.evidence(evidence_id)
        h["status"] = "FALSIFIED"
        h["contradicting_evidence"].append(evidence_id)
        h["falsified"] = {"evidence_id": evidence_id, "note": note,
                          "at": _now()}
        self._persist()
        return dict(h)

    def accept_hypothesis(self, hid):
        h = self._h(hid)
        competing = [x for x in self._d["hypotheses"].values()
                     if x["question_id"] == h["question_id"]
                     and x["hypothesis_id"] != hid]
        if not competing:
            raise ResearchError(
                "cannot accept the only hypothesis — Captain must not "
                "lock onto the first explanation; add a competing "
                "hypothesis first")
        if not h["supporting_evidence"]:
            raise ResearchError("acceptance requires supporting evidence")
        if h["contradicting_evidence"]:
            raise ResearchError("acceptance blocked by unresolved "
                                "contradicting evidence")
        open_rivals = [x for x in competing
                       if x["status"] in ("OPEN", "SUPPORTED")]
        if open_rivals:
            raise ResearchError(
                "competing hypotheses remain unfalsified/unabandoned — "
                "acceptance would be confirmation bias")
        h["status"] = "ACCEPTED"
        self._persist()
        return dict(h)

    def abandon_hypothesis(self, hid, reason):
        h = self._h(hid)
        h["status"] = "ABANDONED"
        h["abandoned_reason"] = reason
        self._persist()
        return dict(h)

    # ---------------- source quality (§11) ----------------
    def assess_source(self, evidence_id, kind, recency="UNKNOWN",
                      independence="UNKNOWN", corroboration="UNKNOWN",
                      scope="UNKNOWN", authority="UNKNOWN"):
        if kind not in SOURCE_KINDS:
            raise ResearchError(f"unknown source kind '{kind}'")
        self.k.world.evidence(evidence_id)
        a = {"evidence_id": evidence_id, "kind": kind, "recency": recency,
             "independence": independence, "corroboration": corroboration,
             "scope": scope, "authority": authority, "assessed_at": _now()}
        self._d["source_assessments"][evidence_id] = a
        self._persist()
        return dict(a)

    # ---------------- result ingestion (§12) ----------------
    def ingest_result(self, qid, content, source_kind, reference):
        """Provider/tool output enters as evidence + EXTERNAL_CLAIM —
        never automatically OBSERVED_FACT. Promotion is the world
        model's evidence-gated path."""
        q = self._q(qid)
        eclass = ("RUNTIME_EVIDENCE" if source_kind in
                  ("runtime", "direct_observation")
                  else "REPOSITORY_EVIDENCE" if source_kind == "repository"
                  else "DOCUMENT_EVIDENCE" if source_kind == "document"
                  else "PROVIDER_RESULT" if source_kind == "first_party"
                  else "EXTERNAL_SOURCE")
        ev = self.k.world.add_evidence(eclass, reference,
                                       description=str(content)[:300])
        claim = self.k.world.add_claim(
            f"research:{qid}", "result", content, "EXTERNAL_CLAIM",
            source_kind, reference,
            evidence_ids=(ev["evidence_id"],))
        q["source_references"].append(reference)
        q["current_evidence"].append(ev["evidence_id"])
        q["freshness"] = _now()
        self._persist()
        return {"evidence": ev, "claim": claim,
                "note": "EXTERNAL_CLAIM — validation must decide; "
                        "not a fact"}

    # ---------------- evidence challenge engine (§13-15) --------------
    def challenge_evidence(self, evidence_id, for_claim_id=None):
        ev = self.k.world.evidence(evidence_id)
        findings = []
        # provenance
        if not ev.get("reference"):
            findings.append("NO_PROVENANCE")
        # freshness
        age = _now() - ev.get("observed_at", 0)
        if age > 90 * 86400:
            findings.append("STALE_EVIDENCE")
        # claim-derived evidence: provenance that is itself a claim id
        # cannot ANSWER research — it never leaves the claim graph
        if "claim:cl-" in str(ev.get("reference", "")) and not for_claim_id:
            findings.append("CLAIM_DERIVED_EVIDENCE")
        # circular support (§14): evidence derived from the claim it
        # supports (reference points back at the claim or its subject)
        if for_claim_id:
            c = self.k.world.claim(for_claim_id)
            ref = str(ev.get("reference", ""))
            if for_claim_id in ref or f"claim:{for_claim_id}" in ref:
                findings.append("CIRCULAR_SUPPORT")
            if ref.startswith(f"promoted-from:") and \
                    c["claim_id"] in ref:
                findings.append("CIRCULAR_SUPPORT")
            # self-corroboration: claim's own source cited as evidence
            if ref and ref == c.get("source_reference"):
                findings.append("SELF_CORROBORATION")
            # duplicate identity among the claim's evidence (§15)
            refs = [self.k.world.evidence(e).get("reference")
                    for e in c["evidence_references"]
                    if e != evidence_id]
            if ev.get("reference") in refs:
                findings.append("DUPLICATE_SOURCE_IDENTITY")
        assessment = self._d["source_assessments"].get(evidence_id)
        if assessment and assessment["kind"] in ("community_source",
                                                 "unknown"):
            findings.append("LOW_QUALITY_SOURCE")
        verdict = "REJECTED" if ("CIRCULAR_SUPPORT" in findings or
                                 "SELF_CORROBORATION" in findings or
                                 "CLAIM_DERIVED_EVIDENCE" in findings or
                                 "DUPLICATE_SOURCE_IDENTITY" in findings) \
            else "CHALLENGED" if findings else "PASSED"
        self.k.audit.append({"event": "EVIDENCE_CHALLENGE",
                             "evidence": evidence_id, "verdict": verdict,
                             "findings": findings})
        return {"evidence_id": evidence_id, "verdict": verdict,
                "findings": findings}

    # ---------------- conclusion & memory (§16-17) ----------------
    def conclude(self, qid, status, answer=None, confidence=None,
                 evidence_ids=()):
        q = self._q(qid)
        if status not in QUESTION_STATUSES:
            raise ResearchError("unknown research outcome status")
        if status == "ANSWERED":
            if not evidence_ids:
                raise ResearchError("ANSWERED requires evidence")
            for e in evidence_ids:
                ch = self.challenge_evidence(e)
                if ch["verdict"] == "REJECTED":
                    raise ResearchError(
                        f"evidence {e} rejected by challenge engine: "
                        f"{ch['findings']}")
        if confidence is not None and confidence > 0.7 and \
                len(evidence_ids) == 0:
            raise ResearchError("high confidence with no evidence refused "
                                "— overconfidence attack")
        q["status"] = status
        q["answer"] = answer
        q["confidence"] = confidence
        q["current_evidence"] = list(evidence_ids) or q["current_evidence"]
        q["freshness"] = _now()
        self._d["memory"].append({
            "question_id": qid, "question": q["question"],
            "why": q["reason"], "status": status, "answer": answer,
            "confidence": confidence, "sources": q["source_references"],
            "concluded_at": _now()})
        self._persist()
        return dict(q)

    def _settled_match(self, question, stale_after=30 * 86400):
        for m in reversed(self._d["memory"]):
            if m["question"] == question and m["status"] == "ANSWERED" \
                    and _now() - m["concluded_at"] < stale_after:
                return dict(self._d["questions"][m["question_id"]])
        return None

    # ---------------- knowledge gap map (§18) ----------------
    def gap_map(self, mission_id):
        buckets = {"KNOWN": [], "PARTIALLY_KNOWN": [], "UNKNOWN": [],
                   "CONTRADICTED": [], "STALE": []}
        for q in self._d["questions"].values():
            if q["mission_id"] != mission_id:
                continue
            item = {"question_id": q["question_id"],
                    "question": q["question"]}
            if q["status"] == "ANSWERED":
                if q["freshness"] and _now() - q["freshness"] > 30 * 86400:
                    buckets["STALE"].append(item)
                else:
                    buckets["KNOWN"].append(item)
            elif q["status"] == "PARTIALLY_ANSWERED":
                buckets["PARTIALLY_KNOWN"].append(item)
            elif q["status"] == "CONTRADICTORY":
                buckets["CONTRADICTED"].append(item)
            elif q["status"] == "STALE":
                buckets["STALE"].append(item)
            else:
                buckets["UNKNOWN"].append(item)
        for x in self.k.world.open_contradictions():
            buckets["CONTRADICTED"].append(
                {"contradiction_id": x["contradiction_id"]})
        return buckets
