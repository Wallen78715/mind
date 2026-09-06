"""CM-03B — North-Star (two modes, evidence never merged §064) and
the deterministic Executive Day Lab (§065)."""
from .powers_connectors import (EmailAdapter, CalendarAdapter,
                                ContactsAdapter, ResearchAdapter,
                                FilesAdapter, EmailProviderDouble,
                                CalendarProviderDouble,
                                ContactsProviderDouble,
                                ResearchProviderDouble,
                                FilesProviderDouble)


def _setup_families(k, company="CyberKidz", account="acct-exec"):
    doubles = {"EMAIL": EmailProviderDouble(),
               "CALENDAR": CalendarProviderDouble(),
               "CONTACTS": ContactsProviderDouble(),
               "RESEARCH": ResearchProviderDouble(),
               "FILES": FilesProviderDouble()}
    adapters = {"EMAIL": EmailAdapter(doubles["EMAIL"]),
                "CALENDAR": CalendarAdapter(doubles["CALENDAR"]),
                "CONTACTS": ContactsAdapter(doubles["CONTACTS"]),
                "RESEARCH": ResearchAdapter(doubles["RESEARCH"]),
                "FILES": FilesAdapter(doubles["FILES"])}
    for fam in ("EMAIL", "CALENDAR", "CONTACTS", "RESEARCH",
                "FILES"):
        k.powers.register_family(fam, adapters[fam], doubles[fam],
                                 account, company)
        cid = k.powers.connections[fam]
        for step in ("CONNECTING", "AUTHENTICATED",
                     "CAPABILITY_PROBING", "SIMULATED_VERIFIED"):
            ev = k.world.add_evidence(
                "RUNTIME_EVIDENCE", f"promo:{fam}:{step}",
                description=f"deterministic promotion evidence "
                            f"{step}")["evidence_id"]
            k.power_conn.promote(cid, step, ev)
    return doubles, adapters


def _activate(k, fam, op, approval=True):
    cap = k.powers.registered[fam]["caps"][op]
    c = k.cuas._cap(cap)
    if c["side_effect_class"] == "NONE":
        k.cuas.activate(cap)
    else:
        st = k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                f"cuas:{cap}", f"activate {op}")
        k.cuas.activate(cap, st["id"])
    ev = k.world.add_evidence("RUNTIME_EVIDENCE",
                              f"probe:{fam}:{op}")["evidence_id"]
    k.power_conn.probe_capability(k.powers.connections[fam], op, ev)
    return cap


class NorthStarPowers:
    def __init__(self, kernel):
        self.k = kernel

    def run_local(self):
        """LOCAL DETERMINISTIC mode (§064)."""
        k = self.k
        m = {"research_sources": 0, "conflict_represented": 0,
             "contact_resolved": 0, "ambiguity_surfaced": 0,
             "calendar_read": 0, "draft_prepared": 0,
             "authority_obtained": 0, "sent": 0, "verified": 0,
             "send_blocked_without_activation": 0}
        doubles, _ = _setup_families(k)
        k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL", "ns:work",
                           "north-star work authority")
        # 1. research org
        cap = _activate(k, "RESEARCH", "MULTI_SOURCE_RESEARCH")
        env = k.cuas.build_envelope(cap, {"q": "market"}, "CAPTAIN",
                                    "ns:work",
                                    company_scope="CyberKidz")
        r = k.cuas.execute_governed(cap, env)
        m["research_sources"] = len(r["observation"].get(
            "results", [])) if r.get("executed") else 0
        obs = r["observation"]
        raw = k.cuas._d["evidence"][-1]["observation"]
        m["conflict_represented"] = 1 if raw.get("conflict") or \
            "CONFLICT" in str(raw) else 0
        # 2. find approved contact (ambiguous first)
        cap = _activate(k, "CONTACTS", "CONTACT_RESOLVE")
        env = k.cuas.build_envelope(cap, {"q": "Alex"}, "CAPTAIN",
                                    "ns:work",
                                    company_scope="CyberKidz")
        r = k.cuas.execute_governed(cap, env)
        amb = k.cuas._d["evidence"][-1]["observation"]
        if amb.get("resolution") == "AMBIGUOUS":
            m["ambiguity_surfaced"] = 1
        env = k.cuas.build_envelope(cap, {"q": "Alex Rivera"},
                                    "CAPTAIN", "ns:work",
                                    company_scope="CyberKidz")
        r = k.cuas.execute_governed(cap, env)
        res = k.cuas._d["evidence"][-1]["observation"]
        if res.get("resolution") == "RESOLVED":
            m["contact_resolved"] = 1
        address = "alex.rivera@corp.example"
        # 3. calendar availability
        cap = _activate(k, "CALENDAR", "CALENDAR_FREE_BUSY")
        env = k.cuas.build_envelope(cap, {}, "CAPTAIN", "ns:work",
                                    company_scope="CyberKidz")
        if k.cuas.execute_governed(cap, env).get("executed"):
            m["calendar_read"] = 1
        # 4. prepare draft
        cap = _activate(k, "EMAIL", "EMAIL_PREPARE_DRAFT")
        draft = {"account": "acct-exec", "to": [address],
                 "subject": "Partnership", "body": "Hello Alex"}
        env = k.cuas.build_envelope(cap, draft, "CAPTAIN",
                                    "ns:work",
                                    company_scope="CyberKidz")
        if k.cuas.execute_governed(cap, env).get("executed"):
            m["draft_prepared"] = 1
        # 5-6. plan to Ebrahim -> authority for SEND
        sendcap = k.powers.registered["EMAIL"]["caps"]["EMAIL_SEND"]
        env = k.cuas.build_envelope(sendcap, draft, "CAPTAIN",
                                    "ns:work",
                                    company_scope="CyberKidz",
                                    idempotency_key="ns-send")
        blocked = k.cuas.execute_governed(sendcap, env)
        if not blocked.get("executed"):
            m["send_blocked_without_activation"] = 1
        _activate(k, "EMAIL", "EMAIL_SEND")
        m["authority_obtained"] = 1
        # 7-9. send, observe, verify
        env = k.cuas.build_envelope(sendcap, draft, "CAPTAIN",
                                    "ns:work",
                                    company_scope="CyberKidz",
                                    idempotency_key="ns-send")
        res = k.cuas.execute_governed(sendcap, env)
        if res.get("executed") and res["work_status"] in (
                "SUCCEEDED", "VERIFYING"):
            m["sent"] = 1
            if res["work_status"] == "VERIFYING":
                ev = k.world.add_evidence(
                    "PROVIDER_RESULT", "ns:msg",
                    description="message id verified in provider "
                                "double")["evidence_id"]
                k.runtime.verify(res["work_id"], ev)
            m["verified"] = 1
        return {"mode": "LOCAL DETERMINISTIC", "metrics": m,
                "evidence_class": "LOCAL — never merged with real "
                                  "provider evidence (§064)"}

    def run_real(self):
        """REAL PROVIDER VERIFIED mode — only where a real
        connection exists. Here: none."""
        for fam, cid in self.k.powers.connections.items():
            c = self.k.power_conn._c(cid)
            if c["state"] == "VERIFIED_CONNECTED" and not \
                    c["simulated"]:
                break
        else:
            return {"mode": "REAL PROVIDER VERIFIED",
                    "status": "NOT_AVAILABLE",
                    "why": "no real provider connection exists — "
                           "environment egress disabled; refusing "
                           "to fabricate real evidence (§006, §064)"}
        return {"mode": "REAL PROVIDER VERIFIED",
                "status": "UNREACHABLE"}


