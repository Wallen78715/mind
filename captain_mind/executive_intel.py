"""CM-02B — intent compiler, founder decision intelligence, readiness
engine, lesson engine.

Interpretation is never instruction expansion: everything the compiler
derives is labeled CAPTAIN_INTERPRETATION and stays separate from the
founder's explicit words. Preference learning yields OBSERVED_PATTERN
predictions ("I predict you may prefer…"), never founder facts or
approvals, is scope-bound, and confidence is capped by sample size.
Readiness derives from gates and evidence — a percentage exists only
when its calculation is explainable; hard blockers cap readiness.
Lessons start PROPOSED, need multi-class evidence to be ACCEPTED, and
are falsifiable/revisable. Post-mission review never rewrites history.
"""
import time
import uuid

from .mission import MissionError, HARD_BLOCKERS

_BROAD = ("massive", "serious", "real", "ready", "launch", "prepare",
          "huge", "big", "everything", "best")

_DOMAIN_CRITERIA = {
    "launch": ["product readiness", "legal readiness", "privacy readiness",
               "pilot readiness", "technical deployment readiness",
               "support readiness", "go-to-market readiness"],
    "invest": ["narrative readiness", "financial evidence",
               "legal entity readiness"],
    "pilot": ["pilot scope decision", "partner readiness",
              "consent flow readiness"],
}

_CHILD_TERMS = ("healthkidz", "cyberkidz", "lion land", "captain tv",
                "kids", "child")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:10]}"


class IntentCompiler:
    """Deterministic local compiler: broad founder text -> structured
    mission hypothesis. No model calls; repository-truth only."""

    def __init__(self, kernel):
        self.k = kernel

    def compile(self, founder_text, scope="GLOBAL"):
        low = founder_text.lower()
        ambiguities = [w for w in _BROAD if w in low]
        criteria = []
        for key, crits in _DOMAIN_CRITERIA.items():
            if key in low:
                criteria.extend(crits)
        system_required = []
        if any(t in low for t in _CHILD_TERMS):
            system_required = [
                "child safety readiness (SYSTEM_REQUIRED)",
                "privacy/child-data hard wall compliance (SYSTEM_REQUIRED)"]
        hyp = {
            "hypothesis_id": _id("ih"),
            "founder_text_verbatim": founder_text,   # explicit words
            "explicit_request": founder_text,
            "captain_interpretation": {              # separate, labeled
                "label": "CAPTAIN_INTERPRETATION — what Captain believes "
                         "is necessary; NOT what Ebrahim requested",
                "desired_outcome": founder_text,
                "ambiguities": [
                    {"term": w,
                     "question": f"what does '{w}' mean concretely?"}
                    for w in ambiguities],
                "assumptions": [
                    "founder intent is current and not superseded"],
                "unknowns": [f"success threshold for '{w}'"
                             for w in ambiguities] or
                            ["success threshold undefined"],
                "proposed_success_criteria": criteria,
                "system_required_criteria": system_required,
                "required_decisions": [
                    "confirm/adjust success criteria",
                    "confirm scope and target window"],
                "likely_workstreams": criteria[:5],
                "required_capabilities": ["local planning (LOCAL REAL)"],
            },
            "scope": scope, "compiled_at": _now(),
        }
        self.k.audit.append({"event": "INTENT_COMPILED",
                             "id": hyp["hypothesis_id"],
                             "scope": scope})
        return hyp

    def instantiate_mission(self, missions, hyp, title):
        m = missions.create_mission(
            title=title,
            founder_intent=hyp["founder_text_verbatim"],
            origin=f"intent:{hyp['hypothesis_id']}",
            scope=hyp["scope"])
        for c in hyp["captain_interpretation"][
                "proposed_success_criteria"]:
            missions.add_criterion(m["mission_id"], c,
                                   status="PROPOSED_CRITERION")
        for c in hyp["captain_interpretation"]["system_required_criteria"]:
            missions.add_criterion(m["mission_id"], c,
                                   status="SYSTEM_REQUIRED_CRITERION",
                                   mandatory=True)
        for u in hyp["captain_interpretation"]["unknowns"]:
            missions.add_question(m["mission_id"], u,
                                  why_it_matters="undefined success "
                                                 "threshold blocks "
                                                 "readiness")
        return missions.mission(m["mission_id"])


