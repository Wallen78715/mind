"""LAYER III — CINEMATIC FRONTIER LAB, FIREWALL AND FIRST ENGINES (constitution §6, §6.2, §6.4).

The firewall is the product; the engines are what it contains.

  FrontierFirewall     per-engine activation state OFF → SANDBOX →
                       RESEARCH_VALIDATED → CANDIDATE_FOR_PROMOTION; one step at a
                       time; RESEARCH_VALIDATED needs validation evidence;
                       CANDIDATE_FOR_PROMOTION needs a verified founder review;
                       nothing here ever reaches PRODUCTION (that state does not
                       exist in the lab). Every output is a LAB_SIMULATION
                       record with `can_reach` = {canon, spend, providers,
                       rights, film_dna, production_state} all False, enforced
                       by the record type, not by convention. Engines that are
                       OFF cannot run.
  NarrativeDynamics    §6.2 — under a constrained alternative (a fact removed or
                       changed on an isolated COUNTERFACTUAL branch), simulate
                       which character states, secrets and events would evolve;
                       exposes branch assumptions and divergence points; MAIN
                       stays byte-identical
  AudienceBeliefSim    §6.4 — competing audience hypotheses over screen order with
                       support counts from evidence the audience has actually
                       seen; probabilities are SYNTHETIC and labelled so
"""
import time
import uuid

from .ownership import GovernedStore, validate_universe_id

ACTIVATION = ("OFF", "SANDBOX", "RESEARCH_VALIDATED", "CANDIDATE_FOR_PROMOTION")
FORBIDDEN_REACH = ("canon", "spend", "providers", "rights", "film_dna", "production_state")
ENGINES = ("CINEMATIC_WORLD_MODEL", "NARRATIVE_DYNAMICS", "EMOTIONAL_FIELD", "AUDIENCE_BELIEF_STATE", "COMPUTATIONAL_STAGING",
           "COMPUTATIONAL_CAMERA", "PROCEDURAL_SCENE", "SEMANTIC_EDITING", "MONTAGE_SYNTHESIS", "MULTIMODAL_SCENE",
           "PHYSICS_AWARE", "ADAPTIVE_PREVIZ", "GENERATIVE_WORLD_VARIANTS")


class FirewallError(Exception):
    pass


