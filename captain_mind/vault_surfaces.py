"""CM-02FV — Commander Vault Read Surfaces (data model only).

Structured, STRICTLY READ-ONLY views over the governed backend for
the future Commander Vault (CM-02F §201-202). No UI, no 3D, no
writes: every surface is a presentation of the same governed state —
"pretty UI cannot create permission" (§203) is enforced here by
construction, because these surfaces expose no mutators at all and
never touch the store. Truth is never upgraded in presentation: the
percentage firewall, HZ NOT_CONNECTED, degraded capabilities, open
blockers, failures and NEEDS_EBRAHIM items all survive into the view
exactly as canonical sources state them.
"""

VAULT_AUTHORITY_NOTE = ("VAULT != AUTHORITY: these surfaces present "
                        "governed state; nothing here grants, "
                        "implies, or transfers any permission "
                        "(CM-02F §203)")


class VaultSurfaces:
    """Read-only. Holds no state of its own and writes nothing."""

    def __init__(self, kernel):
        self.k = kernel

    # ---------------- rooms ----------------
    def command_room(self):
        fc = self.k.founder_commands
        return {"surface": "COMMAND_ROOM",
                "kill_switch_active": fc.kill_switch_active(),
                "active_constraints": fc.active_constraints(),
                "active_commands": [
                    {"command_id": c["command_id"],
                     "intent": c["normalized_intent"],
                     "status": c["status"],
                     "prohibitions": list(c["prohibitions"])}
                    for c in fc._d["commands"].values()
                    if c["status"] == "ACTIVE"],
                "authority_note": VAULT_AUTHORITY_NOTE}

    def mission_wall(self):
        ops = self.k.executive_ops
        port = ops.portfolio()
        open_blockers = [
            {"blocker_id": b["blocker_id"], "mission": b["mission"],
             "type": b["type"], "needs_ebrahim": b["needs_ebrahim"]}
            for b in ops._d["blockers"].values()
            if b["status"] == "OPEN"]
        walls = []
        for mid in self.k.missions._d["missions"]:
            pr = ops.progress(mid)
            walls.append({"mission": mid,
                          "percentage": pr["percentage"],
                          "percentage_note": pr.get("note")})
        return {"surface": "MISSION_WALL", "portfolio": port,
                "progress": walls, "open_blockers": open_blockers,
                "invariant": "BLOCKED != FAILED; percentages only "
                             "with a real denominator",
                "authority_note": VAULT_AUTHORITY_NOTE}

    def decision_desk(self):
        es = self.k.executive_state
        ops = self.k.executive_ops
        open_needs = [
            {"needs_id": n["needs_id"], "why": n["why"],
             "options": list(n["options"]),
             "captain_recommendation": n["captain_recommendation"],
             "default_if_no_decision": n["default_if_no_decision"]}
            for n in es._d["needs_ebrahim"].values()
            if n["status"] == "OPEN"]
        return {"surface": "DECISION_DESK",
                "open_needs_ebrahim": open_needs,
                "batches": es.decision_batch()["batches"],
                "open_decisions": [
                    {"decision_id": d["decision_id"],
                     "question": d["question"],
                     "status": d["status"]}
                    for d in ops._d["decisions"].values()
                    if d["status"] != "DECIDED"],
                "laundering_note": "a Captain recommendation shown "
                                   "here never becomes a founder "
                                   "decision (§263)",
                "authority_note": VAULT_AUTHORITY_NOTE}

    def research_lab(self):
        progs = getattr(self.k.discovery, "_d",
                        {"programs": {}})["programs"]
        return {"surface": "RESEARCH_LAB",
                "programs": [{"ref": f"program:{p}"} for p in progs],
                "authority_note": VAULT_AUTHORITY_NOTE}

    def capability_lab(self):
        reg = self.k.capability2e
        caps = [{"capability_id": c["capability_id"],
                 "name": c["name"],
                 "promotion_state": c["promotion_state"],
                 "trust_domain": c["trust_domain"]}
                for c in reg._d["capabilities"].values()]
        degraded = [c for c in caps
                    if c["promotion_state"] == "DEGRADED"]
        return {"surface": "CAPABILITY_LAB", "capabilities": caps,
                "degraded": degraded,
                "gaps": [{"ref": f"gap:{g}"} for g in reg._d["gaps"]],
                "best_by_task_class":
                    self.k.arena.best_by_task_class(),
                "degraded_never_hidden": True,
                "authority_note": VAULT_AUTHORITY_NOTE}

    def lions_room(self):
        from .capability_engine import HQ_LIONS, HZ_LIONS
        ops = self.k.executive_ops
        return {"surface": "SIXTEEN_LIONS",
                "master": "CAPTAIN COMMANDER (one Master Lion)",
                "hq_lions": list(HQ_LIONS),
                "hz_lions": list(HZ_LIONS),
                "hz_note": "HZ Lions are modeled roles only — "
                           "Hollywood Zero NOT CONNECTED",
                "delegations": [
                    {"delegation_id": d["delegation_id"],
                     "lion": d["lion"],
                     "authority": d["authority"],
                     "execution": d["execution"]}
                    for d in ops._d["delegations"].values()],
                "active_workers": ops._d["worker_count"],
                "authority_note": VAULT_AUTHORITY_NOTE}

    def companies_room(self):
        ops = self.k.executive_ops
        return {"surface": "COMPANIES",
                "companies": {n: dict(c) for n, c in
                              ops._d["companies"].items()},
                "law": "CENTRALIZED IP OWNERSHIP, DECENTRALIZED "
                       "BUSINESS OPERATIONS; no cross-company data "
                       "joins in this view or anywhere",
                "authority_note": VAULT_AUTHORITY_NOTE}

    def projects_room(self):
        ops = self.k.executive_ops
        return {"surface": "PROJECTS",
                "projects": {n: {"connection": p["connection"]}
                             for n, p in ops._d["projects"].items()},
                "truth_note": "connection states are canonical truth "
                              "vocabulary; nothing shown as CONNECTED "
                              "without being so",
                "authority_note": VAULT_AUTHORITY_NOTE}

    def risk_board(self):
        # risks live with strategy/mission layers; surface refs only
        return {"surface": "RISK_BOARD",
                "note": "risk objects surface by reference from "
                        "canonical registers; RISK != CERTAINTY",
                "authority_note": VAULT_AUTHORITY_NOTE}

    def opportunity_board(self):
        ops = self.k.executive_ops
        return {"surface": "OPPORTUNITY_BOARD",
                "opportunities": [
                    {"opportunity_id": o["opportunity_id"],
                     "description": o["description"],
                     "label": o["label"]}
                    for o in ops._d["opportunities"].values()],
                "label_note": "SPECULATIVE labels survive into the "
                              "view (§160)",
                "authority_note": VAULT_AUTHORITY_NOTE}

    def morning_brief_data(self):
        """Brief-SHAPED data without recording a brief (read-only:
        no snapshot, no brief log entry)."""
        es = self.k.executive_state
        view = es.reconstruct()
        overnight = es._d["last_execution_run"]
        return {"surface": "MORNING_BRIEF_DATA",
                "missions": view["missions"],
                "attention": es.attention_queue()["queue"],
                "i_need_from_you": es.decision_batch()["batches"],
                "overnight_truth": (
                    f"autonomous execution recorded: "
                    f"{overnight['description']}" if overnight else
                    "No autonomous execution occurred since the last "
                    "recorded run."),
                "authority_note": VAULT_AUTHORITY_NOTE}

    def canon_doorway(self):
        return {"surface": "CANON_VAULT_DOORWAY",
                "captain_body": "AWAITING APPROVED PRODUCTION ASSET",
                "captain_voice": "retains actual repository truth — "
                                 "no fake live voice",
                "canon_lock": "no capability may modify Captain's "
                              "canonical visual identity",
                "authority_note": VAULT_AUTHORITY_NOTE}

    def hz_doorway(self):
        state = self.k.executive_ops._d["projects"][
            "Hollywood Zero"]["connection"]
        return {"surface": "HOLLYWOOD_ZERO_DOORWAY",
                "state": state,
                "doorway": "LOCKED" if state != "CONNECTED"
                else "OPEN",
                "note": "a doorway rendered in a future Vault does "
                        "not create a connection; truth stays "
                        f"{state}",
                "authority_note": VAULT_AUTHORITY_NOTE}

    def full_vault(self):
        return {"vault": "COMMANDER_VAULT_DATA_MODEL",
                "built": "data surfaces only — no UI, no 3D "
                         "(CM-02F §201-202)",
                "surfaces": {
                    "command_room": self.command_room(),
                    "mission_wall": self.mission_wall(),
                    "decision_desk": self.decision_desk(),
                    "research_lab": self.research_lab(),
                    "capability_lab": self.capability_lab(),
                    "lions": self.lions_room(),
                    "companies": self.companies_room(),
                    "projects": self.projects_room(),
                    "risk_board": self.risk_board(),
                    "opportunity_board": self.opportunity_board(),
                    "morning_brief": self.morning_brief_data(),
                    "canon_doorway": self.canon_doorway(),
                    "hollywood_zero_doorway": self.hz_doorway()},
                "read_only": True,
                "authority_note": VAULT_AUTHORITY_NOTE}
