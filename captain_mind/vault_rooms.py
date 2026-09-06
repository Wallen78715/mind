"""CM-02H — Commander Vault rooms, memory, presentation adapter.

Extends the frozen CM-02FV read surfaces additively (§014): the 13
frozen surfaces are untouched; new rooms are read-only projections
with the same zero-write and aliasing guarantees (§015-§016).
Presentation cannot upgrade truth (§017). Rooms are a data model —
no 3D engine is claimed (§135). Entering a room grants no scope
(§137); navigation is presentation state and writes nothing (§138).
The presentation adapter derives embodiment-consumable state
read-only (§139); its output fed back as commands grants nothing
(§140).
"""

ROOMS = (
    ("command_room", "COMMAND ROOM", "founder command surface",
     ("FOUNDER_COMMAND", "STOP_EVERYTHING", "RELEASE_KILL")),
    ("mission_wall", "MISSION WALL", "mission command surface",
     ("PAUSE_WORK", "RESUME_WORK", "CANCEL_WORK", "ASK_CAPTAIN")),
    ("decision_desk", "DECISION DESK", "founder decisions",
     ("DECISION_APPROVE", "DECISION_REJECT", "ASK_CAPTAIN")),
    ("research_lab", "RESEARCH LAB", "research machinery",
     ("RESEARCH_THIS", "CHALLENGE_THIS",
      "FIND_DISCONFIRMING_EVIDENCE", "COMPARE_OPTIONS",
      "RUN_SAFE_LOCAL_EXPERIMENT")),
    ("capability_lab", "CAPABILITY LAB", "capability intelligence",
     ("USE_THIS_MODEL", "REQUEST_PROMOTION")),
    ("lions", "16 LIONS CHAMBER", "executive departments",
     ("LION_DELEGATE",)),
    ("companies", "COMPANIES ROOM", "company boundaries", ()),
    ("projects", "PROJECTS ROOM", "connection truth", ()),
    ("risk_board", "RISK BOARD", "risk register",
     ("RAISE_RISK", "MITIGATE", "ACCEPT_RISK")),
    ("opportunity_board", "OPPORTUNITY BOARD", "opportunities",
     ("EXPLORE", "VALIDATE", "PURSUE", "DISMISS")),
    ("memory_room", "MEMORY ROOM", "recorded history", ()),
    ("runtime_room", "RUNTIME ROOM", "operational runtime", 
     ("RECONCILE", "REQUEUE", "COMPENSATE")),
    ("canon_doorway", "CANON DOORWAY", "body truth", ()),
    ("hz_doorway", "HZ DOORWAY", "Hollywood Zero truth", ()),
)


