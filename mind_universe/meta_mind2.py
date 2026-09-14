"""META-MIND, PACKAGE 2 — §5.11-§5.20.

DERIVED (MIND/<uid>/meta_*.json). Reads Layer I stores and MM1; writes none
of them. Second-order intelligence: how healthy, focused, honest and bounded
Layer I's reasoning is.

  5.11 Mind Health Scorecard     structured dimensions; no single vanity score
  5.12 Decision-Quality Monitor  rework caused, materiality of unknowns,
                                 acquisition cost vs value
  5.13 Attention Compressor      thousands of signals -> the few Founder
                                 decisions that need attention
  5.14 Model Council Router      RULE / GRAPH / SOLVER / RETRIEVAL / LIGHT_MODEL /
                                 STRONG_MODEL by task, uncertainty and authority
                                 risk; authority-affecting tasks never route to a
                                 model alone
  5.15 Capability-Aware          recommendations naming a capability the registry
                                 says is unavailable/unconnected are refused
  5.16 Counterfactual QA         a branch changed only intended variables, left
                                 unrelated canon alone, stayed isolated
  5.17 Causal Skeptic            inferred causality without evidence -> HYPOTHESIS
  5.18 Hidden-Assumption Miner   unstated assumptions in plans / prompts / outputs
  5.19 Ambiguity Detector        "ready", "approved", "final", "available",
                                 "safe", "done", "the order" -> typed meanings
  5.20 Confidence Budget         confidence degrades with unsupported hops
"""
import re
import time
import uuid

from .ownership import GovernedStore, validate_universe_id

ROUTES = ("DETERMINISTIC_RULE", "GRAPH_QUERY", "SOLVER", "RETRIEVAL", "LIGHTWEIGHT_MODEL", "STRONGER_MODEL", "HUMAN_AUTHORITY")
TASK_TYPES = ("LOOKUP", "GRAPH", "CONSTRAINT", "SUMMARY", "JUDGMENT", "AUTHORITY", "CREATIVE")
AMBIGUOUS_TERMS = {
    "ready": ("SCRIPT_READY", "SET_READY", "CAST_READY", "PICTURE_READY", "DELIVERY_READY"),
    "approved": ("FOUNDER_APPROVED", "REVIEW_APPROVED", "RIGHTS_APPROVED", "BUDGET_APPROVED"),
    "final": ("FINAL_DRAFT", "FINAL_CUT", "FINAL_MIX", "FINAL_DELIVERY"),
    "available": ("MATERIAL_AVAILABLE", "LOCATION_AVAILABLE", "CAST_AVAILABLE", "CAPABILITY_AVAILABLE"),
    "safe": ("PHYSICALLY_SAFE", "RIGHTS_SAFE", "SPOILER_SAFE", "DATA_SAFE"),
    "done": ("TASK_DONE", "SCENE_SHOT", "SCENE_CUT", "DECISION_DECIDED"),
    "the order": ("STORY_ORDER", "SCREEN_ORDER", "SHOOTING_ORDER", "PURCHASE_ORDER"),
    "locked": ("PICTURE_LOCKED", "SCHEDULE_LOCKED", "CANON_LOCKED"),
}
ASSUMPTION_MARKERS = ("obviously", "of course", "clearly", "everyone knows", "as always", "will be", "should be fine",
                      "no problem", "assume", "assuming", "presumably", "naturally", "just")
UNAVAILABLE_STATES = ("NOT BUILT", "NOT CONNECTED", "BLOCKED EXTERNAL", "FAILED", "UNKNOWN")


