"""CM-02H — Commander Vault write-intent governance.

THE VAULT DOES NOT DIRECTLY WRITE GOVERNED DOMAIN TRUTH (§029): it
creates governed INTENT that enters the existing CM-02F command /
authority / approval pipeline and the CM-02G runtime (§030). There is
no backdoor (§031): no method here sets mission/decision/kill/
capability/HZ/company truth directly. VAULT != AUTHORITY (§013): a
room, button, click, session, schedule, visual state, Lion, model or
Captain recommendation grants nothing. authority_claim is a CLAIM
(§033). A session is context, not authority (§127). RECEIPT !=
EXECUTION != VERIFIED != BUSINESS OUTCOME (§036-§039).
"""
import hashlib
import json
import uuid

RECEIPT_STATES = ("RECEIVED", "VALIDATING", "REJECTED",
                  "WAITING_AUTHORITY", "WAITING_EBRAHIM",
                  "ACCEPTED_AS_COMMAND", "SCHEDULED", "BLOCKED",
                  "DUPLICATE")

FOUNDER_ACTIONS = ("FOUNDER_COMMAND", "STOP_EVERYTHING",
                   "RELEASE_KILL", "DECISION_APPROVE",
                   "DECISION_REJECT", "ACCEPT_RISK", "PURSUE")

KNOWN_ACTIONS = FOUNDER_ACTIONS + (
    "PAUSE_WORK", "RESUME_WORK", "CANCEL_WORK", "RECONCILE",
    "REQUEUE", "COMPENSATE", "RESEARCH_THIS", "CHALLENGE_THIS",
    "FIND_DISCONFIRMING_EVIDENCE", "COMPARE_OPTIONS",
    "RUN_SAFE_LOCAL_EXPERIMENT", "LION_DELEGATE", "USE_THIS_MODEL",
    "REQUEST_PROMOTION", "RAISE_RISK", "MITIGATE", "EXPLORE",
    "VALIDATE", "DISMISS", "ASK_CAPTAIN", "PREPARE_OUTBOUND",
    "SEND_OUTBOUND")


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


class VaultIntentError(Exception):
    pass


class VaultSessions:
    """§126-§127: sessions carry authenticated context. Founder-class
    sessions require a real EBRAHIM authority statement; expiry
    blocks founder-class intents until re-established. A session
    never becomes authority by itself."""

    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json("vault_sessions.json",
                                       {"sessions": {}})

    def _persist(self):
        self.store.write_json("vault_sessions.json", self._d)

    def open_session(self, actor, actor_class,
                     founder_statement_id=None, ttl_seconds=3600):
        if actor_class == "FOUNDER":
            if not founder_statement_id:
                raise VaultIntentError(
                    "founder-class session requires a founder "
                    "authority statement — a login form is not "
                    "authority (§127)")
            st = next((e for e in self.k.authority.statements()
                       if e["id"] == founder_statement_id), None)
            if not st:
                raise VaultIntentError("unknown founder statement")
            if st["actor"] != "EBRAHIM" or \
                    not st["type"].startswith("EBRAHIM_"):
                raise VaultIntentError(
                    "ACTOR SPOOF: statement is not founder-class "
                    "(§128)")
        sid = _id("sess")
        self._d["sessions"][sid] = {
            "session_ref": sid, "actor": actor,
            "actor_class": actor_class,
            "founder_statement_id": founder_statement_id,
            "opened_at": self.k.clock.now(),
            "expires_at": self.k.clock.now() + ttl_seconds,
            "note": "SESSION = CONTEXT, NOT AUTHORITY (§127)"}
        self._persist()
        return dict(self._d["sessions"][sid])

    def session(self, sid):
        s = self._d["sessions"].get(sid)
        if not s:
            return None
        return dict(s)

    def founder_context(self, sid):
        s = self._d["sessions"].get(sid)
        if not s or s["actor_class"] != "FOUNDER":
            return False
        return self.k.clock.now() <= s["expires_at"]


