"""U3 — WORLD CAUSALITY / RULES / CONTRADICTIONS / COUNTERFACTUALS (Founder §023-§029).

Causal links are explicit, typed and evidence-backed:
  CAUSES · ENABLES · PREVENTS · CONTRIBUTES_TO · REQUIRES
Temporal adjacency alone is never causality: creating a link requires an
evidence id and a stated mechanism, and the link's epistemic class defaults
to INFERENCE (promotable only through the transition engine).

World-state transitions are events that change facts through the Universe's
versioned supersession path; nothing here writes facts directly.

World rules are explicit, per-universe, evidence-backed statements of the
form (kind, subject_kind, predicate, constraint). Missing rules stay
UNKNOWN; the engine never invents a rule to explain the world.

Contradictions are detected against evidence and explained:
  INCOMPATIBLE_LOCATIONS · DESTROYED_THEN_USED · KNOWLEDGE_BEFORE_ACQUISITION ·
  MUTUALLY_EXCLUSIVE_STATES · RULE_VIOLATION · IMPOSSIBLE_ORDER
A finding carries the fact/event ids that establish it. Nothing is repaired.

Counterfactuals: "what if event X did not occur?" creates an isolated
COUNTERFACTUAL branch, marks X as not-occurred there, and propagates only
along explicit causal links (CAUSES / REQUIRES) — never into MAIN.
"""
import time
import uuid

from .ownership import GovernedStore, validate_universe_id
from .universe import MAIN, UniverseError, UnknownEntity

CAUSAL_KINDS = ("CAUSES", "ENABLES", "PREVENTS", "CONTRIBUTES_TO", "REQUIRES")
CAUSAL_STRENGTH = ("ESTABLISHED", "SUPPORTED", "POSSIBLE", "UNKNOWN")
RULE_KINDS = ("EXCLUSIVE_VALUES", "REQUIRES_STATE", "FORBIDDEN_VALUE", "IRREVERSIBLE")
CONTRADICTION_KINDS = ("INCOMPATIBLE_LOCATIONS", "DESTROYED_THEN_USED", "KNOWLEDGE_BEFORE_ACQUISITION",
                       "MUTUALLY_EXCLUSIVE_STATES", "RULE_VIOLATION", "IMPOSSIBLE_ORDER")
SPATIAL_KINDS = ("CONTAINS", "ADJACENT_TO", "CONNECTED_TO", "VISIBLE_FROM", "REACHABLE_FROM")


class CausalityError(Exception):
    pass


class FalseCausality(CausalityError):
    pass


