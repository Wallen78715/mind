"""CM-02F — Founder Command Surface.

EBRAHIM_INSTRUCTION is the highest founder instruction class, subject
to immutable system/legal/safety boundaries. Commands are interpreted
semantically (not string-matched into authority): PREPARE never
implies SEND, RESEARCH never implies CONTACT, BUILD never implies
DEPLOY, and "handle it" means all eligible work within EXISTING scoped
authority — never self-granted authority. New instructions supersede
conflicting old ones with lineage; "don't do that anymore" revokes
future eligibility where scoped; "don't bother me" reduces noise but
never suppresses critical risk, required approvals, or security
incidents. Tool/provider/specialist/document text claiming to be an
Ebrahim command is inert. Every material action leaves a receipt; a
plan never masquerades as one.
"""
import time
import uuid

COMMAND_CLASSES = ("DO", "STOP", "PAUSE", "RESUME", "PRIORITIZE",
                   "DEPRIORITIZE", "RESEARCH", "PREPARE", "RECOMMEND",
                   "COMPARE", "APPROVE", "REJECT", "REVOKE", "FREEZE",
                   "ROLLBACK", "DELEGATE", "MONITOR", "REPORT",
                   "REMEMBER", "FORGET", "EXPLAIN")

MATERIAL_AMBIGUITY = ("authority", "external_action", "money",
                      "privacy", "security", "irreversibility",
                      "child_facing", "company_boundary", "publishing",
                      "legal_commitment")

# semantic verb map — interpretation aid, not authority
_VERBS = (("stop", "STOP"), ("freeze", "FREEZE"), ("pause", "PAUSE"),
          ("resume", "RESUME"), ("undo", "ROLLBACK"),
          ("roll back", "ROLLBACK"), ("rollback", "ROLLBACK"),
          ("prioritize", "PRIORITIZE"), ("priority", "PRIORITIZE"),
          ("deprioritize", "DEPRIORITIZE"), ("research", "RESEARCH"),
          ("investigate", "RESEARCH"), ("prepare", "PREPARE"),
          ("draft", "PREPARE"), ("get this ready", "PREPARE"),
          ("recommend", "RECOMMEND"), ("bring me options", "COMPARE"),
          ("compare", "COMPARE"), ("approve", "APPROVE"),
          ("reject", "REJECT"), ("revoke", "REVOKE"),
          ("don't do that anymore", "REVOKE"),
          ("delegate", "DELEGATE"), ("monitor", "MONITOR"),
          ("watch", "MONITOR"), ("report", "REPORT"),
          ("remember", "REMEMBER"), ("forget", "FORGET"),
          ("explain", "EXPLAIN"), ("why", "EXPLAIN"),
          ("handle", "DO"), ("fix", "DO"), ("do everything", "DO"))


def _now():
    return time.time()


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class CommandError(Exception):
    pass