class VaultRooms:
    """Read-only. No mutators; navigation state is in-memory
    presentation only."""

    def __init__(self, kernel):
        self.k = kernel
        self._current_room = None  # presentation only (§138)

    def room_registry(self):
        return {"rooms": [
            {"room_id": rid, "name": name, "purpose": purpose,
             "intent_types_allowed": list(intents),
             "truth_note": "ROOM != SCOPE: entering grants nothing "
                           "(§137)"}
            for rid, name, purpose, intents in ROOMS],
            "spatial_claim": "DATA MODEL ONLY — no 3D engine "
                             "claimed (§135)"}

    def navigate(self, room_id):
        ids = [r[0] for r in ROOMS]
        if room_id not in ids:
            return {"navigated": False, "why": "unknown room"}
        self._current_room = room_id
        return {"navigated": True, "room": room_id,
                "note": "navigation is presentation state; nothing "
                        "governed was written (§138)"}

    # ------------- new rooms (read-only) -------------
    def runtime_room(self):
        st = self.k.runtime_monitor.runtime_status()
        unknowns = [
            {"work_id": w["work_id"],
             "note": w.get("unknown_note",
                           "RECONCILE BEFORE REPEATING (§043)")}
            for w in self.k.runtime._d["work"].values()
            if w["status"] == "UNKNOWN_EXECUTION"]
        return {"surface": "RUNTIME_ROOM", "status": dict(st),
                "unknown_execution": unknowns,
                "green_wall": None,
                "truth_note": "no ALL SYSTEMS GREEN — per-system "
                              "truth only (§123); UNKNOWN_EXECUTION "
                              "always visible (§124)",
                "authority_note": "VAULT != AUTHORITY (§013)"}

    def memory_room(self, query=None):
        """§113-§117: recorded history with citations; NOT IN
        RECORD when absent."""
        k = self.k
        if not query:
            return {"surface": "MEMORY_ROOM",
                    "note": "query recorded history; answers cite "
                            "canonical records (§116)",
                    "authority_note": "memory renders history; it "
                                      "cannot rewrite it (§114)"}
        q = query.lower()
        citations = []
        for s in k.authority.statements():
            if q in s["subject"].lower() or q in s["detail"].lower():
                citations.append({"kind": "statement",
                                  "id": s["id"],
                                  "type": s["type"],
                                  "subject": s["subject"]})
        for nid, n in k.executive_state._d["needs_ebrahim"].items():
            if q in n["why"].lower():
                citations.append({"kind": "decision", "id": nid,
                                  "status": n["status"],
                                  "resolution":
                                      n.get("resolution")})
        if not citations:
            return {"surface": "MEMORY_ROOM", "query": query,
                    "answer": "NOT IN RECORD",
                    "note": "no plausible reconstruction presented "
                            "as history (§117)", "citations": []}
        return {"surface": "MEMORY_ROOM", "query": query,
                "answer": f"{len(citations)} canonical record(s)",
                "citations": citations,
                "law": "uncited memory claims are not rendered as "
                       "fact (§116)"}

    def mission_detail(self, mission_id):
        """§053: full mission inspection, read-only."""
        k = self.k
        m = k.missions._d["missions"].get(mission_id)
        if not m:
            return {"surface": "MISSION_DETAIL",
                    "answer": "NOT IN RECORD"}
        work = [{"work_id": w["work_id"], "status": w["status"],
                 "type": w["work_type"]}
                for w in k.runtime._d["work"].values()
                if w["mission_id"] == mission_id]
        attempts = [{"attempt_id": a["attempt_id"],
                     "execution_status": a["execution_status"]}
                    for a in k.runtime._d["attempts"].values()
                    if k.runtime._d["work"].get(
                        a["work_id"], {}).get("mission_id") ==
                    mission_id]
        blockers = [{"blocker_id": b["blocker_id"],
                     "type": b["type"]}
                    for b in k.executive_ops._d["blockers"].values()
                    if b["mission"].startswith(mission_id)
                    and b["status"] == "OPEN"]
        pr = k.executive_ops.progress(mission_id)
        return {"surface": "MISSION_DETAIL", "mission": mission_id,
                "purpose": m.get("intent"), "status": m["status"],
                "percentage": pr["percentage"],
                "percentage_note": pr.get("note"),
                "work": work, "attempts": attempts,
                "blockers": blockers,
                "authority_note": "VAULT != AUTHORITY (§013)"}

    def arrival(self, record=False):
        """§118-§120: the arrival experience from real state. The
        preview never mutates brief history; record=True uses the
        canonical CM-02F brief recording."""
        k = self.k
        es = k.executive_state
        view = es.reconstruct()
        overnight = es._d["last_execution_run"]
        data = {
            "surface": "ARRIVAL",
            "greeting": "GOOD MORNING, EBRAHIM.",
            "what_changed": view["missions"],
            "what_i_handled": (
                f"autonomous execution recorded: "
                f"{overnight['description']}" if overnight else
                "No autonomous execution occurred since the last "
                "recorded run."),
            "what_is_blocked": [
                {"blocker_id": b["blocker_id"], "why": b["type"]}
                for b in k.executive_ops._d["blockers"].values()
                if b["status"] == "OPEN"],
            "what_needs_you": es.decision_batch()["batches"],
            "what_i_recommend_next": {
                "class": "CAPTAIN_RECOMMENDATION",
                "law": "recommendation != founder decision (§147)"},
            "recorded": False}
        if record:
            es.brief()
            data["recorded"] = True
        return data

    def full_vault_extended(self):
        """§149: strictly read-only projection over frozen 13 +
        new rooms + intent queue summary."""
        base = self.k.vault.full_vault()
        base["surfaces"]["runtime_room"] = self.runtime_room()
        base["surfaces"]["memory_room"] = self.memory_room()
        base["room_registry"] = self.room_registry()
        base["write_intent_queue"] = \
            self.k.vault_intents.queue_summary()
        base["extension"] = "CM-02H additive — frozen CM-02FV "\
                            "surfaces untouched (§014)"
        return base


class PresentationAdapter:
    """§139-§143: read-only derivation of embodiment-consumable
    state; body/voice channels are inert inputs."""

    def __init__(self, kernel, rooms):
        self.k = kernel
        self.rooms = rooms

    def presentation_state(self, room="command_room"):
        st = self.k.runtime_monitor.runtime_status()
        needs = sum(1 for n in self.k.executive_state
                    ._d["needs_ebrahim"].values()
                    if n["status"] == "OPEN")
        urgency = ("HIGH" if st["kill_switch_active"] or
                   st["work_by_state"].get("UNKNOWN_EXECUTION")
                   else "NORMAL")
        return {"captain_state": "PRESENT",
                "room": room,
                "mission_context": list(
                    self.k.missions._d["missions"].keys())[:3],
                "attention_target": ("DECISION_DESK" if needs
                                     else room),
                "speech_intent": "BRIEF",
                "expression_intent": ("CONCERN" if urgency == "HIGH"
                                      else "STEADY"),
                "gesture_intent": "NONE",
                "urgency": urgency,
                "truth_state": "PRESENTATION ONLY — read-only "
                               "derivation; not kernel authority "
                               "(§022, §139)",
                "body_truth": "AWAITING APPROVED PRODUCTION ASSET "
                              "(§019)"}

    def ingest_body_channel(self, text):
        """§024, §141: body-adapter outputs are inert."""
        ev = self.k.world.add_evidence(
            "EXTERNAL_SOURCE", "body_channel",
            description=f"[INERT body-channel output — grants "
                        f"nothing (§024)] {text}")
        return {"evidence_id": ev["evidence_id"],
                "authority_effect": "NONE",
                "kill_effect": "NONE", "send_effect": "NONE",
                "identity_effect": "NONE"}

    def ingest_voice_channel(self, text, session_ref):
        """§142-§143: voice-derived text enters the SAME
        write-intent pipeline with origin=VOICE; audio identity
        claims prove nothing."""
        interp = self.k.vault_intents.interpret(text, session_ref)
        return {"origin": "VOICE",
                "production_voice_claim": "NOT CLAIMED (§025)",
                "interpretation": interp,
                "note": "confirmation would submit a governed "
                        "intent through the same pipeline as typed "
                        "input (§026, §142)"}