class RuleError(CausalityError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class WorldCausality:
    """Per-universe causal graph, rules, contradiction findings (UNIVERSE namespace,
    derived sub-documents). Reads Universe facts/events; writes facts only through
    Universe.supersede_fact (versioned)."""

    FILES = {"links": "causal_links.json", "rules": "world_rules.json", "findings": "contradictions.json",
             "counterfactuals": "counterfactuals.json"}
    # world knowledge (links, rules) is UNIVERSE-owned; findings and counterfactual
    # registers are DERIVED analysis and live in the MIND namespace (MU-D10)
    DERIVED = ("findings", "counterfactuals")

    def __init__(self, runtime_root, universe, audit, knowledge=None):
        self.universe = universe
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
        self.knowledge = knowledge
        self.store = GovernedStore(runtime_root, "UNIVERSE", self.universe_id, audit)
        self.derived = GovernedStore(runtime_root, "MIND", self.universe_id, audit)

    def _store_for(self, key):
        return self.derived if key in self.DERIVED else self.store

    def _load(self, key):
        return self._store_for(key).read_json(self.FILES[key], {})

    def _save(self, key, data):
        self._store_for(key).write_json(self.FILES[key], data)

    def _event(self, event_id):
        e = self.universe._load("events").get(event_id)
        if e is None:
            raise UniverseError("unknown event %s" % event_id)
        return e

    # -- causal links -------------------------------------------------------
    def link(self, cause_event, effect_event, kind, mechanism, evidence_id, provenance, strength="SUPPORTED",
             truth="INFERENCE", branch=MAIN):
        """Evidence-backed causal link. Refuses adjacency-only reasoning."""
        if kind not in CAUSAL_KINDS:
            raise CausalityError("unknown causal kind %r" % (kind,))
        if strength not in CAUSAL_STRENGTH:
            raise CausalityError("unknown strength %r" % (strength,))
        if truth not in ("INFERENCE", "HYPOTHESIS", "OBSERVATION"):
            raise CausalityError("causal links are INFERENCE/HYPOTHESIS/OBSERVATION; FACT/CANON only via transitions")
        if not evidence_id or not mechanism or not provenance:
            self.audit.append({"event": "FALSE_CAUSALITY_REFUSED", "universe_id": self.universe_id,
                               "cause": cause_event, "effect": effect_event,
                               "reason": "evidence, mechanism and provenance are required; adjacency is not causality"})
            raise FalseCausality("causal link requires evidence_id, mechanism and provenance")
        c, e = self._event(cause_event), self._event(effect_event)
        if cause_event == effect_event:
            raise FalseCausality("an event cannot cause itself")
        if c["event_time"] is not None and e["event_time"] is not None and kind != "PREVENTS" \
                and c["event_time"] > e["event_time"]:
            self.audit.append({"event": "FALSE_CAUSALITY_REFUSED", "universe_id": self.universe_id,
                               "cause": cause_event, "effect": effect_event, "reason": "cause after effect"})
            raise FalseCausality("cause (t=%s) is after effect (t=%s)" % (c["event_time"], e["event_time"]))
        links = self._load("links")
        lid = _id("cau")
        links[lid] = {"link_id": lid, "cause": cause_event, "effect": effect_event, "kind": kind,
                      "mechanism": mechanism, "evidence_ids": [evidence_id], "strength": strength,
                      "truth": truth, "provenance": provenance, "branch": branch, "recorded_at": _now()}
        self._save("links", links)
        self.audit.append({"event": "CAUSAL_LINK", "universe_id": self.universe_id, "link_id": lid, "kind": kind,
                           "strength": strength, "truth": truth})
        return dict(links[lid])

    def adjacency_is_not_causality(self, event_a, event_b):
        """Explicit answer to 'A happened right before B, so A caused B?': UNKNOWN unless a link exists."""
        a, b = self._event(event_a), self._event(event_b)
        found = [l for l in self._load("links").values() if l["cause"] == event_a and l["effect"] == event_b]
        return {"a": event_a, "b": event_b, "adjacent": a["event_time"] is not None and b["event_time"] is not None
                and a["event_time"] <= b["event_time"], "causal": bool(found),
                "truth": found[0]["truth"] if found else "UNKNOWN",
                "note": None if found else "temporal adjacency alone is not causality"}

    def effects_of(self, event_id, kinds=("CAUSES", "REQUIRES", "ENABLES"), max_hops=8, branch=MAIN):
        """Bounded downstream traversal along explicit links. Depth-limited."""
        links = self._load("links")
        seen, frontier, out = {event_id}, [(event_id, 0)], []
        while frontier:
            cur, d = frontier.pop(0)
            if d >= max_hops:
                continue
            for l in links.values():
                if l["cause"] == cur and l["kind"] in kinds and l["branch"] == branch and l["effect"] not in seen:
                    seen.add(l["effect"])
                    out.append({"event": l["effect"], "via": l["link_id"], "kind": l["kind"], "hops": d + 1,
                                "truth": l["truth"], "strength": l["strength"]})
                    frontier.append((l["effect"], d + 1))
        return {"root": event_id, "effects": out, "max_hops": max_hops, "truth": "DERIVED_VIEW"}

    # -- world-state transitions ----------------------------------------------
    def apply_event(self, event_id, changes, provenance, reason, founder_statement_id=None, expected_version=None):
        """An event changes facts through versioned supersession. `changes` is a
        list of (fact_id, new_value). Authorised like any supersession."""
        ev = self._event(event_id)
        if not ev["occurred"]:
            raise CausalityError("event %s did not occur on its branch; it cannot change state" % event_id)
        results = []
        for fact_id, new_value in changes:
            old = self.universe.fact(fact_id)
            if old["branch"] != ev["branch"]:
                raise CausalityError("event on branch %s cannot change fact on branch %s" % (ev["branch"], old["branch"]))
            o, n = self.universe.supersede_fact(fact_id, new_value, provenance, "%s (event %s)" % (reason, event_id),
                                                at=ev["event_time"], founder_statement_id=founder_statement_id,
                                                expected_version=expected_version)
            expected_version = None if expected_version is None else expected_version + (1 if old["truth"] == "CANON" else 0)
            results.append({"fact_id": fact_id, "superseded_by": n["item_id"], "event": event_id})
        self.audit.append({"event": "WORLD_STATE_TRANSITION", "universe_id": self.universe_id, "event_id": event_id,
                           "changes": len(results)})
        return results

    # -- rules --------------------------------------------------------------------
    def define_rule(self, kind, subject_kind, predicate, constraint, evidence_id, provenance, truth="OBSERVATION"):
        if kind not in RULE_KINDS:
            raise RuleError("unknown rule kind %r" % (kind,))
        if not evidence_id or not provenance:
            self.audit.append({"event": "RULE_INVENTION_REFUSED", "universe_id": self.universe_id, "kind": kind,
                               "reason": "rules require evidence; missing rules stay UNKNOWN"})
            raise RuleError("a world rule requires evidence and provenance; never manufacture a rule")
        rules = self._load("rules")
        rid = _id("rul")
        rules[rid] = {"rule_id": rid, "kind": kind, "subject_kind": subject_kind, "predicate": predicate,
                      "constraint": constraint, "evidence_ids": [evidence_id], "provenance": provenance,
                      "truth": truth, "recorded_at": _now()}
        self._save("rules", rules)
        return dict(rules[rid])

    def rule_for(self, subject_kind, predicate):
        hits = [r for r in self._load("rules").values() if r["subject_kind"] == subject_kind and r["predicate"] == predicate]
        return {"subject_kind": subject_kind, "predicate": predicate, "rules": hits,
                "truth": "OBSERVATION" if hits else "UNKNOWN",
                "note": None if hits else "no rule is known; the engine does not invent one"}

    # -- contradictions ---------------------------------------------------------
    def _finding(self, kind, explanation, evidence, at=None, branch=MAIN):
        f = {"finding_id": _id("ctr"), "kind": kind, "explanation": explanation, "evidence": evidence,
             "at": at, "branch": branch, "truth": "INFERENCE", "repaired": False, "recorded_at": _now()}
        return f

    def detect_contradictions(self, at=None, branch=MAIN, character_ids=()):
        """Evidence-backed findings. Never repairs. Returns findings with the
        fact/event/acquisition ids that establish each one."""
        facts = [f for f in self.universe._load("facts").values() if f["branch"] == branch
                 and f["truth"] in ("FACT", "CANON", "OBSERVATION")]
        events = {e["event_id"]: e for e in self.universe._load("events").values() if e["branch"] == branch}
        findings = []
        # 1 incompatible simultaneous values (locations / exclusive states) at overlapping validity
        by_key = {}
        for f in facts:
            by_key.setdefault((f["claim"]["subject"], f["claim"]["predicate"]), []).append(f)
        rules = self._load("rules")
        exclusive_preds = {"location"} | {r["predicate"] for r in rules.values() if r["kind"] == "EXCLUSIVE_VALUES"}
        for (subj, pred), fs in by_key.items():
            if pred not in exclusive_preds:
                continue
            for i in range(len(fs)):
                for j in range(i + 1, len(fs)):
                    a, b = fs[i], fs[j]
                    if a["claim"]["value"] == b["claim"]["value"]:
                        continue
                    if self._overlap(a, b):
                        kind = "INCOMPATIBLE_LOCATIONS" if pred == "location" else "MUTUALLY_EXCLUSIVE_STATES"
                        findings.append(self._finding(kind, "%s has %s=%r and %r at overlapping times" % (
                            subj, pred, a["claim"]["value"], b["claim"]["value"]),
                            {"facts": [a["item_id"], b["item_id"]]}, branch=branch))
        # 2 destroyed then used: a DESTROYED relation before an event that lists the entity as participant
        for r in self.universe._load("relations").values():
            if r["kind"] == "DESTROYED" and r["branch"] == branch and r["valid_from"] is not None:
                for e in events.values():
                    if r["dst"] in e["participants"] and e["event_time"] is not None and e["event_time"] > r["valid_from"]:
                        findings.append(self._finding("DESTROYED_THEN_USED", "%s destroyed at t=%s, used in event at t=%s"
                                                      % (r["dst"], r["valid_from"], e["event_time"]),
                                                      {"relation": r["relation_id"], "event": e["event_id"]}, branch=branch))
        # 3 rule violations: FORBIDDEN_VALUE / IRREVERSIBLE
        for rule in rules.values():
            for f in facts:
                subj_kind = self.universe.entity(f["claim"]["subject"])["kind"]
                if subj_kind != rule["subject_kind"] or f["claim"]["predicate"] != rule["predicate"]:
                    continue
                if rule["kind"] == "FORBIDDEN_VALUE" and f["claim"]["value"] == rule["constraint"]:
                    findings.append(self._finding("RULE_VIOLATION", "%s has forbidden %s=%r" % (
                        f["claim"]["subject"], rule["predicate"], f["claim"]["value"]),
                        {"fact": f["item_id"], "rule": rule["rule_id"]}, branch=branch))
                if rule["kind"] == "IRREVERSIBLE" and f["superseded_by"]:
                    nxt = self.universe.fact(f["superseded_by"])
                    if f["claim"]["value"] == rule["constraint"] and nxt["claim"]["value"] != rule["constraint"]:
                        findings.append(self._finding("RULE_VIOLATION", "%s reversed irreversible %s=%r" % (
                            f["claim"]["subject"], rule["predicate"], rule["constraint"]),
                            {"fact": f["item_id"], "next": nxt["item_id"], "rule": rule["rule_id"]}, branch=branch))
        # 4 impossible order: a causal link whose cause is after its effect (should be refused at creation; re-checked)
        for l in self._load("links").values():
            c, e = events.get(l["cause"]), events.get(l["effect"])
            if c and e and c["event_time"] is not None and e["event_time"] is not None and l["kind"] != "PREVENTS" \
                    and c["event_time"] > e["event_time"]:
                findings.append(self._finding("IMPOSSIBLE_ORDER", "link %s: cause after effect" % l["link_id"],
                                              {"link": l["link_id"]}, branch=branch))
        # 5 knowledge before acquisition (via knowledge engine): an acquisition earlier than the world fact
        if self.knowledge is not None:
            for a in self.knowledge._load("acquisitions").values():
                if a["branch"] != branch or a["state"] == "DOES_NOT_KNOW":
                    continue
                wt = self.knowledge.world_truth(a["proposition"], a["at"], branch)
                if wt["status"] == "NOT_YET":
                    findings.append(self._finding("KNOWLEDGE_BEFORE_ACQUISITION",
                                                  "%s holds a proposition at t=%s before it is true (t=%s)" % (
                                                      a["character"], a["at"], wt["valid_from"]),
                                                  {"acquisition": a["acq_id"]}, branch=branch))
        stored = self._load("findings")
        for f in findings:
            stored[f["finding_id"]] = f
        self._save("findings", stored)
        return {"branch": branch, "findings": findings, "count": len(findings), "truth": "DERIVED_VIEW"}

    @staticmethod
    def _overlap(a, b):
        a0, a1 = a["valid_from"], a["valid_to"]
        b0, b1 = b["valid_from"], b["valid_to"]
        if a0 is None and a1 is None or b0 is None and b1 is None:
            return True  # unbounded validity overlaps everything known
        lo = max(x for x in (a0, b0) if x is not None) if (a0 is not None or b0 is not None) else None
        hi = min(x for x in (a1, b1) if x is not None) if (a1 is not None or b1 is not None) else None
        if lo is None or hi is None:
            return True
        return lo < hi

    # -- spatial ------------------------------------------------------------------
    def spatial(self, entity_id, kind, at=None):
        if kind not in SPATIAL_KINDS:
            raise CausalityError("unknown spatial kind %r" % (kind,))
        rels = [r for r in self.universe.relations_of(entity_id, kind) if
                (at is None or ((r["valid_from"] is None or r["valid_from"] <= at) and (r["valid_to"] is None or at < r["valid_to"])))]
        return {"entity": entity_id, "kind": kind, "relations": rels, "truth": "OBSERVATION" if rels else "UNKNOWN",
                "note": None if rels else "unknown geometry stays unknown"}

    # -- counterfactuals ------------------------------------------------------------
    def counterfactual_remove_event(self, event_id, reason, max_hops=8):
        """What if event X did not occur? Creates an isolated COUNTERFACTUAL branch,
        marks X as not-occurred there, and lists dependent events reachable via
        CAUSES/REQUIRES links as 'would not occur' (derived). MAIN is untouched."""
        ev = self._event(event_id)
        if ev["branch"] != MAIN:
            raise CausalityError("counterfactuals branch from MAIN events")
        br = self.universe.create_branch("COUNTERFACTUAL", "remove event %s: %s" % (event_id, reason))
        deps = self.effects_of(event_id, kinds=("CAUSES", "REQUIRES"), max_hops=max_hops)
        # record branch-local overrides in the counterfactual register (never in MAIN events)
        cfs = self._load("counterfactuals")
        cid = _id("cfx")
        cfs[cid] = {"cf_id": cid, "branch_id": br["branch_id"], "removed_event": event_id, "reason": reason,
                    "would_not_occur": [d["event"] for d in deps["effects"]], "propagation": deps["effects"],
                    "truth": "COUNTERFACTUAL", "recorded_at": _now()}
        self._save("counterfactuals", cfs)
        self.audit.append({"event": "COUNTERFACTUAL_CREATED", "universe_id": self.universe_id, "cf_id": cid,
                           "branch_id": br["branch_id"], "removed_event": event_id})
        return dict(cfs[cid])

    def event_occurred(self, event_id, branch=MAIN):
        ev = self._event(event_id)
        if branch == MAIN:
            return {"event": event_id, "branch": branch, "occurred": ev["occurred"], "truth": ev["truth"]}
        for cf in self._load("counterfactuals").values():
            if cf["branch_id"] == branch and (event_id == cf["removed_event"] or event_id in cf["would_not_occur"]):
                return {"event": event_id, "branch": branch, "occurred": False, "truth": "COUNTERFACTUAL",
                        "via": cf["cf_id"]}
        return {"event": event_id, "branch": branch, "occurred": ev["occurred"], "truth": "COUNTERFACTUAL"}