class MetaMind2Error(Exception):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class MetaMind2:
    FILES = {"quality": "meta_decision_quality.json", "routes": "meta_routes.json"}

    def __init__(self, runtime_root, universe, meta1, production=None, decision=None, capability_reader=None, audit=None):
        self.universe = universe
        self.meta1 = meta1
        self.production = production
        self.decision = decision
        self.capability_reader = capability_reader
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
        self.store = GovernedStore(runtime_root, "MIND", self.universe_id, audit)

    def _load(self, k):
        return self.store.read_json(self.FILES[k], {})

    def _save(self, k, d):
        self.store.write_json(self.FILES[k], d)

    def _refuse(self, event, **kw):
        if self.audit is not None:
            self.audit.append({"event": event, "universe_id": self.universe_id, **kw})
        raise MetaMind2Error("%s: %s" % (event, kw))

    # -- 5.11 mind health scorecard ------------------------------------------------------
    def scorecard(self, test_counts=None):
        """Structured dimensions read from MM1 and Layer I. `single_score` is None by design."""
        audit = self.meta1.epistemic_audit()
        kinds = {}
        for f in audit["findings"]:
            kinds[f["kind"]] = kinds.get(f["kind"], 0) + 1
        # provenance coverage is about KNOWLEDGE records: Layer II's own meta_* bookkeeping (audits, lineage,
        # dissent, predictions...) is swept for forbidden classes by the auditor (Wave BB) but is not knowledge
        knowledge = [(fn, rid, r) for fn, rid, r in self.meta1._iter_records() if not fn.startswith("meta_")]
        records = len(knowledge)
        with_prov = sum(1 for _fn, _rid, r in self.meta1._iter_records() if isinstance(r.get("provenance"), dict))
        structural = sum(1 for _fn, _rid, r in knowledge if "provenance" not in r)  # index records (graph nodes)
        conclusions = records - structural
        unknown_kept = sum(1 for _fn, _rid, r in self.meta1._iter_records() if r.get("truth") == "UNKNOWN")
        div = self.meta1.evidence_diversity()
        stale = self.meta1.stale_records()["count"]
        dissent = list(self.meta1._load("dissent").values())
        preserved = sum(1 for d in dissent if d.get("strongest_dissent") is not None or not d.get("dissent"))
        calib = self.meta1.calibration()
        contradictions = len(self.universe._load("facts")) and sum(1 for f in self.universe._load("facts").values() if f["truth"] == "CONFLICTED")
        derived_findings = self.store.read_json("contradictions.json", {})
        return {
            "single_score": None,
            "dimensions": {
                "provenance_coverage": {"records": records, "conclusions": conclusions, "structural_records": structural,
                                        "with_provenance": with_prov,
                                        "ratio": round(with_prov / conclusions, 2) if conclusions else None},
                "stale_state_count": stale,
                "unknown_preservation": {"records_marked_unknown": unknown_kept,
                                         "unknown_promoted": kinds.get("DERIVED_RECORD_CLAIMS_FACT", 0) + kinds.get("DERIVED_RECORD_CLAIMS_CANON", 0)},
                "contradiction_backlog": {"conflicted_facts": int(contradictions or 0), "unrepaired_findings": len(derived_findings)},
                "circularity": {"lineages_checked": len(self.meta1._load("lineage")),
                                "circular": sum(1 for lid in self.meta1._load("lineage") if self.meta1.circularity(lid)["circular"])},
                "calibration": {"flags": calib["flags"], "resolved_predictions": calib["resolved_predictions"]},
                "source_diversity": {"independent_families": div["independent_families"],
                                     "single_source_corroboration": div["single_source_corroboration"]},
                "dissent_preservation": {"syntheses": len(dissent), "dissent_preserved": preserved, "majority_promotions": sum(1 for d in dissent if d.get("promoted"))},
                "test_coverage": test_counts or {"truth": "UNKNOWN", "note": "supply battery/mutant counts from the gate evidence"},
                "audit_findings": kinds,
            },
            "truth": "DERIVED_VIEW",
            "note": "structured health; a single number would hide which dimension is failing",
        }

    # -- 5.12 decision-quality monitor ---------------------------------------------------
    def record_recommendation(self, decision_id, recommendation, evidence_ids, acquisition_cost=None):
        if self.production is None or decision_id not in self.production._load("decisions"):
            raise MetaMind2Error("unknown decision %s" % decision_id)
        if not evidence_ids:
            raise MetaMind2Error("a recommendation needs evidence")
        q = self._load("quality")
        rid = _id("rec")
        q[rid] = {"rec_id": rid, "decision_id": decision_id, "recommendation": recommendation, "evidence_ids": list(evidence_ids),
                  "acquisition_cost": acquisition_cost, "rework": None, "unknowns_material": None, "truth": "PROPOSAL", "at": _now()}
        self._save("quality", q)
        return dict(q[rid])

    def record_outcome(self, rec_id, avoidable_rework, unknowns_were_material, evidence_id, value_realised=None):
        q = self._load("quality")
        if rec_id not in q:
            raise MetaMind2Error("unknown recommendation %s" % rec_id)
        if not evidence_id:
            raise MetaMind2Error("an outcome needs evidence")
        q[rec_id].update({"rework": bool(avoidable_rework), "unknowns_material": bool(unknowns_were_material),
                          "value_realised": value_realised, "outcome_evidence": [evidence_id], "truth": "OBSERVATION"})
        self._save("quality", q)
        return dict(q[rec_id])

    def decision_quality(self):
        rows = [r for r in self._load("quality").values() if r["rework"] is not None]
        n = len(rows)
        costed = [r for r in rows if r.get("acquisition_cost") is not None and r.get("value_realised") is not None]
        return {"recommendations_with_outcomes": n,
                "avoidable_rework": sum(1 for r in rows if r["rework"]),
                "unknowns_were_material": sum(1 for r in rows if r["unknowns_material"]),
                "acquisition_worth_it": sum(1 for r in costed if r["value_realised"] >= r["acquisition_cost"]),
                "acquisition_not_worth_it": sum(1 for r in costed if r["value_realised"] < r["acquisition_cost"]),
                "truth": "DERIVED_VIEW" if n else "UNKNOWN"}

    # -- 5.13 attention compressor ------------------------------------------------------------
    def attention(self, now=None, limit=5):
        """From every derived signal to the smallest set of Founder decisions: open
        decisions (overdue first, irreversible first), material unknowns, blockers."""
        items = []
        if self.production is not None:
            rep = self.production.decisions_report(now=now)
            for d in rep["decisions"]:
                if d["state"] in ("OPEN",):
                    weight = (2 if d.get("overdue") else 0) + (1 if d["reversibility"] == "IRREVERSIBLE" else 0)
                    items.append({"kind": "DECISION", "ref": d["decision_id"], "title": d["title"], "weight": weight,
                                  "why": "open decision%s%s" % (", overdue" if d.get("overdue") else "", ", irreversible" if d["reversibility"] == "IRREVERSIBLE" else "")})
            for f in self.production.impossible()["contradiction_sets"]:
                items.append({"kind": "IMPOSSIBLE", "ref": f["minimal_set"], "title": "hard requirements contradict on %s/%s" % (f["subject"], f["predicate"]),
                              "weight": 4, "why": "formal contradiction; only the Founder can drop a requirement"})
        if self.decision is not None:
            for u in self.decision.value_of_information()["unknowns"]:
                if u["class"] == "MATERIAL":
                    items.append({"kind": "UNKNOWN", "ref": u["unknown_id"], "title": u["question"], "weight": 1,
                                  "why": "material to %d open decision(s)" % len(u["open_decisions"])})
        for c in self.meta1._load("critics").values():
            if c["severity"] == "BLOCKER":
                items.append({"kind": "BLOCKER", "ref": c["critique_id"], "title": c["finding"], "weight": 2, "why": "critic blocker (%s)" % c["critic"]})
        items.sort(key=lambda i: (-i["weight"], i["kind"], str(i["ref"])))
        return {"total_signals": len(items), "for_founder": items[:limit], "suppressed": max(0, len(items) - limit),
                "truth": "DERIVED_VIEW", "note": "more intelligence must reduce Founder noise; suppressed items remain queryable"}

    # -- 5.14 model council router --------------------------------------------------------------
    def route(self, task_type, uncertainty="LOW", authority_risk=False, cost_sensitive=True, latency_sensitive=False):
        if task_type not in TASK_TYPES:
            raise MetaMind2Error("unknown task type %r" % (task_type,))
        if uncertainty not in ("LOW", "MEDIUM", "HIGH"):
            raise MetaMind2Error("uncertainty must be LOW/MEDIUM/HIGH")
        if task_type == "AUTHORITY" or authority_risk:
            chosen, why = "HUMAN_AUTHORITY", "authority-affecting: a model never decides"
        elif task_type == "LOOKUP":
            chosen, why = "RETRIEVAL", "deterministic lookup"
        elif task_type == "GRAPH":
            chosen, why = "GRAPH_QUERY", "structural question over recorded edges"
        elif task_type == "CONSTRAINT":
            chosen, why = "SOLVER", "formal domain"
        elif task_type == "SUMMARY":
            chosen, why = ("LIGHTWEIGHT_MODEL" if uncertainty != "HIGH" else "STRONGER_MODEL"), "summary; escalate on uncertainty"
        elif task_type == "JUDGMENT":
            chosen, why = ("STRONGER_MODEL" if uncertainty != "LOW" or not cost_sensitive else "LIGHTWEIGHT_MODEL"), "judgment; escalate on uncertainty"
        else:  # CREATIVE
            chosen, why = ("LIGHTWEIGHT_MODEL" if latency_sensitive else "STRONGER_MODEL"), "creative; latency trades depth"
        rs = self._load("routes")
        rid = _id("rte")
        rs[rid] = {"route_id": rid, "task_type": task_type, "uncertainty": uncertainty, "authority_risk": bool(authority_risk),
                   "chosen": chosen, "why": why, "truth": "OBSERVATION", "at": _now()}
        self._save("routes", rs)
        return {"route_id": rid, "chosen": chosen, "why": why, "truth": "OBSERVATION",
                "output_truth_ceiling": "PROPOSAL" if chosen.endswith("MODEL") else ("OBSERVATION" if chosen != "HUMAN_AUTHORITY" else "FOUNDER")}

    # -- 5.15 capability-aware reasoning --------------------------------------------------------
    def check_recommendation(self, text, capabilities):
        """A recommendation that depends on capabilities the registry says are
        unavailable is refused with the capability truth quoted."""
        if self.capability_reader is None:
            self._refuse("CAPABILITY_TRUTH_UNAVAILABLE", reason="no capability reader; cannot recommend execution")
        blocked = []
        for c in capabilities:
            t = self.capability_reader.truth(c)
            if t["state"] in UNAVAILABLE_STATES:
                blocked.append({"capability": c, "state": t["state"], "source": t["source"]})
        if blocked:
            self._refuse("RECOMMENDATION_ON_UNAVAILABLE_CAPABILITY", blocked=blocked, text=text[:80])
        return {"text": text, "capabilities": capabilities, "allowed": True, "truth": "PROPOSAL",
                "note": "capability truth read from the registry at check time; it can change"}

    # -- 5.16 counterfactual quality auditor -----------------------------------------------------
    def counterfactual_quality(self, branch_id, intended_subjects=()):
        brs = self.universe._load("branches")
        b = brs.get(branch_id)
        if b is None:
            raise MetaMind2Error("unknown branch %s" % branch_id)
        facts = self.universe._load("facts")
        on_branch = [f for f in facts.values() if f["branch"] == branch_id]
        unintended = [f["item_id"] for f in on_branch if intended_subjects and f["claim"]["subject"] not in intended_subjects]
        merged_into_main = b.get("merged") and b["kind"] in ("COUNTERFACTUAL", "EXPERIMENTAL")
        main_touched = [f["item_id"] for f in facts.values() if f["branch"] == "main" and f["provenance"].get("derivation", "").startswith("merged_from:" + branch_id)]
        ok = not unintended and not merged_into_main and not main_touched and b["status"] in ("ACTIVE", "MERGED")
        return {"branch_id": branch_id, "kind": b["kind"], "changed_facts": [f["item_id"] for f in on_branch],
                "unintended_changes": unintended, "isolation_kept": not merged_into_main and not main_touched,
                "verdict": "OK" if ok else "FINDINGS", "truth": "DERIVED_VIEW"}

    # -- 5.17 causal skeptic ---------------------------------------------------------------------------
    def causal_skeptic(self, causality):
        """Every causal link without evidence or with strength UNKNOWN/POSSIBLE is
        challenged: reported as HYPOTHESIS-grade with what would be needed."""
        rows = []
        for l in causality._load("links").values():
            weak = not l.get("evidence_ids") or l.get("strength") in ("UNKNOWN", "POSSIBLE") or l.get("truth") == "HYPOTHESIS"
            if weak:
                rows.append({"link_id": l["link_id"], "cause": l["cause"], "effect": l["effect"], "kind": l["kind"],
                             "strength": l.get("strength"), "truth_recorded": l.get("truth"), "challenge": "HYPOTHESIS_GRADE",
                             "needed": "independent evidence of mechanism %r" % l.get("mechanism")})
        return {"challenged": rows, "count": len(rows), "truth": "DERIVED_VIEW",
                "note": "the skeptic never deletes a link; it labels what the evidence cannot carry"}

    # -- 5.18 hidden-assumption miner ------------------------------------------------------------------
    def mine_assumptions(self, text):
        found = []
        low = text.lower()
        for m in ASSUMPTION_MARKERS:
            for mt in re.finditer(r"\b" + re.escape(m) + r"\b", low):
                start = max(0, mt.start() - 40); end = min(len(text), mt.end() + 40)
                found.append({"marker": m, "context": text[start:end].strip(), "truth": "INFERENCE"})
        return {"assumptions": found, "count": len(found), "truth": "DERIVED_VIEW",
                "note": "each marker hides an unstated assumption; register it with an invalidation trigger or remove it"}

    # -- 5.19 ambiguity detector ------------------------------------------------------------------------
    def detect_ambiguity(self, text):
        found = []
        low = text.lower()
        for term, meanings in AMBIGUOUS_TERMS.items():
            if re.search(r"\b" + re.escape(term) + r"\b", low):
                found.append({"term": term, "typed_meanings": list(meanings), "truth": "INFERENCE"})
        return {"ambiguities": found, "typed_required": bool(found), "truth": "DERIVED_VIEW",
                "note": "an ambiguous term must be replaced by one typed meaning before it can carry state"}

    def type_term(self, term, meaning):
        meanings = AMBIGUOUS_TERMS.get(term.lower())
        if not meanings:
            raise MetaMind2Error("%r is not a registered ambiguous term" % (term,))
        if meaning not in meanings:
            self._refuse("UNTYPED_MEANING_REFUSED", term=term, meaning=meaning, allowed=list(meanings))
        return {"term": term, "typed": meaning, "truth": "OBSERVATION"}

    # -- 5.20 confidence budget ------------------------------------------------------------------------------
    def confidence_budget(self, chain, start_band="HIGH", max_unsupported_hops=2):
        """`chain`: list of {step, supported: bool}. Each unsupported hop degrades
        the band; beyond the budget the conclusion is UNKNOWN-grade."""
        bands = ["HIGH", "MEDIUM", "LOW", "NONE"]
        if start_band not in bands[:3]:
            raise MetaMind2Error("start band must be HIGH/MEDIUM/LOW")
        idx = bands.index(start_band)
        unsupported = 0
        trail = []
        for st in chain:
            if not st.get("supported"):
                unsupported += 1
                idx = min(idx + 1, 3)
            trail.append({"step": st.get("step"), "supported": bool(st.get("supported")), "band_after": bands[idx]})
        exhausted = unsupported > max_unsupported_hops
        final = "NONE" if exhausted else bands[idx]
        return {"final_band": final, "unsupported_hops": unsupported, "budget": max_unsupported_hops, "exhausted": exhausted,
                "trail": trail, "conclusion_truth": "UNKNOWN" if final == "NONE" else ("HYPOTHESIS" if final == "LOW" else "INFERENCE"),
                "truth": "DERIVED_VIEW", "note": "confidence cannot accumulate along a chain; it can only be spent"}
