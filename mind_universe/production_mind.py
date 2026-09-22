"""M6 — CONTINUITY DETECTIVE · CREATIVE FRICTION · IMPOSSIBLE MOVIE ·
CONSTRAINT/THEOREM LAYER · BLAST RADIUS · DECISION INTELLIGENCE
(constitution §4.28-§4.33).

DERIVED (MIND/<uid>/). Reads everything below it; writes none of it. Findings
are explained with evidence and never repaired.

  Continuity Detective   folds U2 (knowledge), U3 (world contradictions), M3
                         (screen geography) and M2 (dialogue) plus tracked
                         continuity attributes (costume, hair, props, weather,
                         time) into one evidence-backed report
  Creative Friction      collisions between a creative intent and production
                         truth (physical, rights, assets, schedule, cost,
                         capability) recorded from evidence; capability truth is
                         read from the Capability read adapter, never asserted
  Impossible Movie       hard requirements in FORMAL domains only (time, location,
                         availability, possession, rights, dependency, capability,
                         resource, rule); minimal contradiction set explained;
                         taste requirements are refused as constraints
  Constraint/Theorem     the formal checker behind the above; nothing outside the
                         formal domains is ever "proven"
  Blast Radius           proposed change → affected scenes / character states /
                         shots / assets / post / music / rights / schedule /
                         review decisions via the film causal graph
  Decision Intelligence  decisions with dependencies, deadline, reversibility,
                         option value, regret exposure, consequences, blocked-by
"""
from mind_universe.film_mind import FilmMindError
import itertools
import time
import uuid

from .ownership import GovernedStore, validate_universe_id

CONTINUITY_ATTRIBUTES = ("COSTUME", "HAIR", "PROP", "WEATHER", "TIME_OF_DAY", "INJURY", "LOCATION")
FRICTION_DOMAINS = ("PHYSICAL", "RIGHTS", "ASSETS", "SCHEDULE", "COST", "CAPABILITY")
FORMAL_DOMAINS = ("TIME", "LOCATION", "AVAILABILITY", "POSSESSION", "RIGHTS", "DEPENDENCY", "CAPABILITY", "RESOURCE", "RULE")
TASTE_MARKERS = ("TASTE", "BEAUTIFUL", "BETTER", "FEEL", "TONE", "STYLE", "EMOTION", "AESTHETIC")
REVERSIBILITY = ("REVERSIBLE", "COSTLY_TO_REVERSE", "IRREVERSIBLE", "UNKNOWN")
DECISION_STATES = ("OPEN", "BLOCKED", "DECIDED", "DEFERRED", "SUPERSEDED")


class ProductionMindError(Exception):
    pass


class SourceRequired(ProductionMindError):
    pass


