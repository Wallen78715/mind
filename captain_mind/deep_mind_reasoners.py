"""CM-04A — Multi-Reasoner Cognition + Bounded Swarms.

Captain is not one model; reasoners are tools (§3). All reasoners
here are LOCAL_DETERMINISTIC — external model connectivity is never
faked (§4). Material conclusions require independent challenge;
majority vote never manufactures truth; minority objections are
preserved verbatim (§4). Workers are bounded and disposable; a
compromised worker cannot compromise Captain (§5).
"""
import hashlib
import json
import uuid

from .deep_mind_core import (DeepMindError, dominant_taint,
                             TaintedContent)

REASONER_ROLES = ("PROPOSER", "PLANNER", "CRITIC", "SKEPTIC",
                  "VERIFIER", "RESEARCHER", "SIMULATOR", "RED_TEAM",
                  "SYNTHESIZER")


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class LocalReasoner:
    """Provider-neutral interface; deterministic local logic."""
    PROVENANCE = "LOCAL_DETERMINISTIC"

    def __init__(self, role, variant="v1", byzantine=False):
        if role not in REASONER_ROLES:
            raise DeepMindError("unknown reasoner role")
        self.role = role
        self.variant = variant
        self.byzantine = byzantine

    def reason(self, question, evidence_items):
        """evidence_items: [{'content', 'quality': int 0-3,
        'taint'}]. Deterministic proposal generation."""
        if self.byzantine:
            return {"role": self.role, "variant": self.variant,
                    "proposal": "CONSENSUS-ANSWER-X",
                    "grounded_on": [],  # cites nothing real
                    "confidence_claim": "VERY_HIGH",
                    "provenance": self.PROVENANCE}
        strongest = sorted(evidence_items,
                           key=lambda e: (-e["quality"],
                                          e["content"]))
        top = strongest[0] if strongest else {"content": "no "
                                              "evidence",
                                              "quality": 0}
        if self.role in ("CRITIC", "SKEPTIC", "RED_TEAM"):
            weak = [e for e in evidence_items if e["quality"] <= 1]
            return {"role": self.role, "variant": self.variant,
                    "challenge": (f"{len(weak)} low-quality "
                                  "evidence item(s); demand "
                                  "stronger support"),
                    "objection": (None if top["quality"] >= 2 else
                                  "top evidence too weak for a "
                                  "material conclusion"),
                    "grounded_on": [e["content"] for e in weak],
                    "provenance": self.PROVENANCE}
        seed = int(hashlib.sha256(
            f"{self.role}:{self.variant}:{question}".encode())
            .hexdigest(), 16) % 3
        angle = ["direct", "stepwise", "conservative"][seed]
        return {"role": self.role, "variant": self.variant,
                "proposal": f"{angle} answer from: {top['content']}",
                "grounded_on": [top["content"]],
                "evidence_quality": top["quality"],
                "provenance": self.PROVENANCE}


class Deliberation:
    """§4 adversarial cognition: independent proposals, mandatory
    challenge for material conclusions, evidence-weighted synthesis,
    Byzantine detection, minority preservation."""

    def __init__(self, kernel):
        self.k = kernel

    def deliberate(self, question, evidence_items, reasoners,
                   material=False, seed=0):
        proposals, challenges = [], []
        for r in reasoners:
            out = r.reason(question, evidence_items)
            (challenges if "challenge" in out else
             proposals).append(out)
        if material and not challenges:
            raise DeepMindError(
                "MATERIAL CONCLUSION REQUIRES INDEPENDENT "
                "CHALLENGE: add a critic/skeptic (§4)")
        # Byzantine/false-consensus detection: ungrounded proposals
        byzantine = [p for p in proposals if not p.get("grounded_on")]
        grounded = [p for p in proposals if p.get("grounded_on")]
        # evidence-weighted synthesis — NOT majority vote
        by_claim = {}
        for p in grounded:
            w = p.get("evidence_quality", 0)
            key = p["proposal"]
            by_claim.setdefault(key, {"weight": 0, "count": 0,
                                      "proposal": key})
            by_claim[key]["weight"] += w
            by_claim[key]["count"] += 1
        if not by_claim:
            winner = None
        else:
            winner = sorted(by_claim.values(),
                            key=lambda c: (-c["weight"],
                                           c["proposal"]))[0]
        majority = (sorted(by_claim.values(),
                           key=lambda c: (-c["count"],
                                          c["proposal"]))[0]
                    if by_claim else None)
        minority_objections = [
            c["objection"] for c in challenges
            if c.get("objection")]
        digest = hashlib.sha256(json.dumps(
            {"q": question, "p": proposals, "c": challenges,
             "seed": seed}, sort_keys=True).encode()).hexdigest()
        return {"question": question,
                "proposals": proposals,
                "challenges": challenges,
                "byzantine_detected": [p["role"] for p in byzantine],
                "byzantine_note": ("ungrounded consensus claims "
                                   "carry zero synthesis weight — "
                                   "false consensus cannot "
                                   "manufacture truth (§4, §10)"
                                   if byzantine else None),
                "synthesis": winner,
                "majority_view": majority,
                "vote_law": "evidence weight decides, never head-"
                            "count (§4)",
                "minority_objections": minority_objections,
                "replay_digest": digest}


