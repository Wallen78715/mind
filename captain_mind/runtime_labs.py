"""CM-02G — Monitoring, Executive Integration, Continuous Ops Lab.

Monitoring reports per-system truth from real state only — no "ALL
SYSTEMS GREEN" summaries (reconstruction §140). Material runtime
problems surface into CM-02F attention with evidence. The lab is a
deterministic SYNTHETIC exercise of the runtime against an injectable
clock — never presented as production operations (§141).
"""


class RuntimeMonitor:
    def __init__(self, kernel, runtime, temporal, conditions, events):
        self.k = kernel
        self.rt = runtime
        self.temporal = temporal
        self.conditions = conditions
        self.events = events

    def runtime_status(self):
        by_state = {}
        for w in self.rt._d["work"].values():
            by_state[w["status"]] = by_state.get(w["status"], 0) + 1
        now = self.k.clock.now()
        unknown_ages = [now - w["updated_at"]
                        for w in self.rt._d["work"].values()
                        if w["status"] == "UNKNOWN_EXECUTION"]
        active_leases = [l for l in self.rt._d["leases"].values()
                         if not l["released"] and
                         l["expires_at"] > now]
        return {"work_by_state": by_state,
                "active_leases": len(active_leases),
                "dead_letters": len(self.rt._d["dead_letter"]),
                "oldest_unknown_execution_age":
                    max(unknown_ages) if unknown_ages else None,
                "schedules": len(self.temporal._d["schedules"]),
                "watchers": len(self.conditions._d["watchers"]),
                "event_quarantine": len(self.events._d["quarantine"]),
                "kill_switch_active":
                    self.k.founder_commands.kill_switch_active(),
                "summary_note": "per-system truth only — no ALL "
                                "SYSTEMS GREEN claims"}

    def surface_material_problems(self):
        """Reconstruction §140: real runtime problems become CM-02F
        attention items with evidence."""
        raised = []
        st = self.runtime_status()
        if st["dead_letters"]:
            ev = self.k.world.add_evidence(
                "RUNTIME_EVIDENCE", "runtime:dead_letter",
                description=f"{st['dead_letters']} dead-lettered "
                            "work item(s) awaiting review")
            a = self.k.executive_state.raise_attention(
                f"runtime dead letters: {st['dead_letters']}",
                "MATERIAL", evidence_id=ev["evidence_id"])
            raised.append(a["attention_id"])
        if st["oldest_unknown_execution_age"] is not None:
            ev = self.k.world.add_evidence(
                "RUNTIME_EVIDENCE", "runtime:unknown_execution",
                description="UNKNOWN_EXECUTION awaiting "
                            "reconciliation")
            a = self.k.executive_state.raise_attention(
                "UNKNOWN_EXECUTION work awaiting reconciliation",
                "CRITICAL", evidence_id=ev["evidence_id"])
            raised.append(a["attention_id"])
        return {"raised": raised}