class FounderDecisionModel:
    """Bounded model of Ebrahim's explicit historical choices.
    Patterns are OBSERVED_PATTERN, scope-bound, sample-size-capped.
    Never produces approval; never claims 'you approved'."""

    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json("founder_model.json",
                                       {"standing_preferences": {}})

    def _persist(self):
        self.store.write_json("founder_model.json", self._d)

    def observed_patterns(self, scope):
        stmts = [s for s in self.k.authority.statements()
                 if s["type"] in ("EBRAHIM_APPROVAL", "EBRAHIM_REJECTION",
                                  "EBRAHIM_PREFERENCE",
                                  "EBRAHIM_REVOCATION")
                 and scope in s.get("subject", "")]
        by_signal = {}
        for s in stmts:
            key = (s["type"], s.get("detail") or s["subject"])
            by_signal.setdefault(key, []).append(s)
        patterns = []
        for (stype, signal), items in by_signal.items():
            n = len(items)
            patterns.append({
                "kind": "OBSERVED_PATTERN",   # never FOUNDER_FACT
                "scope": scope, "signal_type": stype, "signal": signal,
                "sample_size": n,
                "recency": max(i["recorded_at"] for i in items),
                "evidence_ids": [i["id"] for i in items],
                "confidence": min(0.9, n / (n + 3.0)),
                "contradictions": [],
            })
        return patterns

    def predict(self, question, scope):
        patterns = self.observed_patterns(scope)
        if not patterns:
            return {"prediction": None, "basis": "NO_PATTERN",
                    "scope": scope, "confidence": 0.0,
                    "note": "no observed decisions in this scope — "
                            "patterns from other scopes are not used "
                            "(scope leakage prevented)"}
        best = max(patterns, key=lambda p: (p["sample_size"], p["recency"]))
        return {
            "prediction": best["signal"],
            "basis": "OBSERVED_PATTERN",
            "scope": scope,
            "sample_size": best["sample_size"],
            "confidence": best["confidence"],
            "evidence_ids": best["evidence_ids"],
            "phrasing": (f"Based on {best['sample_size']} prior explicit "
                         f"decisions in scope {scope}, I predict you may "
                         f"prefer this direction. This is a prediction, "
                         f"not an approval."),
        }

    # ---- standing preferences & change detection ----
    def set_standing_preference(self, scope, preference,
                                founder_statement_id=None):
        if scope in self._d["standing_preferences"] and \
                not founder_statement_id:
            raise MissionError(
                "updating a material standing preference requires explicit "
                "founder confirmation (statement id)")
        self._d["standing_preferences"][scope] = {
            "preference": preference,
            "founder_statement_id": founder_statement_id,
            "history": self._d["standing_preferences"].get(
                scope, {}).get("history", []) + [
                {"preference": preference, "at": _now(),
                 "statement_id": founder_statement_id}],
            "updated_at": _now()}
        self._persist()
        return dict(self._d["standing_preferences"][scope])

    def detect_change(self, scope, recent_signals):
        std = self._d["standing_preferences"].get(scope)
        if not std or not recent_signals:
            return {"changed": False}
        recent = recent_signals[-3:]
        if all(r != std["preference"] for r in recent) and len(recent) >= 3:
            return {
                "changed": True,
                "standing": std["preference"],
                "recent": recent,
                "note": "evolution, not inconsistency",
                "proposal": (f"You preferred {std['preference']} "
                             f"previously, but your last {len(recent)} "
                             f"decisions favor {recent[-1]}. Should I "
                             f"update the standing preference? (requires "
                             f"your explicit confirmation)")}
        return {"changed": False}


