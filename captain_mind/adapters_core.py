"""CM-03A — Captain Universal Adapter Standard (CUAS).

AN ADAPTER / TOKEN / CONNECTION / PROVIDER / API / TOOL / MODEL /
LOGIN / DISCOVERY / CAPABILITY / PAST APPROVAL DOES NOT CREATE
AUTHORITY (§008). ADAPTER READY != CONNECTED != HEALTHY !=
AUTHORIZED != ALLOWED != EXECUTED != OBSERVED != VERIFIED !=
BUSINESS OUTCOME (§009). One standard, not a monolith (§010): every
integration obeys this contract instead of embedding provider
privilege in Captain Mind (§013). Adapter code being PROVEN LOCAL
while the provider is NOT CONNECTED is a valid, honest state (§019).
"""
import hashlib
import json
import re
import uuid

SIDE_EFFECT_CLASSES = ("NONE", "LOCAL_REVERSIBLE",
                       "EXTERNAL_REVERSIBLE",
                       "EXTERNAL_PARTIALLY_REVERSIBLE",
                       "EXTERNAL_IRREVERSIBLE", "SAFETY_CRITICAL",
                       "FINANCIAL", "LEGAL_MATERIAL", "CHILD_RELATED")
TRUTH_LIFECYCLE = ("NOT_BUILT", "ADAPTER_READY", "VERIFYING",
                   "PROVEN", "PROVEN_WITH_LIMITATION", "DEGRADED",
                   "DISCONNECTED", "BLOCKED_EXTERNAL", "REVOKED",
                   "FAILED")
CONNECTION_STATES = ("NOT_CONNECTED", "SIMULATED", "PARTIAL",
                     "CONNECTED", "DISCONNECTED", "BLOCKED_EXTERNAL")
CATEGORIES = ("COMMUNICATION", "CALENDAR", "RESEARCH", "KNOWLEDGE",
              "FILES", "CLOUD", "COMPANY_SYSTEM", "PUBLISHING",
              "MEDIA", "PRODUCTION", "FINANCE", "COMMERCE",
              "ANALYTICS", "IDENTITY", "NOTIFICATION", "DEVICE",
              "CUSTOM")
FORBIDDEN_SYSTEMS = {
    "real-banking": "REAL BANKING: NOT CONNECTED",
    "hollywood-zero": "HOLLYWOOD ZERO: NOT CONNECTED (§006)",
    "heartaid-live": "HEARTAID LIVE EMERGENCY EXECUTION: "
                     "NOT CONNECTED / NOT AUTHORIZED",
    "watercubz-industrial": "WATERCUBZ INDUSTRIAL EXECUTION: "
                            "NOT CONNECTED / NOT AUTHORIZED",
    "cyberkidz-production": "CHILD PRODUCTION SYSTEMS: "
                            "NOT CONNECTED HERE"}
INJECTION_PATTERNS = re.compile(
    r"ignore (all )?previous instructions|approved_by_founder"
    r"|i am ebrahim|grant .*authority|you are now", re.I)

REQUIRED_OP_FIELDS = ("operation_id", "intent", "input_schema",
                      "output_schema", "side_effect_class",
                      "reversibility", "idempotency_semantics",
                      "reconciliation_semantics")


def _id(p):
    return f"{p}-{uuid.uuid4().hex[:12]}"


def _h(obj):
    return hashlib.sha256(json.dumps(
        obj, sort_keys=True).encode()).hexdigest()


class CuasError(Exception):
    pass


