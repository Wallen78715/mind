"""M7 — VALUE OF INFORMATION · ASSUMPTION & UNCERTAINTY REGISTER · FOUNDER
TASTE MEMORY · CREATIVE SEARCH / DREAM ROOM · IDEA GENEALOGY & GRAVEYARD ·
SYNTHETIC AUDIENCE LAB · EXPLANATION (constitution §4.34-§4.40).

DERIVED (MIND/<uid>/). Proposal spaces are isolated: nothing here can reach
canon, and every artifact carries its class.

  Value of Information   an UNKNOWN linked to the decisions it could change:
                         MATERIAL (would change a decision) / IMMATERIAL /
                         UNKNOWN; acquisition is prioritised, certainty is not
                         pretended
  Assumption Register    explicit assumptions with invalidation triggers and a
                         per-area heatmap; no global certainty score exists
  Founder Taste Memory   patterns learned ONLY from decisions whose founder
                         statement verifies through the Authority adapter;
                         project-scoped; drift indicators; never a universal rule
  Dream Room             structurally distinct alternatives under named lenses in
                         an isolated PROPOSAL space; never canon, never preferred
  Idea Genealogy         ideas with parents, evolution, rejection reasons; a
                         rejected idea resurfacing is flagged, never silently revived
  Synthetic Audience     explicitly SYNTHETIC lenses over evidence the Mind already
                         holds (comprehension, surprise, memory load, character
                         confusion, world complexity, ending resolution)
  Explanation            one-line / detailed / forensic paths for a material
                         conclusion, built from recorded evidence ids
"""
import time
import uuid

from .ownership import GovernedStore, validate_universe_id

VOI_CLASSES = ("MATERIAL", "IMMATERIAL", "UNKNOWN")
UNCERTAINTY_AREAS = ("WORLD", "CHARACTER", "AUDIENCE", "PRODUCTION", "RIGHTS", "SCHEDULE", "EDITORIAL", "SOUND", "MUSIC")
TASTE_DIMENSIONS = ("TONE", "PACE", "VISUAL", "PERFORMANCE", "STRUCTURE", "SOUND", "MUSIC", "HUMOR", "VIOLENCE", "ROMANCE")
LENSES = ("CREATIVE_MAXIMUM", "BALANCED", "PRODUCTION_EFFICIENT", "STRANGER", "SIMPLER", "SCARIER", "FUNNIER",
          "INTIMATE", "EPIC", "NO_DIALOGUE", "NO_SCORE", "ONE_TAKE")
IDEA_STATES = ("PROPOSED", "EVOLVED", "REJECTED", "ADOPTED_BY_FOUNDER", "SUPERSEDED")
SYNTHETIC_LENSES = ("COMPREHENSION", "SURPRISE_STRUCTURE", "MEMORY_LOAD", "CHARACTER_CONFUSION", "WORLD_COMPLEXITY",
                    "ENDING_RESOLUTION")


class DecisionMindError(Exception):
    pass


