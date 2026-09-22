"""X1 — CROSS-ENGINE INTELLIGENCE (emergent capabilities, §093/§154).

None of these exist in the specification. Each became possible only because
U2 (knowledge on the story clock), M1 (audience on the screen clock, scenes
with both clocks) and M2 (lines, emotions with causes) now share ids and
clocks. Each is a fold over existing evidence; nothing is inferred beyond what
the underlying engines already classify, and nothing is written.

  audience_lead        "What does the audience know that Alex doesn't, right now?"
                       for every proposition the audience has learned by a scene
  information_load     propositions the audience learns per scene (screen order)
  scene_knowledge_audit
                       every line in a scene with an attached claim, checked
                       against the speaker's U2 state at the scene's story time
  emotion_cause_check  emotional transitions whose stated cause is a proposition
                       the character cannot hold at that time
"""

CAPABILITY_TRUTH = "DERIVED_VIEW"


class CrossChecks:
    def __init__(self, universe, knowledge, film, character):
        self.universe = universe
        self.knowledge = knowledge
        self.film = film
        self.character = character

    def audience_lead(self, character_id, scene_ref):
        s = self.film.scene(scene_ref)
        self.universe.entity(character_id)
        if s["story_time"] is None:
            return {"scene_ref": scene_ref, "character": character_id, "lead": [], "truth": "UNKNOWN",
                    "note": "scene story time unknown; character knowledge cannot be placed"}
        known = {}
        for a in self.film._load("audience").values():
            if a["screen_order"] <= s["screen_order"]:
                known[self.knowledge._pkey(a["proposition"])] = a["proposition"]
        lead, shared = [], []
        for key, p in sorted(known.items()):
            st = self.knowledge.state_of(character_id, p, s["story_time"], s["branch"])["state"]
            world = self.knowledge.world_truth(p, s["story_time"], s["branch"])
            row = {"proposition": p, "character_state": st, "world": world["status"]}
            if st in ("DOES_NOT_KNOW", "FALSE_BELIEF", "SUSPECTS"):
                # FINAL CLOSURE: an information lead is not automatically dramatic irony. Each lead row carries the verdict
                # of THE one irony predicate (KnowledgeEngine.irony_basis; the audience holds p by construction) so every
                # surface that calls a lead "irony" agrees with knowledge_gap and dramatic_irony_at_scene.
                row["irony_established"], row["irony_reason"] = self.knowledge.irony_basis(world, "KNOWS")
                lead.append(row)
            else:
                shared.append(row)
        return {"scene_ref": scene_ref, "character": character_id, "lead": lead, "shared": shared,
                "truth": CAPABILITY_TRUTH, "note": "audience by screen order vs character by story time"}

    def information_load(self):
        scenes = sorted(self.film._load("scenes").values(), key=lambda s: s["screen_order"])
        aud = list(self.film._load("audience").values())
        seen = set()
        out = []
        for s in scenes:
            new = []
            for a in sorted((a for a in aud if a["scene_ref"] == s["scene_ref"]), key=lambda a: a["recorded_at"]):
                k = self.knowledge._pkey(a["proposition"])
                if k not in seen:
                    seen.add(k)
                    new.append(a["proposition"])
            out.append({"scene_ref": s["scene_ref"], "screen_order": s["screen_order"], "new_propositions": new,
                        "count": len(new)})
        return {"scenes": out, "total": len(seen), "truth": CAPABILITY_TRUTH,
                "note": "counts of first audience exposure per scene; no judgement of 'too much'"}

    def scene_knowledge_audit(self, scene_ref):
        s = self.film.scene(scene_ref)
        lines = [l for l in self.character._load("dialogue").values() if l["scene_ref"] == scene_ref]
        rows = []
        for l in sorted(lines, key=lambda l: l["recorded_at"]):
            for p in l.get("claims") or []:
                r = self.character.says_vs_knows(l["line_id"], p)
                rows.append({"line_id": l["line_id"], "character": l["character"], "claim": p,
                             "verdict": r["verdict"], "speaker_state": r.get("speaker_state"), "truth": r["truth"]})
        flagged = [r for r in rows if r["verdict"] in ("UNSUPPORTED_CLAIM", "POSSIBLE_LIE_OR_ERROR")]
        return {"scene_ref": scene_ref, "checked": rows, "flagged": flagged, "story_time": s["story_time"],
                "truth": CAPABILITY_TRUTH if s["story_time"] is not None else "UNKNOWN",
                "note": "flags are analysis: a lie may be intentional; an unsupported claim may be a missing path"}

    # X2 — heading clock consistency (possible only now that ingestion keeps headings
    # and anchoring puts scenes on the story clock)
    HEADING_RELATIONS = {"CONTINUOUS": "SAME", "SAME": "SAME", "SAME TIME": "SAME", "MOMENTS LATER": "AFTER",
                         "LATER": "AFTER", "MINUTES LATER": "AFTER", "HOURS LATER": "AFTER", "THE NEXT DAY": "AFTER",
                         "NEXT DAY": "AFTER", "DAYS LATER": "AFTER", "WEEKS LATER": "AFTER", "YEARS LATER": "AFTER",
                         "EARLIER": "BEFORE", "FLASHBACK": "BEFORE", "BEFORE": "BEFORE"}

    def heading_clock_consistency(self, tolerance=0.0):
        """Scene headings such as 'CONTINUOUS' / 'LATER' / 'EARLIER' imply an
        order on the story clock relative to the previous scene in screen order.
        Where BOTH scenes are anchored, compare; where either is UNKNOWN, say so.
        Findings carry both scenes' evidence; nothing is repaired."""
        scenes = sorted(self.film._load("scenes").values(), key=lambda s: s["screen_order"])
        rows, findings = [], []
        for prev, cur in zip(scenes, scenes[1:]):
            heading = (cur.get("heading") or "").upper()
            tod = heading.rsplit(" - ", 1)[1].strip() if " - " in heading else ""
            relation = self.HEADING_RELATIONS.get(tod)
            if relation is None:
                continue
            a, b = prev["story_time"], cur["story_time"]
            if a is None or b is None:
                rows.append({"from": prev["scene_ref"], "to": cur["scene_ref"], "heading_relation": relation,
                             "status": "UNKNOWN", "note": "one or both scenes are not anchored on the story clock"})
                continue
            ok = {"SAME": abs(b - a) <= tolerance, "AFTER": b > a, "BEFORE": b < a}[relation]
            row = {"from": prev["scene_ref"], "to": cur["scene_ref"], "heading_relation": relation,
                   "story_times": [a, b], "status": "CONSISTENT" if ok else "CONTRADICTION",
                   "evidence": [prev["provenance"].get("source_id"), cur["provenance"].get("source_id")]
                   + [h["evidence_id"] for h in prev.get("story_time_history", []) + cur.get("story_time_history", [])]}
            rows.append(row)
            if not ok:
                findings.append(dict(row, kind="HEADING_VS_ANCHOR", truth="INFERENCE", repaired=False))
        return {"checked": rows, "findings": findings, "truth": CAPABILITY_TRUTH if rows else "UNKNOWN",
                "note": "heading words are source evidence about order; anchors are evidence about time; disagreement is reported, not resolved"}

    def emotion_cause_check(self, character_id):
        rows = []
        for e in self.character._load("emotion").values():
            if e["character"] != character_id or not e.get("cause_proposition") or e["story_time"] is None:
                continue
            st = self.knowledge.state_of(character_id, e["cause_proposition"], e["story_time"])["state"]
            if st in ("DOES_NOT_KNOW",):
                rows.append({"emotion_id": e["emotion_id"], "scene_ref": e["scene_ref"], "state": e["state"],
                             "cause": e["cause_proposition"], "character_state": st, "truth": "INFERENCE",
                             "finding": "EMOTION_CAUSED_BY_UNHELD_KNOWLEDGE"})
        return {"character": character_id, "findings": rows, "truth": CAPABILITY_TRUTH,
                "note": "a character reacting to something they have no path to know; possible source gap"}