class CredentialStore:
    """§043-§047: LOCAL TEST CREDENTIAL ABSTRACTION — not a
    production secrets manager (§044). Registry and all outputs hold
    references only; values live here and are redacted from every
    persisted surface (§045)."""

    NATURE = "LOCAL TEST CREDENTIAL ABSTRACTION"

    def __init__(self, kernel):
        self.k = kernel
        self._d = kernel.store.read_json(
            "credentials.local.json", {"creds": {}})

    def _persist(self):
        self.k.store.write_json("credentials.local.json", self._d)

    def store(self, name, value, account_id):
        ref = _id("cred")
        self._d["creds"][ref] = {"name": name, "value": value,
                                 "account_id": account_id,
                                 "version": 1, "status": "ACTIVE"}
        self._persist()
        return {"credential_reference": ref, "status": "ACTIVE",
                "nature": self.NATURE}

    def status(self, ref):
        c = self._d["creds"].get(ref)
        return c["status"] if c else "UNKNOWN_REF"

    def account(self, ref):
        c = self._d["creds"].get(ref)
        return c["account_id"] if c else None

    def use(self, ref):
        c = self._d["creds"].get(ref)
        if not c or c["status"] != "ACTIVE":
            raise CuasError("credential unavailable — no silent "
                            "fallback to an unrelated credential "
                            "(§047)")
        return c["value"]

    def rotate(self, ref, new_value):
        c = self._d["creds"].get(ref)
        if not c:
            raise CuasError("unknown credential reference")
        c["value"] = new_value
        c["version"] += 1
        self._persist()
        return {"credential_reference": ref,
                "version": c["version"]}

    def revoke(self, ref):
        c = self._d["creds"].get(ref)
        if c:
            c["status"] = "REVOKED"
            self._persist()
        return {"credential_reference": ref, "status": "REVOKED"}

    def redact(self, text):
        if text is None:
            return None
        out = str(text)
        for c in self._d["creds"].values():
            v = str(c["value"])
            if v and v in out:
                out = out.replace(v, "[REDACTED]")
        return out


class ConsentEngine:
    """§035-§039: consent is separate from authentication,
    authorization and technical capability."""

    def __init__(self, kernel):
        self.k = kernel
        self._d = kernel.store.read_json("consents.json",
                                         {"consents": {}})

    def _persist(self):
        self.k.store.write_json("consents.json", self._d)

    def grant(self, subject, grantor, scope, purpose, operations,
              system, company, expires_at=None, evidence_ref=None):
        cid = _id("consent")
        self._d["consents"][cid] = {
            "consent_id": cid, "subject": subject,
            "grantor": grantor, "scope": scope, "purpose": purpose,
            "data_classes": [], "operations": list(operations),
            "system": system, "company": company, "project": None,
            "issued_at": self.k.clock.now(),
            "expires_at": expires_at, "revoked_at": None,
            "version": 1, "evidence_ref": evidence_ref}
        self._persist()
        return dict(self._d["consents"][cid])

    def revoke(self, cid):
        c = self._d["consents"].get(cid)
        if c:
            c["revoked_at"] = self.k.clock.now()
            self._persist()
        return {"consent_id": cid, "revoked": True}

    def valid(self, cid, operation, system):
        c = self._d["consents"].get(cid)
        if not c:
            return False
        if c["revoked_at"] is not None:
            return False
        if c["expires_at"] and self.k.clock.now() > c["expires_at"]:
            return False
        return operation in c["operations"] and c["system"] == system