class FirewallBreach(FirewallError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class LabOutput(dict):
    """A lab record. Construction forces the reach map to all-False; attempts
    to set any reach key True raise FirewallBreach."""

    def __init__(self, engine, payload, assumptions, provenance):
        super().__init__()
        self["output_id"] = _id("lab")
        self["engine"] = engine
        self["truth"] = "LAB_SIMULATION"
        self["synthetic"] = True
        self["can_reach"] = {k: False for k in FORBIDDEN_REACH}
        self["assumptions"] = list(assumptions)
        self["payload"] = payload
        self["provenance"] = provenance
        self["recorded_at"] = _now()

    def __setitem__(self, key, value):
        if key == "can_reach" and any(bool(v) for v in dict(value).values()):
            raise FirewallBreach("a lab output can never reach %s" % [k for k, v in dict(value).items() if v])
        if key == "truth" and value != "LAB_SIMULATION":
            raise FirewallBreach("a lab output is always LAB_SIMULATION")
        super().__setitem__(key, value)


class FrontierFirewall:
    FILES = {"activation": "lab_activation.json", "outputs": "lab_outputs.json", "promotions": "lab_promotions.json"}

    def __init__(self, runtime_root, universe, audit, authority_reader=None):
        self.universe = universe
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
        self.authority_reader = authority_reader
        self.store = GovernedStore(runtime_root, "MIND", self.universe_id, audit)

    def _load(self, k):
        return self.store.read_json(self.FILES[k], {})

    def _save(self, k, d):
        self.store.write_json(self.FILES[k], d)

    def _refuse(self, exc, event, **kw):
        self.audit.append({"event": event, "universe_id": self.universe_id, **kw})
        raise exc("%s: %s" % (event, kw))

    def _founder_verified(self, statement_id):
        if not statement_id or self.authority_reader is None:
            return False
        sts = self.authority_reader.statements()["statements"]
        return any(s.get("id") == statement_id and s.get("actor") == "EBRAHIM" for s in sts)

    def state(self, engine):
        if engine not in ENGINES:
            raise FirewallError("unknown lab engine %r" % (engine,))
        return self._load("activation").get(engine, {"engine": engine, "state": "OFF", "history": []})["state"]

    def activate(self, engine, to_state, evidence_id=None, founder_statement_id=None, reason=""):
        """One step at a time. SANDBOX needs a reason; RESEARCH_VALIDATED needs
        validation evidence; CANDIDATE_FOR_PROMOTION needs a verified founder
        review. Any state may fall back to OFF."""
        if engine not in ENGINES:
            raise FirewallError("unknown lab engine %r" % (engine,))
        if to_state not in ACTIVATION:
            self._refuse(FirewallBreach, "LAB_STATE_INVALID", engine=engine, to=to_state,
                         reason="PRODUCTION is not a lab state; promotion happens outside the lab through governed review")
        act = self._load("activation")
        cur = act.get(engine, {"engine": engine, "state": "OFF", "history": []})
        i, j = ACTIVATION.index(cur["state"]), ACTIVATION.index(to_state)
        if to_state != "OFF" and j != i + 1:
            self._refuse(FirewallBreach, "LAB_ACTIVATION_JUMP_REFUSED", engine=engine, **{"from": cur["state"], "to": to_state})
        if to_state == "SANDBOX" and not reason:
            self._refuse(FirewallError, "LAB_SANDBOX_NEEDS_REASON", engine=engine)
        if to_state == "RESEARCH_VALIDATED" and not evidence_id:
            self._refuse(FirewallError, "LAB_VALIDATION_EVIDENCE_REQUIRED", engine=engine)
        if to_state == "CANDIDATE_FOR_PROMOTION" and not self._founder_verified(founder_statement_id):
            self._refuse(FirewallBreach, "LAB_PROMOTION_REVIEW_REQUIRED", engine=engine,
                         reason="candidate status needs a verified founder review statement")
        cur["history"].append({"from": cur["state"], "to": to_state, "evidence": evidence_id,
                               "founder_statement_id": founder_statement_id, "reason": reason, "at": _now()})
        cur["state"] = to_state
        act[engine] = cur
        self._save("activation", act)
        self.audit.append({"event": "LAB_ACTIVATION", "universe_id": self.universe_id, "engine": engine, "to": to_state})
        return dict(cur)

    def emit(self, engine, payload, assumptions, provenance):
        """Record a lab output. Refused when the engine is OFF."""
        if self.state(engine) == "OFF":
            self._refuse(FirewallBreach, "LAB_ENGINE_OFF", engine=engine)
        if not assumptions:
            self._refuse(FirewallError, "LAB_OUTPUT_NEEDS_ASSUMPTIONS", engine=engine,
                         reason="a simulation must expose its assumptions")
        out = LabOutput(engine, payload, assumptions, provenance)
        outs = self._load("outputs")
        outs[out["output_id"]] = dict(out)
        self._save("outputs", outs)
        return out

    def promote(self, output_id, **_):
        """A lab output is never promoted by the lab. The only path is ordinary
        governed review outside Layer III (transition engine + founder authority)."""
        if output_id not in self._load("outputs"):
            raise FirewallError("unknown lab output %s" % output_id)
        self._refuse(FirewallBreach, "LAB_OUTPUT_PROMOTION_REFUSED", output_id=output_id,
                     reason="no Layer III output can mutate canon, approve spend, execute providers, clear rights, "
                            "change Film DNA or enter production state")

    def report(self):
        act = self._load("activation")
        outs = list(self._load("outputs").values())
        return {"engines": {e: act.get(e, {}).get("state", "OFF") for e in ENGINES},
                "outputs": len(outs), "breaches": [o for o in outs if any(o["can_reach"].values()) or o["truth"] != "LAB_SIMULATION"],
                "truth": "DERIVED_VIEW"}


class NarrativeDynamics:
    """§6.2 — runs behind the firewall on an isolated COUNTERFACTUAL branch."""
    ENGINE = "NARRATIVE_DYNAMICS"

    def __init__(self, firewall, universe, knowledge, causality, character):
        self.fw = firewall
        self.universe = universe
        self.knowledge = knowledge
        self.causality = causality
        self.character = character

    def simulate_event_removed(self, event_id, character_ids, propositions, at, provenance, max_hops=6):
        if self.fw.state(self.ENGINE) == "OFF":
            self.fw._refuse(FirewallBreach, "LAB_ENGINE_OFF", engine=self.ENGINE)
        cf = self.causality.counterfactual_remove_event(event_id, "lab: narrative dynamics", max_hops=max_hops)
        branch = cf["branch_id"]
        divergence = []
        for c in character_ids:
            for p in propositions:
                main = self.knowledge.state_of(c, p, at, "main")["state"]
                # on the counterfactual branch, acquisitions whose source event no longer occurs are void
                acqs = [a for a in self.knowledge._load("acquisitions").values() if a["character"] == c
                        and self.knowledge._pkey(a["proposition"]) == self.knowledge._pkey(p) and a["at"] <= at]
                voided = [a["acq_id"] for a in acqs if a.get("source_id") in ([event_id] + cf["would_not_occur"])]
                alt = "DOES_NOT_KNOW" if voided and len(voided) == len(acqs) else main
                if alt != main:
                    divergence.append({"character": c, "proposition": p, "main": main, "branch": alt,
                                       "because": "acquisition sourced from a removed event", "voided": voided})
        assumptions = ["only explicit CAUSES/REQUIRES links propagate event removal",
                       "acquisitions cite their source event id; other pathways are assumed unaffected",
                       "world facts on MAIN are unchanged; the branch shadows nothing else"]
        payload = {"removed_event": event_id, "branch_id": branch, "events_not_occurring": cf["would_not_occur"],
                   "divergence_points": divergence, "at": at}
        return self.fw.emit(self.ENGINE, payload, assumptions, provenance)


class AudienceBeliefSim:
    """§6.4 — competing audience hypotheses with SYNTHETIC support over screen order."""
    ENGINE = "AUDIENCE_BELIEF_STATE"

    def __init__(self, firewall, film, knowledge):
        self.fw = firewall
        self.film = film
        self.knowledge = knowledge

    def simulate(self, hypotheses, scene_ref, provenance):
        """`hypotheses`: list of {label, supported_by: [propositions], contradicted_by: [propositions]}.
        Support = propositions the audience has seen by this scene; a hypothesis
        contradicted by seen evidence gets zero weight. Weights are SYNTHETIC."""
        if self.fw.state(self.ENGINE) == "OFF":
            self.fw._refuse(FirewallBreach, "LAB_ENGINE_OFF", engine=self.ENGINE)
        s = self.film.scene(scene_ref)
        seen = {self.knowledge._pkey(a["proposition"]) for a in self.film._load("audience").values()
                if a["screen_order"] <= s["screen_order"]}
        rows = []
        for h in hypotheses:
            sup = [p for p in h.get("supported_by", []) if self.knowledge._pkey(p) in seen]
            con = [p for p in h.get("contradicted_by", []) if self.knowledge._pkey(p) in seen]
            weight = 0 if con else len(sup)
            rows.append({"label": h["label"], "support_seen": len(sup), "contradicted_seen": len(con), "weight": weight})
        total = sum(r["weight"] for r in rows)
        for r in rows:
            r["synthetic_probability"] = round(r["weight"] / total, 2) if total else None
        payload = {"scene_ref": scene_ref, "screen_order": s["screen_order"], "hypotheses": rows,
                   "note": "synthetic weights from seen evidence; not a measured audience"}
        assumptions = ["audience remembers everything shown", "every seen supporting proposition counts equally",
                       "a single seen contradiction eliminates a hypothesis"]
        return self.fw.emit(self.ENGINE, payload, assumptions, provenance)