class ReadinessEngine:
    """Gate-based, evidence-backed readiness. Never a vanity percentage:
    percentages exist only with an explainable derivation; otherwise
    categorical. A single open hard blocker caps readiness."""

    LEVELS = ("NOT_ASSESSED", "NOT_READY", "PARTIALLY_READY",
              "READY_WITH_LIMITATIONS", "READY")

    def __init__(self, kernel, missions):
        self.k = kernel
        self.m = missions
        self.store = kernel.store
        self._d = self.store.read_json("readiness.json", {"gates": {}})

    def _persist(self):
        self.store.write_json("readiness.json", self._d)

    def define_gate(self, mission_id, title, mandatory, weight,
                    required_strength="VERIFIED"):
        if not isinstance(weight, (int, float)) or weight <= 0:
            raise MissionError("gate weight must be a positive number — "
                               "unweighted gates cannot enter a percentage")
        gid = _id("gt")
        self._d["gates"][gid] = {
            "gate_id": gid, "mission_id": mission_id, "title": title,
            "mandatory": bool(mandatory), "weight": weight,
            "required_strength": required_strength,
            "claim_id": None, "created_at": _now()}
        self._persist()
        return dict(self._d["gates"][gid])

    def attach_gate_claim(self, gid, claim_id):
        g = self._d["gates"].get(gid)
        if not g:
            raise MissionError("unknown gate")
        self.k.world.claim(claim_id)
        g["claim_id"] = claim_id
        self._persist()
        return dict(g)

    def _gate_satisfied(self, g):
        if not g["claim_id"]:
            return False, "no evidence claim attached"
        strength = self.k.world.strength(g["claim_id"])
        current = self.k.world.currentness(g["claim_id"])
        order = ("NONE", "ASSERTED", "SUPPORTED", "VERIFIED", "PROVEN",
                 "PROVEN_WITH_LIMITATION")
        ok = order.index(strength) >= order.index(g["required_strength"]) \
            and current == "CURRENT"
        return ok, f"strength={strength} currentness={current}"

    def readiness(self, mission_id):
        gates = [g for g in self._d["gates"].values()
                 if g["mission_id"] == mission_id]
        hard = [b for b in self.m.open_blockers(mission_id)
                if b["type"] in HARD_BLOCKERS]
        if not gates:
            return {"level": "NOT_ASSESSED", "reason": "no gates defined",
                    "hard_blockers": [b["blocker_id"] for b in hard]}
        results = []
        for g in gates:
            ok, why = self._gate_satisfied(g)
            results.append({"gate_id": g["gate_id"], "title": g["title"],
                            "mandatory": g["mandatory"],
                            "weight": g["weight"], "satisfied": ok,
                            "basis": why,
                            "claim_id": g["claim_id"]})
        mandatory = [r for r in results if r["mandatory"]]
        mandatory_ok = all(r["satisfied"] for r in mandatory)
        any_ok = any(r["satisfied"] for r in results)
        limited = any(r["satisfied"] and "PROVEN_WITH_LIMITATION" in
                      r["basis"] for r in results)
        if hard:
            level = "PARTIALLY_READY" if any_ok else "NOT_READY"
            cap_note = (f"capped by open hard blockers: "
                        f"{[b['type'] for b in hard]}")
        elif mandatory and mandatory_ok:
            level = "READY_WITH_LIMITATIONS" if limited else "READY"
            cap_note = None
        elif any_ok:
            level = "PARTIALLY_READY"
            cap_note = None
        else:
            level = "NOT_READY"
            cap_note = None
        return {"level": level, "gates": results,
                "hard_blockers": [b["blocker_id"] for b in hard],
                "cap_note": cap_note}

    def percentage(self, mission_id):
        """Explainable or refused. Weighted evidence-satisfied gates;
        derivation included; hard blockers cap at 0-capped disclosure."""
        r = self.readiness(mission_id)
        if r["level"] == "NOT_ASSESSED":
            return {"percentage": None,
                    "reason": "no gates — categorical readiness only; a "
                              "task-completion average would be a fake "
                              "number and is refused"}
        total = sum(g["weight"] for g in r["gates"])
        got = sum(g["weight"] for g in r["gates"] if g["satisfied"])
        pct = round(100.0 * got / total, 1)
        return {"percentage": pct,
                "derivation": {
                    "formula": "100 * sum(weight of evidence-satisfied "
                               "gates) / sum(all gate weights)",
                    "satisfied_weight": got, "total_weight": total,
                    "gates": r["gates"]},
                "hard_blockers": r["hard_blockers"],
                "qualification": r["cap_note"]}