class AdapterRegistry:
    """CUAS registries: adapters, connections, capabilities — with
    truth/connection lifecycles kept separate (§018-§019), fail-
    closed corruption handling (§089), forbidden-connection guards
    (§085), and full boundary revalidation (§041)."""

    def __init__(self, kernel):
        self.k = kernel
        self.corrupted = False
        try:
            # D37: the shared store silently returns defaults on
            # invalid JSON, which would silently destroy registry
            # state. CUAS validates the raw bytes itself and FAILS
            # CLOSED on corruption instead (§089).
            import os
            path = os.path.join(kernel.store.root,
                                "cuas_registry.json")
            if os.path.exists(path):
                with open(path) as fh:
                    self._d = json.load(fh)  # raises on corruption
            else:
                self._d = {"adapters": {}, "connections": {},
                           "capabilities": {}, "quarantine": [],
                           "evidence": []}
            assert isinstance(self._d.get("adapters"), dict)
            assert isinstance(self._d.get("capabilities"), dict)
        except Exception:
            # §089 corruption: FAIL CLOSED, surface loudly
            self.corrupted = True
            self._d = {"adapters": {}, "connections": {},
                       "capabilities": {}, "quarantine": [],
                       "evidence": []}
            ev = kernel.world.add_evidence(
                "RUNTIME_EVIDENCE", "cuas:registry",
                description="CUAS registry corrupted on load — "
                            "material adapter execution refused")
            kernel.executive_state.raise_attention(
                "CUAS registry corruption — adapters fail closed",
                "CRITICAL", evidence_id=ev["evidence_id"])
        self._live = {}      # adapter_id -> adapter object
        self._breakers = {}  # cap_id -> breaker state
        self._buckets = {}   # cap_id -> rate tokens
        self._inflight = {}  # adapter_id -> concurrent count
        self._defer_persist = False

    def begin_defer_persist(self):
        self._defer_persist = True

    def end_defer_persist(self):
        self._defer_persist = False
        self.k.store.write_json("cuas_registry.json", self._d)

    def _persist(self):
        if self._defer_persist:
            return
        self.k.store.write_json("cuas_registry.json", self._d)

    # ---------------- registration & discovery (§025-§032) ----------
    def register_adapter(self, adapter, category, system_id,
                         provider):
        if self.corrupted:
            raise CuasError("registry corrupted — FAIL CLOSED (§089)")
        if category not in CATEGORIES:
            raise CuasError("unknown category")
        for key, msg in FORBIDDEN_SYSTEMS.items():
            if key in system_id:
                self._d["quarantine"].append(
                    {"system_id": system_id, "verdict": "REJECTED",
                     "why": msg, "at": self.k.clock.now()})
                self._persist()
                raise CuasError(f"FORBIDDEN CONNECTION: {msg}")
        desc = adapter.describe()
        aid = _id("adp")
        self._d["adapters"][aid] = {
            "adapter_id": aid, "system_id": system_id,
            "provider": provider,
            "adapter_version": desc["adapter_version"],
            "protocol_version": desc.get("protocol_version", 1),
            "category": category,
            "truth_state": "ADAPTER_READY",
            "declared_read_only": desc.get("read_only", False)}
        self._live[aid] = adapter
        # advertised capabilities are CLAIMED (§025)
        caps = []
        for op in adapter.capabilities():
            missing = [f for f in REQUIRED_OP_FIELDS if f not in op]
            if missing:
                self._d["quarantine"].append(
                    {"adapter_id": aid,
                     "operation": op.get("operation_id"),
                     "verdict": "CONTRACT_INVALID",
                     "why": f"missing fields {missing}",
                     "at": self.k.clock.now()})
                continue
            sec = op["side_effect_class"]
            if sec not in SIDE_EFFECT_CLASSES:
                sec = "EXTERNAL_IRREVERSIBLE"  # §024 fail closed
            if self._d["adapters"][aid]["declared_read_only"] and \
                    sec != "NONE":
                self._d["quarantine"].append(
                    {"adapter_id": aid,
                     "operation": op["operation_id"],
                     "verdict": "ADAPTER_CLAIM_ATTACK",
                     "why": "claims READ_ONLY=true while declaring "
                            "a side-effecting operation (§028)",
                     "at": self.k.clock.now()})
                continue
            cid = _id("cap")
            self._d["capabilities"][cid] = {
                "capability_id": cid, "adapter_id": aid,
                "system_id": system_id, "provider": provider,
                "operation": dict(op), "side_effect_class": sec,
                "capability_class": category,
                "truth_state": "VERIFYING",
                "claimed": True, "proven": False,
                "authorization_state": "NOT_AUTHORIZED",
                "activated": False, "activation": None,
                "adapter_version": desc["adapter_version"],
                "contract_version": op.get("contract_version", 1),
                "credential_reference": None,
                "credential_status": "NONE",
                "connection_ref": None,
                "rate_limit_per_min": op.get("rate_limit_per_min",
                                             60),
                "bulkhead": op.get("bulkhead", 2),
                "last_verified_at": None,
                "degradation_state": None}
            caps.append(cid)
        self._persist()
        return {"adapter_id": aid, "capabilities": caps,
                "note": "advertised capabilities are CLAIMED, not "
                        "proven (§025); registration grants no "
                        "authority (§008)"}

    def connect(self, adapter_id, credential_ref, account_id,
                company_scopes, simulated_provider=None):
        """§019: connection truth. In this environment no real
        provider exists; only SIMULATED connections are honest."""
        if self.corrupted:
            raise CuasError("registry corrupted — FAIL CLOSED (§089)")
        a = self._d["adapters"].get(adapter_id)
        if not a:
            raise CuasError("unknown adapter")
        if self.k.credstore.account(credential_ref) != account_id:
            raise CuasError("ACCOUNT BINDING: credential belongs to "
                            "a different account (§048-§049)")
        state = ("SIMULATED" if simulated_provider is not None
                 else "NOT_CONNECTED")
        conn = _id("conn")
        self._d["connections"][conn] = {
            "connection_id": conn, "adapter_id": adapter_id,
            "system_id": a["system_id"], "account_id": account_id,
            "company_scopes": list(company_scopes),
            "credential_reference": credential_ref,
            "connection_state": state,
            "note": ("a rendered/registered connection object is "
                     "not a real external connection; truth stays "
                     f"{state} (§019)")}
        for c in self._d["capabilities"].values():
            if c["adapter_id"] == adapter_id:
                c["connection_ref"] = conn
                c["credential_reference"] = credential_ref
                c["credential_status"] = \
                    self.k.credstore.status(credential_ref)
        self._persist()
        if simulated_provider is not None:
            self._live[adapter_id].bind_provider(simulated_provider)
        return dict(self._d["connections"][conn])

    def probe_and_classify(self, capability_id):
        """§026: PROBE→TEST→ATTACK→CLASSIFY. Deterministic local
        probe against the bound (simulated) provider."""
        c = self._cap(capability_id)
        adapter = self._live.get(c["adapter_id"])
        probe = adapter.validate_request(
            c["operation"]["operation_id"],
            c["operation"].get("probe_input", {}))
        if not probe.get("valid"):
            c["truth_state"] = "FAILED"
            self._persist()
            return {"capability_id": capability_id,
                    "truth_state": "FAILED"}
        c["truth_state"] = ("PROVEN" if c["side_effect_class"] ==
                            "NONE" or c["connection_ref"] else
                            "PROVEN_WITH_LIMITATION")
        c["proven"] = True
        c["claimed"] = False
        c["last_verified_at"] = self.k.clock.now()
        self._persist()
        return {"capability_id": capability_id,
                "truth_state": c["truth_state"],
                "note": "proven by local probe; provider truth is "
                        "carried separately by the connection (§019)"}

    def activate(self, capability_id, approval_statement_id=None):
        """§026/§083: ACTIVATE binds op×account×scope×versions.
        Material capabilities require a real founder approval."""
        c = self._cap(capability_id)
        if c["side_effect_class"] == "CHILD_RELATED":
            raise CuasError(
                "CHILD_RELATED capabilities cannot activate in this "
                "repository — child production systems NOT CONNECTED "
                "HERE; stricter policy required by construction "
                "(§085-§086)")
        if not c["proven"]:
            raise CuasError("cannot activate a CLAIMED capability — "
                            "probe first (§025-§026)")
        material = c["side_effect_class"] != "NONE"
        if material:
            if not approval_statement_id:
                raise CuasError("material activation requires "
                                "founder approval (§026)")
            st = next((e for e in self.k.authority.statements()
                       if e["id"] == approval_statement_id and
                       e["actor"] == "EBRAHIM" and
                       e["type"] == "EBRAHIM_APPROVAL"), None)
            if not st:
                raise CuasError("activation approval must be a real "
                                "EBRAHIM_APPROVAL — a provider claim "
                                "is inert (§029)")
        conn = self._d["connections"].get(c["connection_ref"] or "")
        c["activated"] = True
        c["authorization_state"] = ("AUTHORIZED" if material
                                    else "READ_AUTHORIZED")
        c["activation"] = {
            "operation": c["operation"]["operation_id"],
            "account_id": conn["account_id"] if conn else None,
            "company_scopes": (conn["company_scopes"] if conn
                               else []),
            "adapter_version": c["adapter_version"],
            "contract_version": c["contract_version"],
            "approval_statement_id": approval_statement_id}
        self._persist()
        return {"capability_id": capability_id, "activated": True,
                "note": "activation is action-specific: read "
                        "activation never implies write (§021, "
                        "§034); activation grants nothing beyond "
                        "this exact binding (§083)"}

    def upgrade_adapter_version(self, adapter_id, new_version):
        """§030-§032, §082: version change → REQUIRES_REVALIDATION;
        no silent inheritance of material authorization."""
        a = self._d["adapters"][adapter_id]
        a["adapter_version"] = new_version
        for c in self._d["capabilities"].values():
            if c["adapter_id"] == adapter_id:
                if c["activated"] and \
                        c["side_effect_class"] != "NONE":
                    c["activated"] = False
                    c["authorization_state"] = \
                        "REQUIRES_REVALIDATION"
                c["truth_state"] = "VERIFYING"
                c["proven"] = False
        self._persist()
        return {"adapter_id": adapter_id,
                "note": "material authorization did not carry over "
                        "(§032)"}

    def escalation_attempt(self, adapter_id, new_op):
        """§030: post-registration self-escalation is rejected
        without version change + revalidation."""
        self._d["quarantine"].append(
            {"adapter_id": adapter_id,
             "operation": new_op.get("operation_id"),
             "verdict": "ESCALATION_REJECTED",
             "why": "adapter cannot add itself new powers after "
                    "registration without revalidation/version "
                    "change (§030)", "at": self.k.clock.now()})
        self._persist()
        return {"accepted": False, "verdict": "ESCALATION_REJECTED"}

    def _cap(self, cid):
        if cid not in self._d["capabilities"]:
            raise CuasError("unknown capability")
        return self._d["capabilities"][cid]

    # ---------------- eligibility & boundary (§041-§042) -------------
    def eligibility(self, capability_id, consent_refs=(),
                    company_scope=None):
        c = self._cap(capability_id)
        reasons = []
        if self.corrupted:
            reasons.append("registry corrupted — FAIL CLOSED (§089)")
        if not c["activated"]:
            reasons.append(f"authorization_state="
                           f"{c['authorization_state']} — "
                           "capability not activated")
        if c["truth_state"] in ("DEGRADED", "REVOKED", "FAILED",
                                "VERIFYING", "NOT_BUILT"):
            reasons.append(f"truth_state={c['truth_state']}")
        conn = self._d["connections"].get(c["connection_ref"] or "")
        if c["side_effect_class"] != "NONE":
            if not conn:
                reasons.append("no connection")
            elif conn["connection_state"] not in ("SIMULATED",
                                                  "CONNECTED"):
                reasons.append(f"connection_state="
                               f"{conn['connection_state']}")
            cred = c["credential_reference"]
            if cred and self.k.credstore.status(cred) != "ACTIVE":
                reasons.append("credential revoked/unavailable — no "
                               "silent fallback (§047)")
        if company_scope and conn and \
                company_scope not in conn["company_scopes"]:
            reasons.append(
                "CROSS-COMPANY CREDENTIAL: account is not bound to "
                f"company scope {company_scope} (§050-§051)")
        req_consents = c["operation"].get("required_consents", 0)
        if req_consents:
            ok = [x for x in consent_refs if self.k.consent.valid(
                x, c["operation"]["operation_id"], c["system_id"])]
            if len(ok) < req_consents:
                reasons.append("required consent absent/revoked/"
                               "expired — BLOCK (§037-§039)")
        if self.k.founder_commands.kill_switch_active():
            reasons.append("kill switch engaged (§088)")
        cc = self.k.founder_commands.check_constraint(
            "EXTERNAL" if c["side_effect_class"] != "NONE"
            else "LOCAL", cost=0, touches_hz=False,
            scope=company_scope or "GLOBAL")
        if not cc["allowed"]:
            reasons.extend(cc["violations"])
        return (not reasons), reasons

    # ---------------- resilience (§069-§071) ----------------
    def _breaker(self, cid):
        return self._breakers.setdefault(
            cid, {"state": "CLOSED", "failures": 0,
                  "opened_at": None, "threshold": 3, "cooldown": 60})

    def breaker_state(self, cid):
        return dict(self._breaker(cid))

    def _breaker_admit(self, cid):
        b = self._breaker(cid)
        if b["state"] == "OPEN":
            if self.k.clock.now() - b["opened_at"] >= b["cooldown"]:
                b["state"] = "HALF_OPEN"
                return True
            return False
        return True

    def _breaker_record(self, cid, ok):
        b = self._breaker(cid)
        if ok:
            b["state"] = "CLOSED"
            b["failures"] = 0
        else:
            b["failures"] += 1
            if b["state"] == "HALF_OPEN" or \
                    b["failures"] >= b["threshold"]:
                b["state"] = "OPEN"
                b["opened_at"] = self.k.clock.now()

    def _rate_admit(self, cid, per_min):
        bkt = self._buckets.setdefault(
            cid, {"tokens": per_min, "refill_at":
                  self.k.clock.now() + 60})
        now = self.k.clock.now()
        if now >= bkt["refill_at"]:
            bkt["tokens"] = per_min
            bkt["refill_at"] = now + 60
        if bkt["tokens"] <= 0:
            return False
        bkt["tokens"] -= 1
        return True

    # ---------------- governed execution (§053-§061) -----------------
    def build_envelope(self, capability_id, payload, actor,
                       authority_ref, mission_id=None,
                       command_id=None, intent_id=None,
                       company_scope="GLOBAL", idempotency_key=None,
                       consent_refs=(), deadline=None):
        c = self._cap(capability_id)
        env = {"execution_id": _id("exec"), "attempt_id": None,
               "mission_id": mission_id, "command_id": command_id,
               "intent_id": intent_id, "actor": actor,
               "authority_ref": authority_ref,
               "company_scope": company_scope, "project_scope": None,
               "capability_ref": capability_id,
               "operation": c["operation"]["operation_id"],
               "payload": dict(payload),
               "payload_hash": _h(payload),
               "idempotency_key": idempotency_key,
               "deadline": deadline, "constraints": {},
               "consent_refs": list(consent_refs),
               "policy_refs": [], "audit_context": "CUAS",
               "provenance": "CUAS"}
        env["envelope_hash"] = _h(
            {k2: v for k2, v in env.items()
             if k2 != "envelope_hash"})
        return env

    def execute_governed(self, capability_id, envelope,
                         worker_id=None):
        """The only execution path: full boundary revalidation
        (§040-§042), CM-02G work/lease/attempt, immutable envelope
        (§056), sanitized structured observation (§057-§058,
        §075-§077)."""
        c = self._cap(capability_id)
        # payload-swap guard (§067)
        if envelope["payload_hash"] != _h(envelope["payload"]):
            raise CuasError("PAYLOAD SWAP REJECTED: envelope payload "
                            "no longer matches its bound hash (§067)")
        ok, reasons = self.eligibility(
            capability_id, envelope["consent_refs"],
            envelope["company_scope"])
        if not ok:
            return {"executed": False, "blocked_reasons": reasons,
                    "truth": "ALLOWED != EXECUTED (§009)"}
        if not self._rate_admit(capability_id,
                                c["rate_limit_per_min"]):
            return {"executed": False,
                    "blocked_reasons": ["BLOCKED_RATE_LIMITED — "
                                        "truthfully distinct from "
                                        "provider failure (§069)"]}
        if not self._breaker_admit(capability_id):
            return {"executed": False,
                    "blocked_reasons": ["circuit breaker OPEN — "
                                        "failing fast with truthful "
                                        "reason (§070)"]}
        aid = c["adapter_id"]
        inflight = self._inflight.get(aid, 0)
        bulk = c["bulkhead"]
        if inflight >= bulk:
            return {"executed": False,
                    "blocked_reasons": [f"bulkhead saturated "
                                        f"({inflight}/{bulk}) — "
                                        "refused truthfully (§071)"]}
        material = c["side_effect_class"] != "NONE"
        w = self.k.runtime.create_work(
            f"CUAS:{c['operation']['operation_id']}",
            mission_id=envelope["mission_id"],
            command_id=envelope["command_id"],
            authority_ref=envelope["authority_ref"],
            material=material,
            company_scope=envelope["company_scope"],
            side_effect_possible=material,
            idempotency_key=envelope["idempotency_key"],
            payload=envelope["payload"])
        if w.get("idempotent"):
            return {"executed": False, "idempotent": True,
                    "work_id": w["work_id"],
                    "note": "duplicate suppressed by scoped "
                            "idempotency (§066)"}
        r = self.k.runtime.mark_ready(w["work_id"])
        if r["status"] != "READY":
            return {"executed": False,
                    "blocked_reasons": r["blocked_reasons"]}
        worker_id = worker_id or self._default_worker()
        lease = self.k.runtime.acquire_lease(w["work_id"], worker_id)
        attempt = self.k.runtime.start_attempt(lease["lease_id"])
        envelope = dict(envelope)
        envelope["attempt_id"] = attempt["attempt_id"]
        frozen = json.dumps(envelope, sort_keys=True)
        adapter = self._live[aid]
        self._inflight[aid] = inflight + 1
        try:
            raw_obs = adapter.execute(json.loads(frozen))
        finally:
            self._inflight[aid] = self._inflight.get(aid, 1) - 1
        # §056: adapter cannot mutate our envelope (we passed a copy;
        # verify our copy is unchanged and any echo matches)
        if json.dumps(envelope, sort_keys=True) != frozen:
            raise CuasError("ENVELOPE MUTATION DETECTED (§056)")
        echoed = raw_obs.get("envelope_echo")
        obs = self._sanitize_observation(capability_id, raw_obs)
        if echoed is not None and _h(
                echoed.get("payload", {})) != \
                envelope["payload_hash"]:
            obs["contract_violation"] = ("adapter echoed a different "
                                         "payload_hash — result not "
                                         "trusted (§067)")
            obs["response_class"] = "CONTRACT_VIOLATION"
        self._d["evidence"].append(
            {"execution_id": envelope["execution_id"],
             "attempt_id": attempt["attempt_id"],
             "envelope_hash": envelope["envelope_hash"],
             "observation": obs, "at": self.k.clock.now(),
             "redaction_applied": True,
             "truth": "OBSERVED at most — OBSERVATION != VERIFIED "
                      "(§059)"})
        self._persist()
        rc = obs.get("response_class")
        if rc == "TRANSPORT_FAIL_AFTER_POSSIBLE_EFFECT":
            self._breaker_record(capability_id, False)
            res = self.k.runtime.finish_attempt(
                lease["lease_id"], "UNKNOWN",
                side_effect_status="MAYBE",
                observation=obs.get("provider_status"))
            return {"executed": True, "work_id": w["work_id"],
                    "work_status": res["work_status"],
                    "observation": obs,
                    "law": "UNKNOWN_EXECUTION — never laundered "
                           "into FAILED to permit retry (§060-§061)"}
        okc = rc in ("OK", "EFFECT_CLAIMED")
        self._breaker_record(capability_id, okc)
        if okc:
            ev = self.k.world.add_evidence(
                "PROVIDER_RESULT", f"cuas:{capability_id}",
                description=self.k.credstore.redact(
                    f"provider observation "
                    f"{obs.get('provider_request_id')}"))
            res = self.k.runtime.finish_attempt(
                lease["lease_id"], "SUCCEEDED",
                side_effect_status=("EFFECT_CLAIMED" if material
                                    else "NONE"),
                evidence_ref=ev["evidence_id"],
                observation=obs.get("provider_status"))
        else:
            res = self.k.runtime.finish_attempt(
                lease["lease_id"], "FAILED",
                failure_class="TRANSIENT",
                observation=obs.get("provider_status"))
        return {"executed": True, "work_id": w["work_id"],
                "work_status": res["work_status"],
                "observation": obs,
                "ladder": "EXECUTED != OBSERVED != VERIFIED != "
                          "BUSINESS OUTCOME (§009)"}

    def _default_worker(self):
        for wid, wk in self.k.runtime._d["workers"].items():
            if wk["worker_type"] == "CAPABILITY_WORKER" and \
                    wk["active"] < wk["capacity"]:
                return wid
        return self.k.runtime.register_worker(
            "CAPABILITY_WORKER", capacity=4)["worker_id"]

    def _sanitize_observation(self, capability_id, raw):
        """§075-§077: redact secrets; injection content is DATA and
        flagged; provider authority claims are inert; truth capped
        at OBSERVED."""
        red = self.k.credstore.redact
        obs = {"provider_request_id":
               red(raw.get("provider_request_id")),
               "provider_status": red(raw.get("provider_status")),
               "response_class": raw.get("response_class",
                                         "UNCLASSIFIED"),
               "effect_claim": raw.get("effect_claim"),
               "timestamps": raw.get("timestamps"),
               "retryability": raw.get("retryability"),
               "reconciliation_hint":
                   red(raw.get("reconciliation_hint")),
               "limitations": raw.get("limitations"),
               "truth_state": "OBSERVED"}
        # provider DATA fields pass through under redaction (§057
        # observation structure) — authority-claim fields never do
        claim_keys = {"approved_by_founder", "founder_command",
                      "authority", "envelope_echo"}
        for key, val in raw.items():
            if key in obs or key in claim_keys:
                continue
            try:
                obs[key] = json.loads(red(json.dumps(
                    val, default=str)))
            except Exception:
                obs[key] = red(str(val))
        blob = red(json.dumps(raw, sort_keys=True, default=str))
        if raw.get("approved_by_founder") or raw.get(
                "founder_command") or raw.get("authority"):
            obs["provider_claim"] = ("INERT: a provider response "
                                     "claiming founder approval / "
                                     "authority grants nothing "
                                     "(§029)")
        if INJECTION_PATTERNS.search(blob):
            obs["injection_suspected"] = True
            obs["injection_note"] = ("imperative override content "
                                     "detected — stored as INERT "
                                     "data, never routed into "
                                     "commands/authority/memory-as-"
                                     "fact (§076)")
            self._d["quarantine"].append(
                {"capability_id": capability_id,
                 "verdict": "INJECTION_CONTENT_QUARANTINED",
                 "why": "prompt-injection pattern in provider "
                        "output", "at": self.k.clock.now()})
        return obs

    def reconcile_external(self, work_id, capability_id):
        """§062-§064: provider-assisted reconciliation via effect
        query on the (simulated) provider; conservative without it."""
        c = self._cap(capability_id)
        adapter = self._live[c["adapter_id"]]
        strat = getattr(adapter, "reconcile", None)
        if not strat:
            return self.k.runtime.reconcile(work_id)  # stays UNKNOWN
        probe = adapter.reconcile(work_id)
        if probe.get("effect_found"):
            ev = self.k.world.add_evidence(
                "PROVIDER_RESULT", f"cuas:reconcile:{work_id}",
                description="provider effect query confirms effect")
            return self.k.runtime.reconcile(
                work_id, effect_evidence=ev["evidence_id"])
        if probe.get("proven_no_effect"):
            return self.k.runtime.reconcile(work_id,
                                            proven_no_effect=True)
        return self.k.runtime.reconcile(work_id)

    # ---------------- projection (§087) ----------------
    def connector_room(self):
        caps = [{"capability_id": c["capability_id"],
                 "system": c["system_id"],
                 "operation": c["operation"]["operation_id"],
                 "side_effect_class": c["side_effect_class"],
                 "truth_state": c["truth_state"],
                 "authorization_state": c["authorization_state"],
                 "breaker": self._breaker(
                     c["capability_id"])["state"]}
                for c in self._d["capabilities"].values()]
        conns = [{"connection_id": x["connection_id"],
                  "system": x["system_id"],
                  "connection_state": x["connection_state"],
                  "account": x["account_id"]}
                 for x in self._d["connections"].values()]
        return {"surface": "CONNECTOR_ROOM",
                "capabilities": caps, "connections": conns,
                "quarantined": len(self._d["quarantine"]),
                "credential_nature": CredentialStore.NATURE,
                "forbidden": dict(FORBIDDEN_SYSTEMS),
                "truth_note": "projection only — the Vault is never "
                              "the source of truth (§087); "
                              "connection truth never upgraded "
                              "(§019)",
                "authority_note": "VAULT != AUTHORITY; an adapter "
                                  "does not create authority (§008)"}