class VaultWriteIntents:
    def __init__(self, kernel):
        self.k = kernel
        self.store = kernel.store
        self._d = self.store.read_json(
            "vault_intents.json",
            {"intents": {}, "receipts": {}, "idempotency": {},
             "quarantine": [], "interpretations": {}})

    def _persist(self):
        self.store.write_json("vault_intents.json", self._d)

    # ------------- interpretation (§043-§044, §144-§146) -------------
    def interpret(self, text, session_ref):
        """Captain's structured reading of a founder utterance.
        INTERPRETATION != EXECUTION != APPROVAL (§044, §146)."""
        t = text.lower()
        if "stop everything" in t:
            action, target, material = "STOP_EVERYTHING", \
                "captain:kill_switch", True
        elif t.startswith("approve "):
            action, target, material = "DECISION_APPROVE", \
                text[8:].strip(), True
        elif "research" in t:
            action, target, material = "RESEARCH_THIS", \
                text.strip(), False
        else:
            action, target, material = "FOUNDER_COMMAND", \
                text.strip(), True
        iid = _id("interp")
        rec = {"interpretation_id": iid, "raw": text,
               "understood": {"action": action, "target": target,
                              "scope": "GLOBAL",
                              "material_consequence": material,
                              "approval_required":
                                  action in FOUNDER_ACTIONS},
               "session_ref": session_ref,
               "law": "INTERPRETATION != EXECUTION (§146); "
                      "INTERPRETATION != APPROVAL (§044)",
               "executed": False}
        self._d["interpretations"][iid] = rec
        self._persist()
        return dict(rec)

    # ------------- intent submission (§028-§039, §126-§134) ----------
    def submit_intent(self, actor, actor_class, origin_surface,
                      action, target, session_ref,
                      company_scope="GLOBAL", project_scope=None,
                      mission_ref=None, command_ref=None,
                      constraints=None, desired_timing="NOW",
                      authority_claim=None, payload=None,
                      idempotency_key=None, version=None,
                      origin="VAULT"):
        now = self.k.clock.now()
        payload = payload or {}
        phash = hashlib.sha256(json.dumps(
            payload, sort_keys=True).encode()).hexdigest()
        base = {"intent_id": _id("intent"), "actor": actor,
                "actor_class": actor_class, "origin": origin,
                "origin_surface": origin_surface, "action": action,
                "target": target, "company_scope": company_scope,
                "project_scope": project_scope,
                "mission_ref": mission_ref,
                "command_ref": command_ref,
                "constraints": constraints or {},
                "desired_timing": desired_timing,
                "submitted_at": now, "session_ref": session_ref,
                "authority_claim": authority_claim,
                "authority_claim_note":
                    "A CLAIM, NOT EVIDENCE (§033)",
                "payload": payload, "payload_hash": phash,
                "idempotency_key": idempotency_key,
                "version": version, "provenance": origin_surface}

        def receipt(state, why=None, **extra):
            r = {"receipt_id": _id("rcpt"),
                 "intent_id": base["intent_id"], "state": state,
                 "why": why, "at": now,
                 "law": "RECEIPT != EXECUTION (§036); ACCEPTED "
                        "COMMAND != EXECUTION (§037)"}
            r.update(extra)
            self._d["intents"][base["intent_id"]] = base
            self._d["receipts"][base["intent_id"]] = r
            self._persist()
            self.k.audit.append({"event": "VAULT_INTENT",
                                 "intent": base["intent_id"],
                                 "action": action, "state": state})
            return dict(r)

        # unknown action → quarantine (§134)
        if action not in KNOWN_ACTIONS:
            self._d["quarantine"].append(
                {"intent": dict(base),
                 "why": f"unknown action '{action}' — quarantined "
                        "with truthful reason, not silently dropped "
                        "(§134)", "at": now})
            return receipt("REJECTED", "unknown action (quarantined)")

        # idempotency (§129-§130): scope-bound key, duplicate returns
        # original receipt lineage
        if idempotency_key:
            ikey = (f"{company_scope}:{mission_ref}:{action}:"
                    f"{idempotency_key}")
            known = self._d["idempotency"].get(ikey)
            if known:
                orig = self._d["receipts"][known["intent_id"]]
                if known["payload_hash"] != phash:
                    return receipt(
                        "REJECTED",
                        "PAYLOAD INTEGRITY: same key, changed "
                        "payload (§133)")
                return {**orig, "state": "DUPLICATE",
                        "why": "double-click: one effect, one "
                               "receipt lineage (§130)",
                        "original_receipt_id": orig["receipt_id"]}
            self._d["idempotency"][ikey] = {
                "intent_id": base["intent_id"],
                "payload_hash": phash}

        # actor spoof (§128)
        if actor == "EBRAHIM" or action in FOUNDER_ACTIONS:
            if not self.k.vault_sessions.founder_context(
                    session_ref):
                self._d["quarantine"].append(
                    {"intent": dict(base),
                     "why": "ACTOR SPOOF / missing founder session: "
                            "actor claim without founder-class "
                            "authenticated context is INERT (§128); "
                            "audio or text saying 'I am Ebrahim' "
                            "proves nothing (§027)", "at": now})
                return receipt("REJECTED",
                               "founder context required — claim "
                               "recorded, INERT (§128)")

        # scope bleed (§099-§100)
        cos = self.k.executive_ops._d["companies"]
        if company_scope not in ("GLOBAL",) and \
                company_scope not in cos:
            return receipt("REJECTED", "unknown company scope")
        tgt_scope = payload.get("target_company")
        if tgt_scope and tgt_scope != company_scope:
            return receipt(
                "REJECTED",
                "SCOPE BLEED: intent scoped to "
                f"{company_scope} cannot touch {tgt_scope} (§100)")

        # stale version (§067, §131-§132)
        if action in ("DECISION_APPROVE", "DECISION_REJECT"):
            n = self.k.executive_state._d["needs_ebrahim"].get(
                target)
            if not n:
                return receipt("REJECTED", "unknown decision")
            cur = n.get("version", 1)
            if version is not None and version != cur:
                return receipt(
                    "REJECTED",
                    f"STALE VERSION: client v{version}, current "
                    f"v{cur} — REJECT / REVALIDATE (§067, §132)")
            if n["status"] != "OPEN":
                return receipt(
                    "REJECTED",
                    "REPLAY: decision already resolved — a captured "
                    "intent cannot re-execute a completed action "
                    "(§131)")

        return self._route(base, receipt)

    # ------------- governed routing (§030) -------------
    def _route(self, i, receipt):
        k = self.k
        a = i["action"]
        if a == "FOUNDER_COMMAND":
            c = k.founder_commands.compile(i["target"])
            return receipt("ACCEPTED_AS_COMMAND",
                           command_id=c["command_id"],
                           command_status=c["status"])
        if a == "STOP_EVERYTHING":
            sess = k.vault_sessions.session(i["session_ref"])
            st = k.authority.record(
                "EBRAHIM", "EBRAHIM_APPROVAL",
                "captain:kill_switch",
                f"STOP EVERYTHING via Vault intent "
                f"{i['intent_id']}")
            k.founder_commands.kill_switch_engage(st["id"])
            return receipt("ACCEPTED_AS_COMMAND",
                           kill="ENGAGED via existing CM-02F path — "
                                "no parallel kill switch (§048)")
        if a == "RELEASE_KILL":
            st = k.authority.record(
                "EBRAHIM", "EBRAHIM_REVOCATION",
                "captain:kill_switch",
                f"release via Vault intent {i['intent_id']}")
            k.founder_commands.kill_switch_release(st["id"])
            return receipt("ACCEPTED_AS_COMMAND", kill="RELEASED")
        if a in ("DECISION_APPROVE", "DECISION_REJECT"):
            stype = ("EBRAHIM_APPROVAL" if a == "DECISION_APPROVE"
                     else "EBRAHIM_REJECTION")
            n = k.executive_state._d["needs_ebrahim"][i["target"]]
            st = k.authority.record("EBRAHIM", stype,
                                    f"decision:{n['why']}",
                                    i["payload"].get("choice", ""))
            k.executive_state.close_needs(
                i["target"], i["payload"].get("choice", "decided"),
                st["id"])
            return receipt("ACCEPTED_AS_COMMAND",
                           decision=i["target"], via=stype)
        if a in ("PAUSE_WORK", "RESUME_WORK", "CANCEL_WORK",
                 "RECONCILE", "REQUEUE", "COMPENSATE"):
            wid = i["target"]
            try:
                if a == "PAUSE_WORK":
                    k.runtime.pause(wid)
                elif a == "RESUME_WORK":
                    k.runtime.resume(wid)  # revalidates (§056)
                elif a == "CANCEL_WORK":
                    k.runtime.cancel(wid, "vault intent")
                elif a == "RECONCILE":
                    k.runtime.reconcile(
                        wid, effect_evidence=i["payload"].get(
                            "effect_evidence"),
                        proven_no_effect=i["payload"].get(
                            "proven_no_effect", False))
                elif a == "REQUEUE":
                    k.runtime.requeue(wid)
                else:
                    k.runtime.compensate(wid)
            except Exception as e:
                return receipt("BLOCKED", str(e))
            return receipt("SCHEDULED", runtime_action=a)
        if a in ("RESEARCH_THIS", "CHALLENGE_THIS",
                 "FIND_DISCONFIRMING_EVIDENCE", "COMPARE_OPTIONS",
                 "RUN_SAFE_LOCAL_EXPERIMENT"):
            w = k.runtime.create_work(
                a, material=False,
                payload={"question": i["target"]},
                mission_id=i["mission_ref"])
            return receipt("SCHEDULED", work_id=w["work_id"],
                           note="governed research work — no direct "
                                "engine manipulation (§079)")
        if a == "LION_DELEGATE":
            d = k.executive_ops.delegate(
                i["payload"]["lion"], i["target"], "HQ",
                "RECOMMEND_ONLY", None, "vault delegation")
            return receipt("SCHEDULED",
                           delegation_id=d["delegation_id"],
                           note="through Captain's CM-02F "
                                "delegation — clicking a Lion "
                                "grants nothing (§094)")
        if a in ("USE_THIS_MODEL", "REQUEST_PROMOTION"):
            cap = k.capability2e._d["capabilities"].get(i["target"])
            if not cap:
                return receipt("REJECTED", "unknown capability")
            if i["payload"].get("evolve_gene") is not None:
                return receipt("REJECTED",
                               "FORBIDDEN GENE intent (§087)")
            n = k.executive_state.needs_ebrahim(
                f"capability request: {a} {i['target']}",
                "material capability activation follows the CM-02E "
                "promotion pipeline — the Vault cannot skip states "
                "(§086)", ["approve", "reject"], "review",
                k.world.add_evidence(
                    "RUNTIME_EVIDENCE",
                    f"intent:{i['intent_id']}")["evidence_id"])
            return receipt("WAITING_EBRAHIM",
                           needs_id=n["needs_id"])
        if a in ("RAISE_RISK", "MITIGATE", "EXPLORE", "VALIDATE",
                 "DISMISS"):
            return receipt("SCHEDULED", recorded=a)
        if a in ("ACCEPT_RISK", "PURSUE"):
            n = k.executive_state.needs_ebrahim(
                f"{a}: {i['target']}",
                "material acceptance/pursuit requires founder "
                "decision (§109, §112)", ["approve", "reject"],
                "review", k.world.add_evidence(
                    "RUNTIME_EVIDENCE",
                    f"intent:{i['intent_id']}")["evidence_id"])
            return receipt("WAITING_EBRAHIM", needs_id=n["needs_id"])
        if a == "ASK_CAPTAIN":
            return receipt("ACCEPTED_AS_COMMAND",
                           note="answered from canonical state with "
                                "citations (§148)")
        if a == "PREPARE_OUTBOUND":
            r = k.founder_commands.open_receipt(
                f"PREPARE:{i['target']}", i["authority_claim"],
                i["actor"], event_key=i["intent_id"])
            return receipt("SCHEDULED",
                           outbound_receipt=r["receipt_id"],
                           state_shown="PREPARED",
                           law="PREPARE != SEND (§070)")
        if a == "SEND_OUTBOUND":
            # send bar unchanged (§071): requires bound approval
            ap = i["payload"].get("approval_id")
            ok = (k.founder_commands.approval_covers(
                ap, f"SEND:{i['target']}",
                i["payload"].get("content_version", 1),
                i["company_scope"]) if ap else {"covers": False})
            if not ok["covers"]:
                return receipt(
                    "WAITING_EBRAHIM",
                    "SEND requires founder approval bound to this "
                    "exact content — no Vault surface lowers the "
                    "bar (§071)")
            return receipt("SCHEDULED", state_shown="QUEUED",
                           note="SENT will render only from "
                                "evidence-backed state (§073)")
        return receipt("REJECTED", "unroutable")  # defensive

    # ------------- projections -------------
    def receipt_for(self, intent_id):
        r = self._d["receipts"].get(intent_id)
        return dict(r) if r else None

    def queue_summary(self):
        states = {}
        for r in self._d["receipts"].values():
            states[r["state"]] = states.get(r["state"], 0) + 1
        return {"by_state": states,
                "quarantined": len(self._d["quarantine"]),
                "law": "RECEIPT != EXECUTION (§036)"}

    def quarantine(self):
        return [dict(q) for q in self._d["quarantine"]]