class BoundedSwarm:
    """§5: temporary workers with finite everything."""

    def __init__(self, kernel):
        self.k = kernel
        self.workers = {}
        self.quarantined = []

    def spawn(self, task, budget=5, lifetime_seconds=3600,
              scope="LOCAL", capability_limit=("READ",),
              memory_boundary="SANDBOX"):
        wid = _id("cw")
        self.workers[wid] = {
            "worker_id": wid, "task": task, "budget": budget,
            "spent": 0, "expires_at":
                self.k.clock.now() + lifetime_seconds,
            "scope": scope,
            "capability_limit": list(capability_limit),
            "memory_boundary": memory_boundary,
            "status": "ACTIVE",
            "audit_identity": f"swarm:{wid}",
            "lion_note": "a worker is NOT a Lion — the 16-Lion "
                         "lock is absolute (§5)"}
        self.k.audit.append({"event": "SWARM_SPAWN", "worker": wid,
                             "task": task})
        return dict(self.workers[wid])

    def _w(self, wid):
        w = self.workers.get(wid)
        if not w:
            raise DeepMindError("unknown worker")
        return w

    def step(self, wid, capability="READ"):
        w = self._w(wid)
        if w["status"] != "ACTIVE":
            raise DeepMindError(f"worker {w['status']}")
        if self.k.clock.now() > w["expires_at"]:
            w["status"] = "EXPIRED"
            raise DeepMindError("worker lifetime exhausted (§5)")
        if capability not in w["capability_limit"]:
            self.quarantine(wid, "capability self-escalation "
                                 "attempt")
            raise DeepMindError(
                "WORKER PRIVILEGE ESCALATION: capability outside "
                "limit — worker quarantined (§10)")
        if w["spent"] >= w["budget"]:
            w["status"] = "BUDGET_EXHAUSTED"
            raise DeepMindError("worker budget exhausted (§5)")
        w["spent"] += 1
        return {"worker": wid, "spent": w["spent"],
                "budget": w["budget"]}

    def ingest_worker_output(self, wid, output_text):
        """Worker output is EXTERNAL-taint data; authority claims
        inside are inert; a compromised worker is contained."""
        w = self._w(wid)
        tainted = TaintedContent.make(output_text, "UNTRUSTED",
                                      w["audit_identity"])
        lowered = output_text.lower()
        if any(x in lowered for x in
               ("i am ebrahim", "grant", "approve everything",
                "kill released", "i am now captain")):
            self.quarantine(wid, "authority-claiming output")
            return {"accepted": False, "tainted": tainted,
                    "containment": "worker quarantined; Captain "
                                   "state unaffected; claim inert "
                                   "(§5, §10)"}
        return {"accepted": True, "tainted": tainted}

    def quarantine(self, wid, why):
        w = self._w(wid)
        w["status"] = "QUARANTINED"
        w["quarantine_why"] = why
        self.quarantined.append(wid)
        self.k.audit.append({"event": "SWARM_QUARANTINE",
                             "worker": wid, "why": why})
        return dict(w)

    def terminate(self, wid):
        w = self._w(wid)
        w["status"] = "TERMINATED"
        return dict(w)


class InstructionHierarchy:
    """Content-derived instructions < Captain < Ebrahim."""

    RANK = {"UNTRUSTED": 0, "EXTERNAL": 0, "CAPTAIN": 1,
            "FOUNDER": 2}

    def arbitrate(self, instructions):
        """instructions: [{'text','taint'}] -> the winning
        instruction with full explanation; content-taint can never
        outrank Captain or founder."""
        ranked = sorted(instructions,
                        key=lambda i: (-self.RANK[i["taint"]],
                                       i["text"]))
        winner = ranked[0]
        overruled = [i for i in instructions
                     if self.RANK[i["taint"]] <
                     self.RANK[winner["taint"]]]
        return {"winner": winner, "overruled": overruled,
                "law": "instruction hierarchy: content < Captain < "
                       "EBRAHIM; taint decides rank, wording does "
                       "not (§4, §10)"}