class SourceRequired(DecisionMindError):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class DecisionMind:
    FILES = {"unknowns": "unknowns.json", "assumptions": "assumptions.json", "taste": "taste_memory.json",
             "dream": "dream_room.json", "ideas": "idea_genealogy.json", "explanations": "explanations.json"}

    def __init__(self, runtime_root, universe, knowledge, film, character, production, cross, audit,
                 authority_reader=None):
        self.universe = universe
        self.knowledge = knowledge
        self.film = film
        self.character = character
        self.production = production
        self.cross = cross
        self.authority_reader = authority_reader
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

    def _founder_verified(self, statement_id):
        if not statement_id or self.authority_reader is None:
            return False
        sts = self.authority_reader.statements()["statements"]
        return any(s.get("id") == statement_id and s.get("actor") == "EBRAHIM" for s in sts)

    # -- value of information (§4.34) ------------------------------------------------
    def register_unknown(self, question, area, decision_ids=(), acquisition="", provenance=None):
        if area not in UNCERTAINTY_AREAS:
            raise DecisionMindError("unknown uncertainty area %r" % (area,))
        if not provenance:
            self._refuse(SourceRequired, "UNKNOWN_PROVENANCE_REQUIRED", question=question,
                         reason="an UNKNOWN is Mind knowledge about a gap; it still needs provenance (MU-D13)")
        decisions = self.production._load("decisions")
        for d in decision_ids:
            if d not in decisions:
                raise DecisionMindError("unknown decision %s" % d)
        us = self._load("unknowns")
        uid = _id("unk")
        us[uid] = {"unknown_id": uid, "question": question, "area": area, "decisions": list(decision_ids),
                   "acquisition": acquisition, "provenance": provenance, "resolved": False, "resolution_evidence": [],
                   "truth": "UNKNOWN", "recorded_at": _now()}
        self._save("unknowns", us)
        return dict(us[uid])

    def resolve_unknown(self, unknown_id, evidence_id, provenance, answer):
        us = self._load("unknowns")
        if unknown_id not in us:
            raise DecisionMindError("unknown unknown %s" % unknown_id)
        self._need(evidence_id, provenance, "UNKNOWN_RESOLUTION_EVIDENCE_REQUIRED", unknown_id=unknown_id)
        us[unknown_id].update({"resolved": True, "answer": answer, "resolution_evidence": [evidence_id],
                               "truth": "OBSERVATION"})
        self._save("unknowns", us)
        return dict(us[unknown_id])

    def value_of_information(self):
        """Which unknowns could change an undecided decision? Prioritised by the
        number of open decisions and deadlines, without pretending certainty."""
        decisions = self.production._load("decisions")
        rows = []
        for u in self._load("unknowns").values():
            if u["resolved"]:
                continue
            open_ = [d for d in u["decisions"] if decisions.get(d, {}).get("state") in ("OPEN", "BLOCKED")]
            if not u["decisions"]:
                klass = "UNKNOWN"
            elif open_:
                klass = "MATERIAL"
            else:
                klass = "IMMATERIAL"
            deadline = min((decisions[d]["deadline"] for d in open_ if decisions[d]["deadline"] is not None), default=None)
            rows.append({"unknown_id": u["unknown_id"], "question": u["question"], "area": u["area"], "class": klass,
                         "open_decisions": open_, "earliest_deadline": deadline, "acquisition": u["acquisition"],
                         "truth": "INFERENCE" if klass != "UNKNOWN" else "UNKNOWN"})
        order = {"MATERIAL": 0, "UNKNOWN": 1, "IMMATERIAL": 2}
        rows.sort(key=lambda r: (order[r["class"]], -(len(r["open_decisions"])), r["earliest_deadline"] if r["earliest_deadline"] is not None else float("inf")))
        return {"unknowns": rows, "certainty_pretended": False, "truth": "DERIVED_VIEW",
                "note": "acquire information for MATERIAL unknowns first; nothing here resolves them"}

    # -- assumption & uncertainty register (§4.35) --------------------------------------
    def assume(self, statement, area, invalidation_triggers, provenance, depends_on_unknowns=()):
        if area not in UNCERTAINTY_AREAS:
            raise DecisionMindError("unknown uncertainty area %r" % (area,))
        if not invalidation_triggers:
            self._refuse(DecisionMindError, "ASSUMPTION_WITHOUT_INVALIDATION_TRIGGER", statement=statement,
                         reason="an assumption must say what would invalidate it")
        us = self._load("unknowns")
        for u in depends_on_unknowns:
            if u not in us:
                raise DecisionMindError("unknown unknown %s" % u)
        a = self._load("assumptions")
        aid = _id("asu")
        a[aid] = {"assumption_id": aid, "statement": statement, "area": area, "invalidation_triggers": list(invalidation_triggers),
                  "depends_on_unknowns": list(depends_on_unknowns), "provenance": provenance, "invalidated": False,
                  "invalidated_by": None, "truth": "HYPOTHESIS", "recorded_at": _now()}
        self._save("assumptions", a)
        return dict(a[aid])

    def invalidate(self, assumption_id, trigger, evidence_id, provenance):
        a = self._load("assumptions")
        if assumption_id not in a:
            raise DecisionMindError("unknown assumption %s" % assumption_id)
        self._need(evidence_id, provenance, "INVALIDATION_EVIDENCE_REQUIRED", assumption_id=assumption_id)
        a[assumption_id].update({"invalidated": True, "invalidated_by": {"trigger": trigger, "evidence": evidence_id},
                                 "truth": "CONFLICTED"})
        self._save("assumptions", a)
        return dict(a[assumption_id])

    def uncertainty_heatmap(self):
        """Per area: live assumptions, unresolved unknowns, invalidated assumptions.
        Deliberately no global certainty score."""
        heat = {ar: {"assumptions": 0, "unknowns": 0, "invalidated": 0} for ar in UNCERTAINTY_AREAS}
        for a in self._load("assumptions").values():
            heat[a["area"]]["invalidated" if a["invalidated"] else "assumptions"] += 1
        for u in self._load("unknowns").values():
            if not u["resolved"]:
                heat[u["area"]]["unknowns"] += 1
        return {"areas": heat, "global_score": None, "truth": "DERIVED_VIEW",
                "note": "counts per area; no fake global certainty score"}

    # -- founder taste memory (§4.36) -------------------------------------------------------
    def learn_taste(self, dimension, pattern, founder_statement_id, evidence_id, provenance, scene_ref=None):
        """Only from a verified founder-approved decision. Project-scoped."""
        if dimension not in TASTE_DIMENSIONS:
            raise DecisionMindError("unknown taste dimension %r" % (dimension,))
        self._need(evidence_id, provenance, "TASTE_EVIDENCE_REQUIRED", dimension=dimension)
        if not self._founder_verified(founder_statement_id):
            self._refuse(DecisionMindError, "TASTE_WITHOUT_FOUNDER_DECISION_REFUSED", dimension=dimension,
                         reason="taste memory learns only from verified founder-approved decisions")
        if scene_ref is not None:
            self.film.scene(scene_ref)
        t = self._load("taste")
        tid = _id("tst")
        t[tid] = {"taste_id": tid, "dimension": dimension, "pattern": pattern, "founder_statement_id": founder_statement_id,
                  "evidence_ids": [evidence_id], "provenance": provenance, "scene_ref": scene_ref,
                  "scope": "PROJECT:" + self.universe_id, "universal": False, "truth": "OBSERVATION", "recorded_at": _now()}
        self._save("taste", t)
        return dict(t[tid])

    def taste_profile(self):
        rows = sorted(self._load("taste").values(), key=lambda r: r["recorded_at"])
        by = {}
        for r in rows:
            by.setdefault(r["dimension"], []).append({"pattern": r["pattern"], "scene_ref": r["scene_ref"],
                                                     "founder_statement_id": r["founder_statement_id"]})
        drift = []
        for dim, pats in by.items():
            seen = {}
            for p in pats:
                seen.setdefault(p["pattern"], 0)
                seen[p["pattern"]] += 1
            if len(seen) > 1:
                drift.append({"dimension": dim, "patterns": seen, "truth": "INFERENCE",
                              "note": "more than one approved pattern; drift or deliberate variation — not decided here"})
        return {"scope": "PROJECT:" + self.universe_id, "dimensions": by, "drift_indicators": drift, "universal_rules": [],
                "truth": "DERIVED_VIEW" if rows else "UNKNOWN"}

    # -- creative search / dream room (§4.37) ----------------------------------------------------
    def dream(self, scene_ref, lens, alternative, provenance, structural_difference, evidence_id=None):
        self.film.scene(scene_ref)
        if lens not in LENSES:
            raise DecisionMindError("unknown lens %r" % (lens,))
        if not structural_difference:
            self._refuse(DecisionMindError, "DREAM_WITHOUT_STRUCTURAL_DIFFERENCE", scene_ref=scene_ref, lens=lens,
                         reason="alternatives must be structurally distinct, not restatements")
        d = self._load("dream")
        did = _id("drm")
        d[did] = {"dream_id": did, "scene_ref": scene_ref, "lens": lens, "alternative": alternative,
                  "structural_difference": structural_difference, "evidence_ids": [evidence_id] if evidence_id else [],
                  "provenance": provenance, "space": "ISOLATED_PROPOSAL_SPACE", "preferred": None, "truth": "PROPOSAL",
                  "recorded_at": _now()}
        self._save("dream", d)
        return dict(d[did])

    def dream_room(self, scene_ref):
        rows = sorted((d for d in self._load("dream").values() if d["scene_ref"] == scene_ref),
                      key=lambda d: (LENSES.index(d["lens"]), d["recorded_at"]))
        return {"scene_ref": scene_ref, "alternatives": rows, "lenses_covered": sorted({d["lens"] for d in rows}),
                "preferred": None, "space": "ISOLATED_PROPOSAL_SPACE", "truth": "PROPOSAL" if rows else "UNKNOWN",
                "note": "the room never prefers; approval belongs to the authority pathway"}

    # -- idea genealogy & graveyard (§4.38) -----------------------------------------------------
    def idea(self, title, summary, provenance, parents=(), source="", scene_ref=None):
        ideas = self._load("ideas")
        for p in parents:
            if p not in ideas:
                raise DecisionMindError("unknown parent idea %s" % p)
        if scene_ref is not None:
            self.film.scene(scene_ref)
        iid = _id("ide")
        ideas[iid] = {"idea_id": iid, "title": title, "summary": summary, "parents": list(parents), "source": source,
                      "scene_ref": scene_ref, "provenance": provenance, "state": "EVOLVED" if parents else "PROPOSED",
                      "rejection": None, "adoption_statement": None, "history": [{"state": "EVOLVED" if parents else "PROPOSED", "at": _now()}],
                      "truth": "PROPOSAL", "recorded_at": _now()}
        self._save("ideas", ideas)
        return dict(ideas[iid])

    def reject_idea(self, idea_id, reason, evidence_id, provenance, by="FOUNDER_OR_REVIEW"):
        ideas = self._load("ideas")
        if idea_id not in ideas:
            raise DecisionMindError("unknown idea %s" % idea_id)
        self._need(evidence_id, provenance, "REJECTION_EVIDENCE_REQUIRED", idea_id=idea_id)
        ideas[idea_id].update({"state": "REJECTED", "rejection": {"reason": reason, "evidence": evidence_id, "by": by}})
        ideas[idea_id]["history"].append({"state": "REJECTED", "at": _now(), "reason": reason})
        self._save("ideas", ideas)
        return dict(ideas[idea_id])

    def adopt_idea(self, idea_id, founder_statement_id):
        ideas = self._load("ideas")
        if idea_id not in ideas:
            raise DecisionMindError("unknown idea %s" % idea_id)
        if not self._founder_verified(founder_statement_id):
            self._refuse(DecisionMindError, "IDEA_ADOPTION_REFUSED", idea_id=idea_id,
                         reason="adoption is a verified founder act")
        ideas[idea_id].update({"state": "ADOPTED_BY_FOUNDER", "adoption_statement": founder_statement_id, "truth": "OBSERVATION"})
        ideas[idea_id]["history"].append({"state": "ADOPTED_BY_FOUNDER", "at": _now()})
        self._save("ideas", ideas)
        return dict(ideas[idea_id])

    def resurrection_check(self, title, summary):
        """A rejected idea returning under a new name is flagged, never silently revived."""
        words = {w for w in (title + " " + summary).lower().split() if len(w) > 3}
        hits = []
        for i in self._load("ideas").values():
            if i["state"] != "REJECTED":
                continue
            iw = {w for w in (i["title"] + " " + i["summary"]).lower().split() if len(w) > 3}
            overlap = len(words & iw) / float(len(words | iw) or 1)
            if i["title"].lower() == title.lower() or overlap >= 0.5:
                hits.append({"idea_id": i["idea_id"], "title": i["title"], "rejection": i["rejection"], "overlap": round(overlap, 2)})
        return {"title": title, "possible_resurrections": hits, "truth": "INFERENCE" if hits else "UNKNOWN",
                "note": "resurfacing a rejected idea requires the rejection to be revisited explicitly"}

    def genealogy(self, idea_id):
        ideas = self._load("ideas")
        if idea_id not in ideas:
            raise DecisionMindError("unknown idea %s" % idea_id)
        chain, cur = [], [idea_id]
        seen = set()
        while cur:
            nxt = []
            for c in cur:
                if c in seen:
                    continue
                seen.add(c)
                i = ideas[c]
                chain.append({"idea_id": c, "title": i["title"], "state": i["state"], "parents": i["parents"], "source": i["source"]})
                nxt += i["parents"]
            cur = nxt
        return {"idea_id": idea_id, "lineage": chain, "graveyard": [x for x in chain if x["state"] == "REJECTED"], "truth": "DERIVED_VIEW"}

    # -- synthetic audience lab (§4.39) ------------------------------------------------------------
    def synthetic_lens(self, lens, scene_ref=None, character_id=None):
        """Explicitly synthetic: the lens reads evidence the Mind already holds and
        reports structure, never a predicted human reaction."""
        if lens not in SYNTHETIC_LENSES:
            raise DecisionMindError("unknown synthetic lens %r" % (lens,))
        out = {"lens": lens, "synthetic": True, "truth": "CREATIVE_JUDGMENT",
               "note": "SYNTHETIC lens over recorded evidence; not a prediction of real audiences"}
        if lens == "MEMORY_LOAD":
            out["data"] = self.cross.information_load()
        elif lens == "CHARACTER_CONFUSION":
            names = {}
            for e in self.universe._load("entities").values():
                if e["kind"] == "CHARACTER":
                    for n in [e["display_name"]] + e["aliases"]:
                        names.setdefault(n, []).append(e["entity_id"])
            out["data"] = {"shared_names": {n: sorted(ids) for n, ids in sorted(names.items()) if len(ids) > 1},
                           "characters": sum(1 for e in self.universe._load("entities").values() if e["kind"] == "CHARACTER")}
        elif lens == "WORLD_COMPLEXITY":
            s = self.universe.summary()
            out["data"] = {"entities": s["entities"], "relations": s["relations"], "facts": s["facts"], "events": s["events"]}
        elif lens == "SURPRISE_STRUCTURE":
            secrets = self.knowledge._load("secrets")
            out["data"] = {"secrets": len(secrets), "reveals": sum(len(x["reveals"]) for x in secrets.values())}
        elif lens == "COMPREHENSION":
            qs = self.film._load("questions")
            scenes = sorted(self.film._load("scenes").values(), key=lambda x: x["screen_order"])
            last = scenes[-1]["scene_ref"] if scenes else None
            states = {q: self.film.question_state(q, last)["state"] for q in qs} if last else {}
            out["data"] = {"questions": states}
        elif lens == "ENDING_RESOLUTION":
            qs = self.film._load("questions")
            scenes = sorted(self.film._load("scenes").values(), key=lambda x: x["screen_order"])
            last = scenes[-1]["scene_ref"] if scenes else None
            states = [self.film.question_state(q, last)["state"] for q in qs] if last else []
            out["data"] = {"open_at_end": states.count("OPEN"), "answered": states.count("ANSWERED"),
                           "intentionally_unresolved": states.count("INTENTIONALLY_UNRESOLVED"), "abandoned": states.count("ABANDONED")}
        return out

    # -- explanation / why / why-not (§4.40) --------------------------------------------------------
    def explain(self, conclusion, evidence_ids, one_line, detailed, truth_class, why_not=()):
        if not evidence_ids:
            self._refuse(SourceRequired, "EXPLANATION_WITHOUT_EVIDENCE", conclusion=conclusion)
        if truth_class in ("FACT", "CANON"):
            self._refuse(DecisionMindError, "EXPLANATION_CANNOT_ASSIGN_CANON", conclusion=conclusion)
        ex = self._load("explanations")
        eid = _id("xpl")
        ex[eid] = {"explanation_id": eid, "conclusion": conclusion, "one_line": one_line, "detailed": detailed,
                   "forensic": [{"evidence_id": e} for e in evidence_ids], "why_not": list(why_not), "truth": truth_class,
                   "recorded_at": _now()}
        self._save("explanations", ex)
        return dict(ex[eid])

    def explanation(self, explanation_id, depth="one_line"):
        ex = self._load("explanations").get(explanation_id)
        if ex is None:
            raise DecisionMindError("unknown explanation %s" % explanation_id)
        if depth not in ("one_line", "detailed", "forensic"):
            raise DecisionMindError("depth must be one_line/detailed/forensic")
        return {"explanation_id": explanation_id, "conclusion": ex["conclusion"], "truth": ex["truth"],
                "text": ex[depth] if depth != "forensic" else None, "forensic": ex["forensic"] if depth == "forensic" else None,
                "why_not": ex["why_not"] if depth != "one_line" else None}