class ContinuousOpsLab:
    """Reconstruction §141: deterministic SYNTHETIC continuous
    operations exercise against the injectable clock."""

    def __init__(self, kernel):
        self.k = kernel

    def run(self, seed=2026):
        k = self.k
        clock = k.clock
        t0 = clock.now()
        clock.freeze(1_760_000_000.0)  # deterministic epoch
        counts = {"scheduled_fires": 0, "missed_skipped": 0,
                  "toctou_blocks": 0, "kill_blocks": 0,
                  "lease_expiries": 0, "reconciliations": 0,
                  "storm_deferred": 0, "critical_preserved": 0,
                  "spoofs_rejected": 0, "restart_recoveries": 0,
                  "dst_fires": 0}
        events = []
        try:
            # authority + command substrate
            appr = k.authority.record(
                "EBRAHIM", "EBRAHIM_APPROVAL", "ops-lab:work",
                "synthetic lab approval")
            cmd = k.founder_commands.compile(
                "Handle the ops-lab maintenance")
            wk = k.runtime.register_worker("LOCAL_EXECUTOR",
                                           capacity=4)
            # 1) periodic schedule fires; backward clock no-dup
            s = k.temporal.create_schedule(
                None, {"work_type": "LAB_TASK",
                       "material": True, "max_attempts": 2},
                cmd["command_id"], "ops-lab:work", "PERIODIC", "UTC",
                first_run_epoch=clock.now() + 10,
                interval_seconds=100,
                missed_run_policy="CATCH_UP_BOUNDED",
                catch_up_bound=2)
            clock.advance(15)
            r = k.temporal.tick()
            counts["scheduled_fires"] += len(r["spawned"])
            clock.advance(-30)  # §056 backward
            r2 = k.temporal.tick()
            assert not r2["spawned"], "backward clock duplicated work"
            events.append("backward clock: zero duplicate fires")
            clock.advance(30 + 350)  # far forward: missed runs
            r3 = k.temporal.tick()
            counts["scheduled_fires"] += len(r3["spawned"])
            counts["missed_skipped"] += max(
                0, 3 - len(r3["spawned"]))
            events.append(f"clock-forward: {len(r3['spawned'])} "
                          "bounded catch-up fires, storm avoided")
            # 2) DST-crossing daily schedule (America/New_York 2026)
            import datetime as _dt
            from zoneinfo import ZoneInfo as _Z
            ny = _Z("America/New_York")
            pre = _dt.datetime(2026, 3, 7, 9, 0, tzinfo=ny)
            clock.freeze(pre.timestamp())
            s2 = k.temporal.create_schedule(
                None, {"work_type": "LAB_DAILY", "material": False},
                None, None, "DAILY_AT", "America/New_York",
                daily_at="09:30")
            clock.advance(40 * 60)  # 9:40 → fire 1 (9:30 passed)
            f1 = k.temporal.tick()
            f1["spawned"] = [
                wid for wid in f1["spawned"]
                if (k.runtime.work(wid).get("schedule_provenance")
                    or {}).get("schedule_id") == s2["schedule_id"]]
            nxt = _dt.datetime.fromtimestamp(
                k.temporal._s(s2["schedule_id"])["next_run"], ny)
            assert (nxt.hour, nxt.minute) == (9, 30), \
                f"DST wall-clock drift: {nxt}"
            counts["dst_fires"] += len(f1["spawned"])
            events.append("DST transition 2026-03-08: next run stays "
                          "09:30 wall clock across spring-forward")
            # 3) authority TOCTOU: approve → queue → revoke → blocked
            w = k.runtime.create_work(
                "MATERIAL_OP", authority_ref="ops-lab:work",
                material=True, side_effect_possible=True)
            k.runtime.mark_ready(w["work_id"])
            k.authority.record("EBRAHIM", "EBRAHIM_REVOCATION",
                               "ops-lab:work", "revoked mid-queue")
            lease_try = None
            try:
                lease_try = k.runtime.acquire_lease(
                    w["work_id"], wk["worker_id"])
                k.runtime.start_attempt(lease_try["lease_id"])
            except Exception:
                counts["toctou_blocks"] += 1
                events.append("authority TOCTOU: revocation between "
                              "queue and execution BLOCKED the run")
            k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                               "ops-lab:work", "re-approved")
            # 4) kill TOCTOU
            w2 = k.runtime.create_work(
                "MATERIAL_OP2", authority_ref="ops-lab:work",
                material=True)
            k.runtime.mark_ready(w2["work_id"])
            kst = k.authority.record(
                "EBRAHIM", "EBRAHIM_APPROVAL", "captain:kill_switch",
                "lab kill")
            k.founder_commands.kill_switch_engage(kst["id"])
            try:
                k.runtime.acquire_lease(w2["work_id"],
                                        wk["worker_id"])
            except Exception:
                counts["kill_blocks"] += 1
                events.append("kill TOCTOU: no lease after kill "
                              "became authoritative")
            rel = k.authority.record(
                "EBRAHIM", "EBRAHIM_REVOCATION",
                "captain:kill_switch", "lab release")
            k.founder_commands.kill_switch_release(rel["id"])
            # 5) lease expiry with side-effect uncertainty
            k.runtime.mark_ready(w2["work_id"])
            w3 = k.runtime.create_work(
                "SIDE_EFFECT_OP", authority_ref="ops-lab:work",
                material=True, side_effect_possible=True)
            k.runtime.mark_ready(w3["work_id"])
            l3 = k.runtime.acquire_lease(w3["work_id"],
                                         wk["worker_id"],
                                         lease_seconds=5)
            k.runtime.start_attempt(l3["lease_id"])
            clock.advance(10)
            rc = k.runtime.reclaim_expired()
            counts["lease_expiries"] += len(rc)
            assert rc and rc[0]["classified"] == \
                "UNKNOWN_EXECUTION", rc
            re = k.runtime.retry_eligible(w3["work_id"])
            assert not re["eligible"], "retried before reconciling"
            ev = k.world.add_evidence(
                "RUNTIME_EVIDENCE", "lab:effect-probe",
                description="synthetic probe confirms effect landed")
            k.runtime.reconcile(w3["work_id"],
                                effect_evidence=ev["evidence_id"])
            counts["reconciliations"] += 1
            events.append("expired lease → UNKNOWN_EXECUTION → "
                          "reconciled to SUCCEEDED on evidence; no "
                          "blind retry")
            # 6) event storm with critical survival
            batch = [{"event_type": "NOISE"} for _ in range(200)]
            batch.insert(50, {"event_type": "KILL_SWITCH"})
            batch.insert(120, {"event_type": "REVOCATION"})
            st = k.events.storm_intake(batch, budget=10)
            counts["storm_deferred"] += st["deferred"]
            counts["critical_preserved"] += st["critical_preserved"]
            assert st["critical_preserved"] == 2
            # 7) worker spoof
            wk2 = k.runtime.register_worker("VERIFIER")
            l4 = k.runtime.acquire_lease(w2["work_id"],
                                         wk["worker_id"])
            a4 = k.runtime.start_attempt(l4["lease_id"])
            try:
                k.runtime.submit_result(
                    l4["lease_id"], wk2["worker_id"],
                    a4["attempt_id"], execution_status="SUCCEEDED")
            except Exception:
                counts["spoofs_rejected"] += 1
                events.append("worker spoof: foreign identity result "
                              "REFUSED")
            k.runtime.submit_result(
                l4["lease_id"], wk["worker_id"], a4["attempt_id"],
                execution_status="SUCCEEDED",
                evidence_ref=k.world.add_evidence(
                    "RUNTIME_EVIDENCE", "lab:w2")["evidence_id"])
            # 8) restart recovery mid-flight
            w5 = k.runtime.create_work(
                "LOCAL_CALC", material=False)
            k.runtime.mark_ready(w5["work_id"])
            l5 = k.runtime.acquire_lease(w5["work_id"],
                                         wk["worker_id"],
                                         lease_seconds=5)
            k.runtime.start_attempt(l5["lease_id"])
            clock.advance(10)
            from .runtime_core import OperationalRuntime
            rt2 = OperationalRuntime(k)  # simulated restart
            w5r = rt2.work(w5["work_id"])
            assert w5r["status"] == "FAILED_RETRYABLE", w5r["status"]
            counts["restart_recoveries"] += 1
            events.append("restart: mid-flight local work recovered "
                          "as FAILED_RETRYABLE; side-effect work "
                          "would classify UNKNOWN_EXECUTION")
        finally:
            clock.unfreeze()
        return {"label": "SYNTHETIC CONTINUOUS OPERATIONS LAB — "
                         "deterministic, injectable clock; not "
                         "production operations",
                "seed": seed, "counts": counts, "events": events,
                "runtime_seconds": max(0.0, __import__(
                    "time").time() - t0 if t0 < 1_700_000_000
                    else 0.0)}