class NotFormal(ProductionMindError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class ProductionMind:
    FILES = {"continuity": "continuity_attrs.json", "continuity_findings": "continuity_findings.json",
             "frictions": "creative_frictions.json", "requirements": "hard_requirements.json",
             "decisions": "decisions.json"}

    def __init__(self, runtime_root, universe, knowledge, causality, film, character, staging, camera, editorial,
                 audit, capability_reader=None):
        self.universe = universe
        self.knowledge = knowledge
        self.causality = causality
        self.film = film
        self.character = character
        self.staging = staging
        self.camera = camera
        self.editorial = editorial
        self.capability_reader = capability_reader
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
        self.store = GovernedStore(runtime_root, "MIND", self.universe_id, audit)

    def _load(self, k):
        return self.store.read_json(self.FILES[k], {})

    def _save(self, k, d):
        self.store.write_json(self.FILES[k], d)

    def _refuse(self, exc, event, **kw):
        self.audit.append({"event": event, "universe_id": self.universe_id, **kw})
        raise exc("%s: %s" % (event, kw))

    def _need(self, evidence_id, provenance, event, **kw):
        if not evidence_id or not provenance:
            self._refuse(SourceRequired, event, **kw)

    # -- continuity detective (§4.28) ---------------------------------------------------
    def observe_attribute(self, subject_id, scene_ref, attribute, value, evidence_id, provenance):
        self.universe.entity(subject_id)
        s = self.film.scene(scene_ref)
        if attribute not in CONTINUITY_ATTRIBUTES:
            raise ProductionMindError("unknown continuity attribute %r" % (attribute,))
        self._need(evidence_id, provenance, "CONTINUITY_SOURCE_REQUIRED", subject=subject_id, attribute=attribute)
        ca = self._load("continuity")
        oid = _id("cty")
        ca[oid] = {"obs_id": oid, "subject": subject_id, "scene_ref": scene_ref, "screen_order": s["screen_order"],
                   "story_time": s["story_time"], "attribute": attribute, "value": value, "evidence_ids": [evidence_id],
                   "provenance": provenance, "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("continuity", ca)
        return dict(ca[oid])

    def continuity_report(self, character_ids=(), propositions=()):
        """Every continuity finding the Mind can support, each with evidence. Never repairs."""
        findings = []
        # 1 tracked attributes: same subject, consecutive story-time scenes, value changes without an intervening event
        # MU-REHEARSAL-02 finding (same class as MU-D31): observe_attribute() snapshots story_time at record
        # time, which is always None on the ONLY supported ingest-then-anchor workflow. Resolve live from the
        # scene instead of trusting the stored snapshot, so an attribute change is found however long after
        # (and however correctly) its scenes were anchored.
        live_time = {}
        attrs = []
        for a in self._load("continuity").values():
            ref = a["scene_ref"]
            if ref not in live_time:
                # MU-PRODUCTION-01 finding: a draft supersession can REMOVE a scene that continuity
                # observations still reference. Such an observation is unplaceable, not a crash — it is
                # treated exactly like an unanchored scene (no story time, so no adjacency can be computed).
                # Before this, a single removed scene made continuity_report raise, which took down the
                # Executive Briefing and the production desk after any draft import.
                try:
                    live_time[ref] = self.film.scene(ref)["story_time"]
                except FilmMindError:   # MIND-NEXT-02: a missing/retired scene reads as unknown time; a corrupt store propagates
                    live_time[ref] = None
            t = live_time[ref]
            if t is not None:
                attrs.append(a)
        by = {}
        for a in attrs:
            by.setdefault((a["subject"], a["attribute"]), []).append(a)
        events = [e for e in self.universe._load("events").values()]
        for (subj, attr), rows in by.items():
            rows.sort(key=lambda r: (live_time[r["scene_ref"]], r["screen_order"]))
            for x, y in zip(rows, rows[1:]):
                if x["value"] != y["value"]:
                    xt, yt = live_time[x["scene_ref"]], live_time[y["scene_ref"]]
                    between = [e for e in events if subj in e["participants"] and e["event_time"] is not None
                               and xt <= e["event_time"] <= yt]
                    findings.append({"finding_id": _id("cfd"), "kind": "ATTRIBUTE_CHANGE_" + ("EXPLAINED" if between else "UNEXPLAINED"),
                                     "subject": subj, "attribute": attr, "from": x["value"], "to": y["value"],
                                     "from_scene": x["scene_ref"], "to_scene": y["scene_ref"],
                                     "evidence": x["evidence_ids"] + y["evidence_ids"],
                                     "explained_by": [e["event_id"] for e in between], "truth": "INFERENCE", "repaired": False})
        # 2 world contradictions (U3) — evidence-backed, includes KNOWLEDGE_BEFORE_ACQUISITION
        for f in self.causality.detect_contradictions(character_ids=character_ids)["findings"]:
            findings.append({"finding_id": f["finding_id"], "kind": "WORLD_" + f["kind"], "evidence": f["evidence"],
                             "explanation": f["explanation"], "truth": "INFERENCE", "repaired": False})
        # 3 screen geography (M3)
        for g in self.staging.geography_continuity()["findings"]:
            findings.append({"finding_id": g["finding_id"], "kind": g["kind"], "evidence": g["evidence"],
                             "character": g["character"], "from_scene": g["from_scene"], "to_scene": g["to_scene"],
                             "truth": g["truth"], "repaired": False})
        # 4 dialogue vs knowledge (M2 says-vs-knows over lines with claims)
        for l in self.character._load("dialogue").values():
            for p in l.get("claims") or []:
                r = self.character.says_vs_knows(l["line_id"], p)
                if r["verdict"] in ("UNSUPPORTED_CLAIM", "POSSIBLE_LIE_OR_ERROR"):
                    findings.append({"finding_id": _id("cfd"), "kind": "DIALOGUE_" + r["verdict"], "line_id": l["line_id"],
                                     "character": l["character"], "scene_ref": l["scene_ref"], "claim": p,
                                     "evidence": l["evidence_ids"], "truth": "INFERENCE", "repaired": False,
                                     "note": "may be an intentional lie"})
        stored = self._load("continuity_findings")
        for f in findings:
            stored[f["finding_id"]] = f
        self._save("continuity_findings", stored)
        return {"findings": findings, "count": len(findings), "truth": "DERIVED_VIEW",
                "note": "explained with evidence; nothing repaired; canon untouched"}

    # -- creative friction (§4.29) -------------------------------------------------------
    def friction(self, intent, domain, collision, evidence_id, provenance, scene_ref=None, capability_id=None):
        if domain not in FRICTION_DOMAINS:
            raise ProductionMindError("unknown friction domain %r" % (domain,))
        if scene_ref is not None:
            self.film.scene(scene_ref)
        self._need(evidence_id, provenance, "FRICTION_SOURCE_REQUIRED", domain=domain)
        cap_truth = None
        if domain == "CAPABILITY":
            if not capability_id or self.capability_reader is None:
                self._refuse(ProductionMindError, "CAPABILITY_TRUTH_REQUIRED", domain=domain,
                             reason="capability friction must cite a capability read from the registry")
            cap = self.capability_reader.truth(capability_id)
            if cap["truth"] == "UNKNOWN":
                self._refuse(ProductionMindError, "CAPABILITY_UNKNOWN", capability_id=capability_id,
                             reason="capability not in the registry; capability truth is never asserted by the Mind")
            cap_truth = {"capability_id": capability_id, "state": cap["state"], "truth": "OBSERVATION",
                         "source": cap["source"]}
        fr = self._load("frictions")
        fid = _id("frx")
        fr[fid] = {"friction_id": fid, "intent": intent, "domain": domain, "collision": collision, "scene_ref": scene_ref,
                   "capability": cap_truth, "evidence_ids": [evidence_id], "provenance": provenance,
                   "truth": "INFERENCE", "resolved": False, "recorded_at": _now()}
        self._save("frictions", fr)
        return dict(fr[fid])

    def frictions(self, scene_ref=None):
        rows = [f for f in self._load("frictions").values() if scene_ref is None or f["scene_ref"] == scene_ref]
        return {"frictions": sorted(rows, key=lambda f: f["recorded_at"]), "truth": "DERIVED_VIEW" if rows else "UNKNOWN"}

    # -- constraint / theorem layer (§4.31) + impossible movie (§4.30) ------------------------
    def require(self, label, domain, subject, predicate, value, evidence_id, provenance, hard=True):
        """A hard requirement in a FORMAL domain: (subject, predicate) must equal value.
        Requirements phrased as taste are refused."""
        if domain not in FORMAL_DOMAINS:
            self._refuse(NotFormal, "NON_FORMAL_CONSTRAINT_REFUSED", label=label, domain=domain,
                         reason="formal reasoning applies only to formal domains")
        text = " ".join(str(x) for x in (label, predicate, value)).upper()
        if any(m in text for m in TASTE_MARKERS):
            self._refuse(NotFormal, "TASTE_AS_CONSTRAINT_REFUSED", label=label,
                         reason="hard-constraint math never proves taste")
        self._need(evidence_id, provenance, "REQUIREMENT_SOURCE_REQUIRED", label=label)
        rq = self._load("requirements")
        rid = _id("req")
        rq[rid] = {"req_id": rid, "label": label, "domain": domain, "subject": subject, "predicate": predicate,
                   "value": value, "hard": bool(hard), "evidence_ids": [evidence_id], "provenance": provenance,
                   "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("requirements", rq)
        return dict(rq[rid])

    def impossible(self):
        """Minimal contradiction sets among hard requirements: two hard requirements
        on the same (subject, predicate) with different values, or a requirement
        contradicting a current CANON/FACT world value. Explained, never resolved."""
        reqs = [r for r in self._load("requirements").values() if r["hard"]]
        sets = []
        by = {}
        for r in reqs:
            by.setdefault((r["subject"], r["predicate"]), []).append(r)
        for key, rows in by.items():
            for a, b in itertools.combinations(rows, 2):
                if a["value"] != b["value"]:
                    sets.append({"kind": "REQUIREMENT_VS_REQUIREMENT", "subject": key[0], "predicate": key[1],
                                 "minimal_set": [a["req_id"], b["req_id"]], "values": [a["value"], b["value"]],
                                 "domains": sorted({a["domain"], b["domain"]}), "evidence": a["evidence_ids"] + b["evidence_ids"],
                                 "truth": "INFERENCE"})
        canon = [f for f in self.universe._load("facts").values() if f["truth"] in ("CANON", "FACT")
                 and f["branch"] == "main" and f["superseded_at"] is None]
        for r in reqs:
            for f in canon:
                if f["claim"]["subject"] == r["subject"] and f["claim"]["predicate"] == r["predicate"] \
                        and f["claim"]["value"] != r["value"]:
                    sets.append({"kind": "REQUIREMENT_VS_WORLD_" + f["truth"], "subject": r["subject"], "predicate": r["predicate"],
                                 "minimal_set": [r["req_id"], f["item_id"]], "values": [r["value"], f["claim"]["value"]],
                                 "domains": [r["domain"]], "evidence": r["evidence_ids"] + f["evidence_ids"], "truth": "INFERENCE"})
        return {"contradiction_sets": sets, "impossible": bool(sets), "truth": "DERIVED_VIEW",
                "note": "formal domains only; a contradiction set is explained, never resolved by the Mind"}

    # -- blast radius (§4.32) -----------------------------------------------------------------
    def blast_radius(self, node_id, max_hops=6):
        """Propagate a proposed change through the film causal graph; bucket the
        affected nodes by kind. Nothing is changed."""
        br = self.film.what_breaks_if_removed(node_id, max_hops=max_hops)
        buckets = {"scenes": [], "character_states": [], "shots": [], "assets": [], "sound": [], "music": [],
                   "world_facts": [], "story_events": [], "creative_decisions": [], "audience_knowledge": [], "other": []}
        kind_map = {"SCENE": "scenes", "CHARACTER_STATE": "character_states", "SHOT": "shots", "ASSET": "assets",
                    "SOUND_ELEMENT": "sound", "MUSIC_CUE": "music", "WORLD_FACT": "world_facts", "STORY_EVENT": "story_events",
                    "CREATIVE_DECISION": "creative_decisions", "AUDIENCE_KNOWLEDGE": "audience_knowledge"}
        for b in br["breaks"]:
            kind = b["node"].split(":", 1)[0]
            buckets[kind_map.get(kind, "other")].append(b)
        cues = self._load("requirements")
        rights = [r for r in cues.values() if r["domain"] == "RIGHTS" and node_id.endswith(str(r["subject"]))]
        decisions = [d for d in self._load("decisions").values() if node_id in d.get("depends_on", [])]
        return {"change": node_id, "affected": buckets, "count": br["count"], "rights_requirements": [r["req_id"] for r in rights],
                "review_decisions": [d["decision_id"] for d in decisions], "truth": "DERIVED_VIEW",
                "note": "propagated along evidence-backed dependencies only; nothing changed"}

    # -- decision intelligence (§4.33) ---------------------------------------------------------------
    def decision(self, title, depends_on=(), deadline=None, reversibility="UNKNOWN", option_value=None,
                 regret_exposure=None, consequences=(), evidence_id=None, provenance=None):
        if reversibility not in REVERSIBILITY:
            raise ProductionMindError("unknown reversibility %r" % (reversibility,))
        if not provenance:
            self._refuse(SourceRequired, "DECISION_PROVENANCE_REQUIRED", title=title,
                         reason="a decision is Mind knowledge; KNOWLEDGE REQUIRES PROVENANCE (MU-D13)")
        nodes = self.film._load("nodes")
        did = _id("dec")

        def _create(decisions):
            for d in depends_on:
                if d not in nodes and d not in decisions:
                    raise ProductionMindError("unknown dependency %s" % d)
            blocked_by = [d for d in depends_on if d in decisions and decisions[d]["state"] not in ("DECIDED",)]
            decisions[did] = {"decision_id": did, "title": title, "depends_on": list(depends_on), "deadline": deadline,
                              "reversibility": reversibility, "option_value": option_value, "regret_exposure": regret_exposure,
                              "consequences": list(consequences), "state": "BLOCKED" if blocked_by else "OPEN",
                              "blocked_by": blocked_by, "evidence_ids": [evidence_id] if evidence_id else [],
                              "provenance": provenance, "decided_by": None, "truth": "PROPOSAL", "recorded_at": _now()}
            return dict(decisions[did])
        # dependency/blocked state is evaluated and written under the namespace lock (no lost or double decisions)
        return self.store.mutate(self.FILES["decisions"], _create)

    # FINAL CLOSURE row 22 (PRE-EXTERNAL §009/§013 default law; no conflict with canon, a narrowing): a decision originates
    # only from an explicit founder choice — a statement filed by the founder AND of a founder statement type. The
    # authority model lets the founder actor file CAPABILITY_RESULT / SYSTEM_POLICY / CAPTAIN_RECOMMENDATION, and decide()
    # checked the actor alone, so model, system or captain output filed under the founder's name decided (reproduced).
    # The set is canon's own FOUNDER_ONLY vocabulary, declared here because the M0 firewall keeps mind_universe free of
    # captain_mind; a test pins the two equal. All five founder types decide, exactly as canon did; whether a PREFERENCE
    # should carry decision authority is surfaced as an open Founder question, not decided here.
    # Design ADOPTED from the preserved proposal of the unobserved execution (incident-pre01) after reproduction under
    # observation; the code is re-written under observation.
    FOUNDER_DECISION_STATEMENT_TYPES = frozenset({"EBRAHIM_INSTRUCTION", "EBRAHIM_PREFERENCE", "EBRAHIM_APPROVAL",
                                                  "EBRAHIM_REJECTION", "EBRAHIM_REVOCATION"})

    def decide(self, decision_id, founder_statement_id, authority_reader):
        """Deciding is a founder act: verified through the read-only Authority adapter — the statement must be the
        founder's AND of a founder statement type. Model output, system policy and recommendations never decide."""
        sts = authority_reader.statements()["statements"] if authority_reader is not None else []
        matched = [s for s in sts if s.get("id") == founder_statement_id and s.get("actor") == "EBRAHIM"]
        authorised = any(s.get("type") in self.FOUNDER_DECISION_STATEMENT_TYPES for s in matched)
        decided_type = next((s.get("type") for s in matched if s.get("type") in self.FOUNDER_DECISION_STATEMENT_TYPES), None)
        refusal = ("a %s is not a decision even when filed under the founder; only a founder statement of a founder type "
                   "decides" % matched[0].get("type")) if matched and not authorised else "only a verified founder statement decides"

        def _decide(decisions):
            d = decisions.get(decision_id)
            if d is None:
                raise ProductionMindError("unknown decision %s" % decision_id)
            if d["state"] == "DECIDED":
                self._refuse(ProductionMindError, "DECISION_ALREADY_DECIDED", decision_id=decision_id, decided_by=d["decided_by"])
            if d["blocked_by"]:
                self._refuse(ProductionMindError, "DECISION_BLOCKED", decision_id=decision_id, blocked_by=d["blocked_by"])
            if not authorised:
                self._refuse(ProductionMindError, "DECISION_AUTHORITY_REFUSED", decision_id=decision_id, reason=refusal)
            d["state"] = "DECIDED"; d["decided_by"] = founder_statement_id; d["decided_by_type"] = decided_type; d["truth"] = "OBSERVATION"
            for other in decisions.values():          # unblock dependents
                if decision_id in other["blocked_by"]:
                    other["blocked_by"] = [b for b in other["blocked_by"] if b != decision_id]
                    if not other["blocked_by"] and other["state"] == "BLOCKED":
                        other["state"] = "OPEN"
            return dict(d)
        # check-then-act (blocked? already decided? authorised?) and the write happen under one lock: no double decision
        return self.store.mutate(self.FILES["decisions"], _decide)

    def decisions_report(self, now=None):
        rows = sorted(self._load("decisions").values(), key=lambda d: d["recorded_at"])
        for d in rows:
            d["overdue"] = bool(d["deadline"] is not None and now is not None and d["state"] in ("OPEN", "BLOCKED")
                                and now > d["deadline"])
        return {"decisions": rows, "blocked": [d["decision_id"] for d in rows if d["state"] == "BLOCKED"],
                "overdue": [d["decision_id"] for d in rows if d["overdue"]], "truth": "DERIVED_VIEW" if rows else "UNKNOWN"}