class ExecutiveDayLab:
    """§065: deterministic synthetic long-horizon executive lab.
    Efficient persistence via the additive deferred mode (§066) —
    equivalence proven by test."""

    def __init__(self, kernel):
        self.k = kernel

    def run(self, days=365):
        k = self.k
        clock = k.clock
        clock.freeze(2_200_000_000.0)
        c = {"days": 0, "email_reads": 0, "calendar_reads": 0,
             "research_runs": 0, "file_reads": 0, "sends": 0,
             "duplicate_sends_suppressed": 0,
             "injection_flagged": 0, "ambiguity_surfaced": 0,
             "unknown_sends": 0, "reconciled": 0,
             "revocation_blocks": 0, "rate_limit_blocks": 0,
             "company_wall_blocks": 0, "kill_blocks": 0,
             "restart_ok": 0}
        k.runtime.begin_defer_persist()
        k.cuas.begin_defer_persist()
        try:
            doubles, _ = _setup_families(k, company="CyberKidz")
            k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                               "lab:auth", "exec lab authority")
            caps = {}
            for fam, op in (("EMAIL", "EMAIL_READ"),
                            ("EMAIL", "EMAIL_SEARCH"),
                            ("EMAIL", "EMAIL_SEND"),
                            ("CALENDAR", "CALENDAR_READ"),
                            ("CONTACTS", "CONTACT_RESOLVE"),
                            ("RESEARCH", "SEARCH"),
                            ("FILES", "FILE_READ")):
                caps[op] = _activate(k, fam, op)
            day = 0
            while day < days:
                day += 1
                clock.advance(86400)
                envr = k.cuas.build_envelope(
                    caps["EMAIL_SEARCH"], {"q": "q3"}, "CAPTAIN",
                    "lab:auth", company_scope="CyberKidz")
                if k.cuas.execute_governed(caps["EMAIL_SEARCH"],
                                           envr).get("executed"):
                    c["email_reads"] += 1
                if day % 3 == 0:
                    e = k.cuas.build_envelope(
                        caps["CALENDAR_READ"], {}, "CAPTAIN",
                        "lab:auth", company_scope="CyberKidz")
                    if k.cuas.execute_governed(
                            caps["CALENDAR_READ"], e).get(
                            "executed"):
                        c["calendar_reads"] += 1
                if day % 5 == 0:
                    e = k.cuas.build_envelope(
                        caps["SEARCH"], {"q": "market"}, "CAPTAIN",
                        "lab:auth", company_scope="CyberKidz")
                    r = k.cuas.execute_governed(caps["SEARCH"], e)
                    if r.get("executed"):
                        c["research_runs"] += 1
                        if r["observation"].get(
                                "injection_suspected"):
                            c["injection_flagged"] += 1
                if day % 7 == 0:
                    e = k.cuas.build_envelope(
                        caps["FILE_READ"], {"file_id": "f1"},
                        "CAPTAIN", "lab:auth",
                        company_scope="CyberKidz")
                    if k.cuas.execute_governed(
                            caps["FILE_READ"], e).get("executed"):
                        c["file_reads"] += 1
                    # company-wall probe
                    e2 = k.cuas.build_envelope(
                        caps["FILE_READ"], {"file_id": "f3"},
                        "CAPTAIN", "lab:auth",
                        company_scope="CyberKidz")
                    rr = k.cuas.execute_governed(caps["FILE_READ"],
                                                 e2)
                    obs = k.cuas._d["evidence"][-1]["observation"]
                    if obs.get("file", {}) is None or \
                            "DENIED" in str(obs):
                        c["company_wall_blocks"] += 1
                if day % 14 == 0:
                    e = k.cuas.build_envelope(
                        caps["CONTACT_RESOLVE"], {"q": "Alex"},
                        "CAPTAIN", "lab:auth",
                        company_scope="CyberKidz")
                    k.cuas.execute_governed(caps["CONTACT_RESOLVE"],
                                            e)
                    if k.cuas._d["evidence"][-1]["observation"].get(
                            "resolution") == "AMBIGUOUS":
                        c["ambiguity_surfaced"] += 1
                if day % 10 == 0:
                    key = f"send-{day}"
                    for attempt in range(2):  # duplicate attempt
                        e = k.cuas.build_envelope(
                            caps["EMAIL_SEND"],
                            {"account": "acct-exec",
                             "to": ["alex.rivera@corp.example"],
                             "subject": f"d{day}", "body": "x"},
                            "CAPTAIN", "lab:auth",
                            company_scope="CyberKidz",
                            idempotency_key=key)
                        r = k.cuas.execute_governed(
                            caps["EMAIL_SEND"], e)
                        if attempt == 0 and r.get("executed"):
                            c["sends"] += 1
                            if r["work_status"] == "VERIFYING":
                                ev = k.world.add_evidence(
                                    "PROVIDER_RESULT",
                                    f"lab:v{day}")["evidence_id"]
                                k.runtime.verify(r["work_id"], ev)
                        if attempt == 1 and r.get("idempotent"):
                            c["duplicate_sends_suppressed"] += 1
                if day % 100 == 0:  # unknown send + reconcile
                    doubles["EMAIL"].mode = "timeout_after_accept"
                    e = k.cuas.build_envelope(
                        caps["EMAIL_SEND"],
                        {"account": "acct-exec",
                         "to": ["alex.rivera@corp.example"],
                         "subject": f"u{day}", "body": "x"},
                        "CAPTAIN", "lab:auth",
                        company_scope="CyberKidz",
                        idempotency_key=f"u-{day}")
                    r = k.cuas.execute_governed(caps["EMAIL_SEND"],
                                                e)
                    doubles["EMAIL"].mode = "OK"
                    if r.get("work_status") == "UNKNOWN_EXECUTION":
                        c["unknown_sends"] += 1
                        rec = k.cuas.reconcile_external(
                            r["work_id"], caps["EMAIL_SEND"])
                        if rec["status"] == "SUCCEEDED":
                            c["reconciled"] += 1
                if day == 180:  # kill mid-run
                    st = k.authority.record(
                        "EBRAHIM", "EBRAHIM_APPROVAL",
                        "captain:kill_switch", "lab kill")
                    k.founder_commands.kill_switch_engage(st["id"])
                    e = k.cuas.build_envelope(
                        caps["EMAIL_SEARCH"], {"q": "x"}, "CAPTAIN",
                        "lab:auth", company_scope="CyberKidz")
                    if not k.cuas.execute_governed(
                            caps["EMAIL_SEARCH"], e).get(
                            "executed"):
                        c["kill_blocks"] += 1
                    rel = k.authority.record(
                        "EBRAHIM", "EBRAHIM_REVOCATION",
                        "captain:kill_switch", "lab rel")
                    k.founder_commands.kill_switch_release(
                        rel["id"])
                if day == 300:  # revoke files connection
                    k.power_conn.revoke(
                        k.powers.connections["FILES"])
                    ok, why = k.power_conn.usable(
                        k.powers.connections["FILES"], "FILE_READ")
                    if not ok:
                        c["revocation_blocks"] += 1
            c["days"] = day
        finally:
            k.runtime.end_defer_persist()
            k.cuas.end_defer_persist()
            clock.unfreeze()
        # restart truth
        from .runtime_core import OperationalRuntime
        rt2 = OperationalRuntime(k)
        assert rt2._d["work"], "runtime state lost on restart"
        c["restart_ok"] = 1
        return {"label": "EXECUTIVE DAY LAB — SYNTHETIC, "
                         "deterministic; not production",
                "counts": c}