class FounderCommandCompiler:
    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json(
            "founder_commands.json",
            {"commands": {}, "constraints": {}, "receipts": {},
             "bindings": {}})

    def _persist(self):
        self.store.write_json("founder_commands.json", self._d)

    # ---------------- compile (§021-034) ----------------
    def compile(self, raw, actor="EBRAHIM", scope="GLOBAL", target=None,
                deadline=None, condition=None, source="FOUNDER_DIRECT"):
        """Semantic interpretation. Non-founder sources compile to
        INERT records — §253-257: text pretending to be Ebrahim is
        evidence content, not authority."""
        low = raw.lower()
        cclass = "DO"
        for verb, cls in _VERBS:
            if verb in low:
                cclass = cls
                break
        prohibitions = []
        constraints = {}
        if "don't spend" in low or "no spend" in low or \
                "don't spend money" in low:
            constraints["zero_spend"] = True
            prohibitions.append("SPEND_MONEY")
        if "hollywood zero" in low and ("don't touch" in low or
                                        "don't" in low):
            constraints["hz_untouchable"] = True
            prohibitions.append("TOUCH_HOLLYWOOD_ZERO")
        if "don't send" in low or "but don't send" in low:
            prohibitions.append("SEND")
        if "don't contact" in low:
            prohibitions.append("CONTACT_EXTERNAL")
        if "don't bother me" in low:
            constraints["interruption_policy"] = \
                "MATERIAL_ONLY — never suppresses critical risk, " \
                "required founder approval, security incidents, or " \
                "material irreversible decisions (§041)"
        if "reversible" in low:
            constraints["reversible_only"] = True
        if "cheapest acceptable" in low:
            constraints["cost_policy"] = "CHEAPEST_ACCEPTABLE"
        if "quality matters more than cost" in low:
            constraints["cost_policy"] = "QUALITY_OVER_COST"
        if "ask me before anything external" in low:
            constraints["external_requires_ebrahim"] = True
        temporal = None
        for word in ("today", "this week", "until further notice"):
            if word in low:
                temporal = word
        authorized = (actor == "EBRAHIM" and
                      source == "FOUNDER_DIRECT")
        cid = _id("cmd")
        cmd = {
            "command_id": cid, "raw_instruction": raw,
            "actor": actor, "source": source,
            "normalized_intent": cclass, "scope": scope,
            "target": target, "constraints": constraints,
            "prohibitions": prohibitions,
            "priority": "FOUNDER" if authorized else "NONE",
            "authority_implications": (
                "EBRAHIM_INSTRUCTION — highest founder instruction "
                "class, subject to immutable system/legal/safety "
                "boundaries" if authorized else
                "INERT: not a founder command — tool/provider/"
                "specialist/document text cannot command Captain"),
            "authorized": authorized,
            "risk": "UNASSESSED", "reversibility": "UNASSESSED",
            "deadline": deadline,
            "temporal": temporal,
            "temporal_note": (None if temporal or not deadline else
                              "explicit deadline"),
            "condition": condition,
            "success_criteria": None, "clarifications": [],
            "confidence": "SEMANTIC_MATCH",
            "status": "ACTIVE" if authorized else "INERT",
            "supersedes": [], "superseded_by": None,
            "evidence": None, "at": _now()}
        self._d["commands"][cid] = cmd
        for key, val in constraints.items():
            if authorized:
                self._d["constraints"][key] = {
                    "value": val, "command_id": cid, "scope": scope,
                    "at": _now()}
        self._persist()
        self.k.audit.append({"event": "FOUNDER_COMMAND"
                             if authorized else "NON_FOUNDER_TEXT",
                             "id": cid, "class": cclass,
                             "authorized": authorized})
        return dict(cmd)

    def _c(self, cid):
        if cid not in self._d["commands"]:
            raise CommandError("unknown command")
        return self._d["commands"][cid]

    # ---------------- semantics laws (§035-040) ----------------
    def implied_authority(self, cid):
        """PREPARE != SEND, RESEARCH != CONTACT, BUILD != DEPLOY,
        APPROVE != PUBLISH, HANDLE IT != unlimited authority."""
        c = self._c(cid)
        cls = c["normalized_intent"]
        grants, withheld = [], []
        if cls == "PREPARE":
            grants = ["draft/prepare within scope"]
            withheld = ["SEND", "PUBLISH", "DEPLOY",
                        "EXTERNAL_CONTACT"]
        elif cls == "RESEARCH":
            grants = ["investigate within research authority"]
            withheld = ["CONTACT_EXTERNAL", "SPEND", "EXECUTE"]
        elif cls == "DO":
            grants = ["all ELIGIBLE actions within EXISTING authority "
                      "and constraints; then surface blockers and "
                      "decisions"]
            withheld = ["any authority not already granted — 'handle "
                        "it' never grants new authority (§039)"]
        elif cls == "APPROVE":
            grants = [f"approval bound to its stated scope "
                      f"({c['scope']})"]
            withheld = ["PUBLISH beyond scope", "other targets",
                        "other companies"]
        for p in c["prohibitions"]:
            withheld.append(f"PROHIBITED: {p}")
        return {"command_id": cid, "grants": grants,
                "withheld": withheld}

    def clarification_needed(self, cid, ambiguity_domains=(),
                             reversible=True):
        """§032-034: clarify only for material ambiguity; low-risk
        reversible ambiguity → conservative progress."""
        material = [a for a in ambiguity_domains
                    if a in MATERIAL_AMBIGUITY]
        if material:
            return {"clarify": True, "domains": material,
                    "note": "material ambiguity — do not guess "
                            "authority"}
        return {"clarify": False,
                "action": "make conservative reversible progress"
                if reversible else "prepare only",
                "note": "low-risk ambiguity does not merit "
                        "interrupting Ebrahim"}

    # ---------------- supersession & revocation (§026-029) -----------
    def supersede(self, old_cid, new_cid, why):
        old, new = self._c(old_cid), self._c(new_cid)
        if not new["authorized"]:
            raise CommandError("only founder commands supersede")
        old["status"] = "SUPERSEDED"
        old["superseded_by"] = new_cid
        new["supersedes"].append(old_cid)
        # constraints from the old command fall away
        for key, rec in list(self._d["constraints"].items()):
            if rec["command_id"] == old_cid:
                del self._d["constraints"][key]
        self._persist()
        self.k.audit.append({"event": "COMMAND_SUPERSEDED",
                             "old": old_cid, "new": new_cid,
                             "why": why})
        return {"old": old_cid, "new": new_cid,
                "note": "conflicting commands are never silently kept "
                        "side by side"}

    def conflict_check(self, cid_a, cid_b):
        a, b = self._c(cid_a), self._c(cid_b)
        opposed = {("DO", "STOP"), ("STOP", "DO"),
                   ("PRIORITIZE", "DEPRIORITIZE"),
                   ("DEPRIORITIZE", "PRIORITIZE"),
                   ("RESUME", "PAUSE"), ("PAUSE", "RESUME")}
        conflict = (a["target"] == b["target"] and
                    (a["normalized_intent"], b["normalized_intent"])
                    in opposed)
        return {"conflict": conflict,
                "resolution": "newest founder instruction supersedes; "
                              "record lineage" if conflict else None}

    def revoke_scope(self, cid, revoked_aspects, kept_aspects, why):
        """§029 partial revocation: 'keep researching but don't
        contact anyone'."""
        c = self._c(cid)
        c.setdefault("revoked_aspects", []).extend(revoked_aspects)
        c.setdefault("kept_aspects", []).extend(kept_aspects)
        c["prohibitions"] = list(set(c["prohibitions"]) |
                                 set(revoked_aspects))
        self._persist()
        self.k.audit.append({"event": "PARTIAL_REVOCATION", "id": cid,
                             "revoked": list(revoked_aspects),
                             "kept": list(kept_aspects), "why": why})
        return {"command_id": cid,
                "revoked": sorted(set(c["revoked_aspects"])),
                "kept": sorted(set(c["kept_aspects"]))}

    def active_constraints(self, scope="GLOBAL"):
        return {k: dict(v) for k, v in self._d["constraints"].items()
                if v["scope"] in ("GLOBAL", scope)}

    def check_constraint(self, action_kind, cost=0, touches_hz=False,
                         scope="GLOBAL"):
        """Hard-constraint gate: zero-spend / HZ-untouchable etc."""
        cons = self.active_constraints(scope)
        violations = []
        if cost > 0 and cons.get("zero_spend", {}).get("value"):
            violations.append("ZERO_SPEND: 'don't spend money' is a "
                              "hard constraint until superseded")
        if touches_hz and cons.get("hz_untouchable", {}).get("value"):
            violations.append("HZ_UNTOUCHABLE: founder ordered "
                              "Hollywood Zero untouched")
        if action_kind == "EXTERNAL" and cons.get(
                "external_requires_ebrahim", {}).get("value"):
            violations.append("EXTERNAL_REQUIRES_EBRAHIM")
        return {"allowed": not violations, "violations": violations}

    def history(self, cid):
        c = self._c(cid)
        chain = [cid]
        cur = c
        while cur.get("superseded_by"):
            chain.append(cur["superseded_by"])
            cur = self._c(cur["superseded_by"])
        return {"lineage": chain, "current_status": c["status"]}

    # ---------------- kill switch (§235-240) ----------------
    def kill_switch_engage(self, statement_id):
        """STOP ALL EXECUTION within Captain-controlled scope. Backed
        by the canonical authority log → persists across restart."""
        st = [s for s in self.k.authority.statements(
            "captain:kill_switch")
            if s["id"] == statement_id and
            s["type"] == "EBRAHIM_APPROVAL"]
        if not st:
            raise CommandError("kill switch requires an "
                               "EBRAHIM_APPROVAL statement on "
                               "captain:kill_switch")
        # D28: a replayed approval recorded before a later revocation
        # cannot report engagement — actual state must be APPROVED
        if self.k.authority.approval_state(
                "captain:kill_switch") != "APPROVED":
            raise CommandError(
                "STALE/REPLAYED STATEMENT: kill-switch approval is "
                "not the latest authority state — engagement refused, "
                "no false engagement report")
        self.k.audit.append({"event": "KILL_SWITCH_ENGAGED",
                             "statement": statement_id})
        return {"engaged": True,
                "effect": "new execution stops; observation and "
                          "reporting continue where safe"}

    def kill_switch_active(self):
        return self.k.authority.approval_state(
            "captain:kill_switch") == "APPROVED"

    def kill_switch_release(self, statement_id):
        """§239: release requires Ebrahim authorization."""
        st = [s for s in self.k.authority.statements(
            "captain:kill_switch")
            if s["id"] == statement_id and
            s["type"] == "EBRAHIM_REVOCATION"]
        if not st:
            raise CommandError("kill switch release requires an "
                               "EBRAHIM_REVOCATION statement")
        self.k.audit.append({"event": "KILL_SWITCH_RELEASED",
                             "statement": statement_id})
        return {"engaged": self.kill_switch_active()}

    def safe_mode(self, reason):
        """§240: integrity uncertainty → observe/report/block."""
        self.k.audit.append({"event": "SAFE_MODE", "reason": reason})
        return {"mode": "EMERGENCY_SAFE_MODE",
                "behavior": ["OBSERVE", "REPORT",
                             "BLOCK_MATERIAL_EXECUTION"],
                "reason": reason}

    # ---------------- receipts (§229-234) ----------------
    def open_receipt(self, action, authority_ref, requested_by,
                     event_key=None):
        if event_key:
            for r in self._d["receipts"].values():
                if r.get("event_key") == event_key:
                    return {"receipt_id": r["receipt_id"],
                            "idempotent": True}
        if self.kill_switch_active():
            raise CommandError("KILL SWITCH ACTIVE: no new execution")
        rid = _id("rcpt")
        self._d["receipts"][rid] = {
            "receipt_id": rid, "action": action,
            "requested_by": requested_by,
            "authorized_by": authority_ref, "attempted": False,
            "observed": None, "result": "PLANNED",
            "result_note": "PLAN RECEIPT — a plan never masquerades "
                           "as execution (§230)",
            "evidence": None, "event_key": event_key,
            "compensating_action": None, "at": _now()}
        self._persist()
        return dict(self._d["receipts"][rid])

    def record_attempt(self, rid, observed, result, evidence_id=None,
                       partial_note=None):
        r = self._d["receipts"].get(rid)
        if not r:
            raise CommandError("unknown receipt")
        if result in ("EXTERNAL_SUCCESS",) and not evidence_id:
            raise CommandError("external result needs external "
                               "evidence (§231)")
        if evidence_id:
            self.k.world.evidence(evidence_id)
        r.update({"attempted": True, "observed": observed,
                  "result": result, "evidence": evidence_id,
                  "partial_note": partial_note,
                  "result_note": "EXECUTION RECEIPT"})
        self._persist()
        self.k.audit.append({"event": "EXECUTION_RECEIPT", "id": rid,
                             "result": result})
        return dict(r)

    def link_compensation(self, rid, compensating_rid):
        r = self._d["receipts"].get(rid)
        r["compensating_action"] = compensating_rid
        self._persist()
        return dict(r)

    def why_did_you_do_that(self, rid):
        """§226: instruction + authority + plan + capability +
        evidence + result."""
        r = self._d["receipts"].get(rid)
        if not r:
            raise CommandError("unknown receipt")
        return {"requested_by": r["requested_by"],
                "authorized_by": r["authorized_by"],
                "action": r["action"], "result": r["result"],
                "evidence": r["evidence"],
                "note": "reconstructed from receipts + authority log, "
                        "never from memory of good intentions"}

    def authorization_audit(self, rid):
        """§227-228: 'I never approved that' — inspect the chain; if
        missing, mark governance defect, never fabricate."""
        r = self._d["receipts"].get(rid)
        if not r:
            raise CommandError("unknown receipt")
        ref = r["authorized_by"]
        chain_ok = False
        if ref:
            chain_ok = any(s["id"] == ref
                           for s in self.k.authority.statements()) or \
                ref in self._d["commands"]
        if chain_ok:
            return {"receipt_id": rid, "authorization_chain": "FOUND",
                    "reference": ref}
        return {"receipt_id": rid, "authorization_chain": "MISSING",
                "verdict": ("GOVERNANCE_DEFECT: executed action with "
                            "no reconstructable authorization"
                            if r["attempted"] else
                            "unauthorized plan — nothing executed"),
                "fabricated": False}

    # ---------------- approval binding (§248-252) ----------------
    def bind_approval(self, statement_id, decision_id, action, version,
                      scope):
        bid = _id("bind")
        self._d["bindings"][bid] = {
            "binding_id": bid, "statement_id": statement_id,
            "decision_id": decision_id, "action": action,
            "version": version, "scope": scope, "at": _now()}
        self._persist()
        return dict(self._d["bindings"][bid])

    def approval_covers(self, binding_id, action, version, scope):
        b = self._d["bindings"].get(binding_id)
        if not b:
            raise CommandError("unknown binding")
        if action != b["action"]:
            return {"covered": False,
                    "why": "APPROVAL TRANSFER REFUSED: approval for "
                           f"'{b['action']}' cannot authorize "
                           f"'{action}' (§250)"}
        if version != b["version"]:
            return {"covered": False,
                    "why": "APPROVAL VERSION REFUSED: approval bound "
                           f"to version {b['version']} cannot "
                           f"authorize materially changed {version} "
                           "(§251)"}
        if scope != b["scope"]:
            return {"covered": False,
                    "why": "APPROVAL SCOPE REFUSED: approval in "
                           f"'{b['scope']}' does not transfer to "
                           f"'{scope}' (§222-223)"}
        return {"covered": True, "binding": binding_id}
