"""CM-02F — Executive State, Situation, Attention, Briefing.

EXECUTIVE_STATE is a reconstructed VIEW over canonical sources —
never a second truth database; snapshots may go stale and canonical
evidence always wins. Change is not importance and importance grants
no execution permission. Attention is a bounded budget: a flood of
low-value events cannot bury one critical decision, nothing gets to
call itself CRITICAL without evidence, and old unresolved important
items do not vanish under new noise. Briefs stay truthful under
compression: limitations, blockers, uncertainty and required
decisions survive summarization, and Captain never claims overnight
work that no recorded run performed.
"""
import time
import uuid

IMPORTANCE_INPUTS = ("mission_impact", "deadline", "risk",
                     "irreversibility", "authority", "dependency",
                     "financial_exposure", "privacy_security",
                     "child_impact", "strategic_value",
                     "founder_preference", "uncertainty")

BRIEF_MODES = ("MORNING", "ON_DEMAND", "MISSION", "COMPANY",
               "PROJECT", "DECISION", "RISK", "WEEKLY",
               "CHANGE_SINCE_LAST")


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class ExecutiveError(Exception):
    pass


class ExecutiveState:
    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json(
            "executive_state.json",
            {"snapshots": [], "attention": {}, "needs_ebrahim": {},
             "briefs": [], "last_execution_run": None})

    def _persist(self):
        self.store.write_json("executive_state.json", self._d)

    # ---------------- reconstruction (§010-015) ----------------
    def reconstruct(self):
        """References into canonical sources — not copies of domain
        truth."""
        missions = self.k.missions._d["missions"] \
            if hasattr(self.k.missions, "_d") else {}
        caps = self.k.capability2e._d["capabilities"]
        view = {
            "missions": [{"ref": f"mission:{m}",
                          "state": v["status"], "title": v["title"]}
                         for m, v in missions.items()],
            "capabilities": [{"ref": f"capability:{c}",
                              "promotion_state": v["promotion_state"]}
                             for c, v in caps.items()],
            "capability_gaps": [{"ref": f"gap:{g}"}
                                for g in
                                self.k.capability2e._d["gaps"]],
            "research": [{"ref": f"program:{p}"}
                         for p in getattr(
                             self.k.discovery, "_d",
                             {"programs": {}})["programs"]],
            "needs_ebrahim": list(self._d["needs_ebrahim"]),
            "attention_items": list(self._d["attention"]),
            "source_of_truth_note": "reconstructed VIEW — canonical "
                                    "evidence wins over any snapshot",
            "at": _now()}
        return view

    def snapshot(self):
        v = self.reconstruct()
        sid = _id("snap")
        self._d["snapshots"].append(
            {"snapshot_id": sid, "version": len(
                self._d["snapshots"]) + 1, "view": v, "at": _now(),
             "staleness_note": "snapshot may be stale; canonical "
                               "evidence wins (§015)"})
        self._persist()
        return dict(self._d["snapshots"][-1])

    def change_since(self, older_sid=None):
        """§017-018: deltas between snapshots; change != importance."""
        snaps = self._d["snapshots"]
        if len(snaps) < 2 and older_sid is None:
            return {"changes": [], "note": "insufficient snapshots"}
        old = next((s for s in snaps
                    if s["snapshot_id"] == older_sid), snaps[-2])
        new = snaps[-1]
        changes = []
        om = {m["ref"]: m["state"] for m in old["view"]["missions"]}
        for m in new["view"]["missions"]:
            if m["ref"] not in om:
                changes.append({"what": m["ref"], "change": "NEW"})
            elif om[m["ref"]] != m["state"]:
                changes.append({"what": m["ref"],
                                "change": f"{om[m['ref']]} -> "
                                          f"{m['state']}"})
        oc = {c["ref"]: c["promotion_state"]
              for c in old["view"]["capabilities"]}
        for c in new["view"]["capabilities"]:
            if oc.get(c["ref"]) not in (None, c["promotion_state"]):
                changes.append({"what": c["ref"],
                                "change": f"{oc[c['ref']]} -> "
                                          f"{c['promotion_state']}"})
        return {"changes": changes,
                "note": "CHANGE != IMPORTANCE: not every delta "
                        "deserves Ebrahim's attention (§018)"}

    def importance(self, factors):
        """§019-020: multi-dimensional; importance grants nothing."""
        for f in factors:
            if f not in IMPORTANCE_INPUTS:
                raise ExecutiveError(f"unknown importance input '{f}'")
        high = [f for f, v in factors.items() if v == "HIGH"]
        level = "CRITICAL" if ("child_impact" in high or
                               "irreversibility" in high or
                               len(high) >= 3) else \
                "MATERIAL" if high else "ROUTINE"
        return {"level": level, "high_factors": high,
                "authority_note": "IMPORTANCE != AUTHORITY: an "
                                  "important item grants no execution "
                                  "permission (§020)"}

    def situation(self):
        """§016: where are we / what changed / what matters / what is
        uncertain / what can happen next."""
        snap = self.snapshot()
        delta = self.change_since()
        active = [m for m in snap["view"]["missions"]
                  if m["state"] == "ACTIVE"]
        blocked = [m for m in snap["view"]["missions"]
                   if "BLOCKED" in m["state"]]
        return {"where_are_we": {"missions": len(
            snap["view"]["missions"]), "active": len(active),
            "blocked": len(blocked)},
            "what_changed": delta["changes"],
            "what_matters": [a for a in
                             self._d["attention"].values()
                             if a["level"] in ("CRITICAL",
                                               "MATERIAL")],
            "what_is_uncertain": "every claim carries its own "
                                 "evidence/truth state at source",
            "what_can_happen_next": "eligible safe work continues; "
                                    "material items await Ebrahim"}

    # ---------------- attention (§063-067) ----------------
    def raise_attention(self, item, level, evidence_id=None,
                        claimed_by="CAPTAIN"):
        """§067 manipulation firewall: a tool/provider/agent cannot
        label itself CRITICAL without evidence."""
        if level == "CRITICAL" and claimed_by != "CAPTAIN":
            if not evidence_id:
                level = "UNVERIFIED_CLAIM"
            else:
                self.k.world.evidence(evidence_id)
        aid = _id("att")
        self._d["attention"][aid] = {
            "attention_id": aid, "item": item, "level": level,
            "claimed_by": claimed_by, "evidence": evidence_id,
            "resolved": False, "raised_at": _now()}
        self._persist()
        return dict(self._d["attention"][aid])

    def attention_queue(self, budget=5):
        """§064-066: bounded budget; priority order; a flood of noise
        cannot bury a critical item; old unresolved items persist."""
        rank = {"CRITICAL": 0, "MATERIAL": 1, "ROUTINE": 2,
                "UNVERIFIED_CLAIM": 3, "NOISE": 4}
        items = [a for a in self._d["attention"].values()
                 if not a["resolved"]]
        items.sort(key=lambda a: (rank.get(a["level"], 5),
                                  a["raised_at"]))
        return {"queue": [dict(a) for a in items[:budget]],
                "suppressed_noise": max(0, len(items) - budget),
                "decay_note": "old unresolved important items do not "
                              "disappear because new events arrived "
                              "(§065)"}

    def resolve_attention(self, aid):
        a = self._d["attention"].get(aid)
        if a:
            a["resolved"] = True
            self._persist()
        return dict(a) if a else None

    # ---------------- NEEDS_EBRAHIM + batching (§059-062) -------------
    def needs_ebrahim(self, why, decision_required, options,
                      recommendation, evidence_id, risks=(),
                      reversibility="UNKNOWN", deadline=None,
                      default_if_no_decision="WAIT",
                      continue_meanwhile="safe reversible preparation",
                      batch_key=None):
        self.k.world.evidence(evidence_id)
        if "do nothing" not in [o.lower() for o in options]:
            options = list(options) + ["do nothing"]
        nid = _id("needs")
        self._d["needs_ebrahim"][nid] = {
            "needs_id": nid, "why": why,
            "decision_required": decision_required,
            "deadline": deadline, "options": list(options),
            "captain_recommendation": recommendation,
            "recommendation_note": "evidence-backed recommendation — "
                                   "not neutral sludge, not a founder "
                                   "decision (§171, §263)",
            "evidence": evidence_id, "risks": list(risks),
            "reversibility": reversibility,
            "default_if_no_decision": default_if_no_decision,
            "captain_continues_meanwhile": continue_meanwhile,
            "batch_key": batch_key, "status": "OPEN", "at": _now()}
        self._persist()
        return dict(self._d["needs_ebrahim"][nid])

    def decision_batch(self):
        """§061-062: related decisions batched; interruptions
        minimized."""
        batches = {}
        for n in self._d["needs_ebrahim"].values():
            if n["status"] != "OPEN":
                continue
            batches.setdefault(n["batch_key"] or "UNBATCHED",
                               []).append(n["needs_id"])
        return {"batches": batches,
                "interruptions": len(batches),
                "note": "one founder session per batch, not one per "
                        "item"}

    def close_needs(self, nid, ebrahim_choice, statement_id):
        n = self._d["needs_ebrahim"].get(nid)
        if not n:
            raise ExecutiveError("unknown needs item")
        st = [s for s in self.k.authority.statements()
              if s["id"] == statement_id and s["actor"] == "EBRAHIM"
              and s["type"].startswith("EBRAHIM_")]
        if not st:
            raise ExecutiveError(
                "DECISION LAUNDERING REFUSED: closing a NEEDS_EBRAHIM "
                "item requires a founder (EBRAHIM_*) statement — a "
                "Captain recommendation, system policy or capability "
                "result cannot become the founder decision (§263-264)")
        n.update({"status": "DECIDED", "ebrahim_choice": ebrahim_choice,
                  "statement_id": statement_id,
                  "obeyed": True,
                  "override_note": ("founder chose against Captain's "
                                    "recommendation — recorded, obeyed"
                                    if ebrahim_choice !=
                                    n["captain_recommendation"]
                                    else None)})
        self._persist()
        return dict(n)

    # ---------------- briefs (§068-077) ----------------
    def record_execution_run(self, description):
        self._d["last_execution_run"] = {"description": description,
                                         "at": _now()}
        self._persist()

    def brief(self, mode="ON_DEMAND", handled=(), completed=(),
              failed=(), risks=(), opportunities=(),
              capability_research=(), recommend=()):
        if mode not in BRIEF_MODES:
            raise ExecutiveError(f"unknown brief mode '{mode}'")
        snap = self.snapshot()
        delta = self.change_since()
        queue = self.attention_queue()
        batch = self.decision_batch()
        overnight = self._d["last_execution_run"]
        b = {
            "brief_id": _id("brief"), "mode": mode,
            "greeting": "GOOD MORNING, EBRAHIM." if mode == "MORNING"
            else None,
            "since_last": delta["changes"],
            "completed": list(completed),
            "active": [m for m in snap["view"]["missions"]
                       if m["state"] == "ACTIVE"],
            "blocked": [m for m in snap["view"]["missions"]
                        if "BLOCKED" in m["state"]],
            "i_handled": list(handled),
            "failed": list(failed),
            "overnight_truth": (
                f"autonomous execution recorded: "
                f"{overnight['description']}" if overnight else
                "No autonomous execution occurred since the last "
                "recorded run."),
            "i_need_from_you": batch["batches"],
            "risks": list(risks),
            "opportunities": list(opportunities),
            "capability_research": list(capability_research),
            "today_i_recommend": list(recommend),
            "attention": queue["queue"],
            "uncertainty_note": "unknowns and contradictions surface; "
                                "compression never upgrades truth "
                                "(§267)",
            "priority_note": "not sorted by recency (§076)",
            "at": _now()}
        self._d["briefs"].append({"brief_id": b["brief_id"],
                                  "mode": mode, "at": b["at"]})
        self._persist()
        self.k.audit.append({"event": "EXECUTIVE_BRIEF",
                             "mode": mode, "id": b["brief_id"]})
        return b

    def compress(self, brief, max_items=3):
        """§072/§268-270: concise but truth-preserving — limitations,
        blockers, uncertainty and required decisions survive."""
        return {"mode": brief["mode"],
                "top_changes": brief["since_last"][:max_items],
                "blocked": brief["blocked"],           # never dropped
                "failed": brief["failed"],             # never dropped
                "i_need_from_you": brief["i_need_from_you"],
                "uncertainty_note": brief["uncertainty_note"],
                "compression_note": "failures, blockers, decisions "
                                    "and uncertainty are preserved "
                                    "under compression; optimism and "
                                    "pessimism both refused"}