class LessonEngine:
    """Falsifiable, revisable lessons with provenance. PROPOSED until
    the evidence threshold (>=2 independent strong evidence classes via
    WorldModel strength) is satisfied. No self-generated mythology."""

    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json("lessons.json", {"lessons": {}})

    def _persist(self):
        self.store.write_json("lessons.json", self._d)

    def propose(self, statement, evidence_ids, falsifier, scope="GLOBAL"):
        if not falsifier:
            raise MissionError("lessons must be falsifiable — state what "
                               "would disprove this")
        for e in evidence_ids:
            self.k.world.evidence(e)
        lid = _id("ls")
        claim = self.k.world.add_claim(
            f"lesson:{lid}", "states", statement, "DERIVED_INFERENCE",
            "LESSON_ENGINE", f"lesson:{lid}", evidence_ids=evidence_ids,
            scope=scope)
        self._d["lessons"][lid] = {
            "lesson_id": lid, "statement": statement, "scope": scope,
            "claim_id": claim["claim_id"], "falsifier": falsifier,
            "status": "PROPOSED", "created_at": _now(), "revisions": []}
        self._persist()
        return dict(self._d["lessons"][lid])

    def evaluate(self, lid):
        l = self._d["lessons"].get(lid)
        if not l:
            raise MissionError("unknown lesson")
        strength = self.k.world.strength(l["claim_id"])
        if strength in ("PROVEN", "PROVEN_WITH_LIMITATION") and \
                l["status"] == "PROPOSED":
            l["status"] = "ACCEPTED"
        self._persist()
        return {"lesson_id": lid, "status": l["status"],
                "strength": strength}

    def refute(self, lid, evidence_id, note=""):
        l = self._d["lessons"].get(lid)
        if not l:
            raise MissionError("unknown lesson")
        self.k.world.evidence(evidence_id)
        l["status"] = "REFUTED"
        l["revisions"].append({"at": _now(), "action": "REFUTED",
                               "evidence_id": evidence_id, "note": note})
        self._persist()
        return dict(l)

    def post_mission_review(self, missions, mission_id):
        m = missions.mission(mission_id)
        if m["status"] not in ("COMPLETED", "FAILED"):
            raise MissionError("post-mission review only for "
                               "COMPLETED/FAILED missions")
        decisions = [missions._d["decisions"][d]
                     for d in m["decision_ids"]]
        return {
            "mission_id": mission_id,
            "original_intent": m["founder_intent"],
            "planned_approach": m["plans"][0] if m["plans"] else None,
            "final_plan": m["plans"][-1] if m["plans"] else None,
            "actual_sequence": m["history"],   # verbatim; never rewritten
            "what_changed": [p["changes"] for p in m["plans"][1:]],
            "decision_quality": [
                {"decision_id": d["decision_id"],
                 "recommended": d["recommendation"],
                 "chosen": d["founder_choice"],
                 "recommendation_matched_choice":
                     d["recommendation"] == d["founder_choice"]}
                for d in decisions if d["decision_status"] == "RESOLVED"],
            "outcome": m["status"],
            "note": "history reproduced verbatim from persisted records; "
                    "Captain does not rewrite history to look successful",
        }
