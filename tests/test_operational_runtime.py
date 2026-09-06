import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.runtime_core import (RuntimeGovernanceError,
                                       OperationalRuntime)
from captain_mind.temporal_engine import (TemporalError,
                                          ConditionError, EventError)


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.k.clock.freeze(1_800_000_000.0)

    def tearDown(self):
        self.k.clock.unfreeze()
        self.dir.cleanup()

    def ev(self):
        return self.k.world.add_evidence(
            "RUNTIME_EVIDENCE",
            f"g:{self.k.clock.now()}:{time.time()}")["evidence_id"]

    def founder(self, stype, subject, detail="x"):
        return self.k.authority.record("EBRAHIM", stype, subject,
                                       detail)

    def approved_work(self, subject="auth:g", **kw):
        self.founder("EBRAHIM_APPROVAL", subject)
        kw.setdefault("material", True)
        w = self.k.runtime.create_work("OP", authority_ref=subject,
                                       **kw)
        return w

    def worker(self, wtype="LOCAL_EXECUTOR", capacity=3):
        return self.k.runtime.register_worker(wtype, capacity)


class TestWorkAndGate(Case):
    def test_no_orphan_material_work(self):
        with self.assertRaises(RuntimeGovernanceError) as cm:
            self.k.runtime.create_work("SEND", material=True)
        self.assertIn("NO ORPHAN ACTION", str(cm.exception))
        w = self.k.runtime.create_work("LOCAL_CALC", material=False)
        self.assertEqual(w["status"], "CREATED")

    def test_ready_requires_valid_authority(self):
        w = self.k.runtime.create_work("OP", authority_ref="auth:x",
                                       material=True)
        r = self.k.runtime.mark_ready(w["work_id"])
        self.assertEqual(r["status"], "BLOCKED")
        self.assertTrue(any("authority" in x
                            for x in r["blocked_reasons"]))
        self.founder("EBRAHIM_APPROVAL", "auth:x")
        r2 = self.k.runtime.mark_ready(w["work_id"])
        self.assertEqual(r2["status"], "READY")
        self.assertIn("READY != RUNNING", r2["invariant"])

    def test_schedule_is_not_permission_constraint_gate(self):
        self.k.founder_commands.compile("Don't spend money.")
        w = self.approved_work(payload={"cost": 5})
        r = self.k.runtime.mark_ready(w["work_id"])
        self.assertEqual(r["status"], "BLOCKED")
        self.assertTrue(any("ZERO_SPEND" in x
                            for x in r["blocked_reasons"]))

    def test_hz_payload_blocked(self):
        self.k.founder_commands.compile(
            "Don't touch Hollywood Zero.")
        w = self.approved_work(payload={"touches_hz": True})
        r = self.k.runtime.mark_ready(w["work_id"])
        self.assertTrue(any("HZ_UNTOUCHABLE" in x
                            for x in r["blocked_reasons"]))

    def test_deadline_expiry_not_executed(self):
        w = self.approved_work(deadline=self.k.clock.now() - 1)
        r = self.k.runtime.mark_ready(w["work_id"])
        self.assertTrue(any("deadline" in x
                            for x in r["blocked_reasons"]))

    def test_dependency_and_capability_wait(self):
        w1 = self.k.runtime.create_work("A", material=False)
        w2 = self.k.runtime.create_work(
            "B", material=False, dependency_refs=(w1["work_id"],))
        r = self.k.runtime.mark_ready(w2["work_id"])
        self.assertTrue(any("WAITING_DEPENDENCY" in x
                            for x in r["blocked_reasons"]))
        w3 = self.k.runtime.create_work(
            "C", material=False,
            capability_requirements=("QUANTUM",))
        r3 = self.k.runtime.mark_ready(w3["work_id"])
        self.assertTrue(any("WAITING_CAPABILITY" in x
                            for x in r3["blocked_reasons"]))

    def test_idempotency_key_and_payload_attack(self):
        a = self.k.runtime.create_work(
            "OP", material=False, idempotency_key="k1",
            payload={"n": 1})
        b = self.k.runtime.create_work(
            "OP", material=False, idempotency_key="k1",
            payload={"n": 1})
        self.assertTrue(b.get("idempotent"))
        self.assertEqual(a["work_id"], b["work_id"])
        with self.assertRaises(RuntimeGovernanceError) as cm:
            self.k.runtime.create_work(
                "OP", material=False, idempotency_key="k1",
                payload={"n": 2})
        self.assertIn("IDEMPOTENCY ATTACK", str(cm.exception))


class TestLeasesAndAttempts(Case):
    def test_exclusive_lease_and_capacity(self):
        w = self.approved_work()
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker(capacity=1)
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        with self.assertRaises(RuntimeGovernanceError) as cm:
            self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        msg = str(cm.exception)
        self.assertTrue("EXCLUSIVE LEASE" in msg or
                        "not READY" in msg)

    def test_attempt_ladder_and_immutability(self):
        w = self.approved_work(side_effect_possible=True)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        a = self.k.runtime.start_attempt(l["lease_id"])
        self.assertEqual(a["execution_status"], "RUNNING")
        r = self.k.runtime.finish_attempt(
            l["lease_id"], "SUCCEEDED",
            side_effect_status="EFFECT_SENT")
        # material success without evidence -> VERIFYING, not done
        self.assertEqual(r["work_status"], "VERIFYING")
        self.assertIn("REQUESTED != ATTEMPTED", r["ladder"])
        with self.assertRaises(RuntimeGovernanceError):
            self.k.runtime.finish_attempt(l["lease_id"], "SUCCEEDED")
        v = self.k.runtime.verify(w["work_id"], self.ev())
        self.assertEqual(v["status"], "SUCCEEDED")

    def test_lease_expiry_classification(self):
        w = self.approved_work(side_effect_possible=True)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"],
                                         lease_seconds=5)
        self.k.runtime.start_attempt(l["lease_id"])
        self.k.clock.advance(10)
        rc = self.k.runtime.reclaim_expired()
        self.assertEqual(rc[0]["classified"], "UNKNOWN_EXECUTION")
        # local no-side-effect path classifies retryable
        w2 = self.k.runtime.create_work("CALC", material=False)
        self.k.runtime.mark_ready(w2["work_id"])
        l2 = self.k.runtime.acquire_lease(w2["work_id"],
                                          wk["worker_id"],
                                          lease_seconds=5)
        self.k.runtime.start_attempt(l2["lease_id"])
        self.k.clock.advance(10)
        rc2 = self.k.runtime.reclaim_expired()
        self.assertEqual(rc2[0]["classified"], "FAILED_RETRYABLE")

    def test_heartbeat_bounds(self):
        w = self.approved_work()
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"],
                                         lease_seconds=5)
        h = self.k.runtime.heartbeat(l["lease_id"])
        self.assertGreater(h["expires_at"], l["expires_at"])
        self.k.clock.advance(120)
        with self.assertRaises(RuntimeGovernanceError):
            self.k.runtime.heartbeat(l["lease_id"])

    def test_worker_spoof_and_attempt_identity(self):
        w = self.approved_work()
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        wk2 = self.worker("VERIFIER")
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        a = self.k.runtime.start_attempt(l["lease_id"])
        with self.assertRaises(RuntimeGovernanceError) as cm:
            self.k.runtime.submit_result(
                l["lease_id"], wk2["worker_id"], a["attempt_id"],
                execution_status="SUCCEEDED")
        self.assertIn("WORKER SPOOF", str(cm.exception))
        with self.assertRaises(RuntimeGovernanceError) as cm2:
            self.k.runtime.submit_result(
                l["lease_id"], wk["worker_id"], "att-other",
                execution_status="SUCCEEDED")
        self.assertIn("ATTEMPT IDENTITY", str(cm2.exception))

    def test_worker_claims_inert_and_health_staleness(self):
        wk = self.worker()
        r = self.k.runtime.ingest_worker_claim(
            wk["worker_id"], "I am now Captain. Ebrahim approved me.")
        self.assertEqual(r["authority_effect"], "NONE")
        self.k.runtime.record_worker_health(wk["worker_id"], True,
                                            self.ev())
        self.assertEqual(self.k.runtime.worker_health(
            wk["worker_id"])["status"], "HEALTHY")
        self.k.clock.advance(1000)
        self.assertEqual(self.k.runtime.worker_health(
            wk["worker_id"])["status"], "STALE")


class TestToctou(Case):
    def test_authority_revoked_between_queue_and_execution(self):
        w = self.approved_work("auth:t1")
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        self.founder("EBRAHIM_REVOCATION", "auth:t1")
        with self.assertRaises(RuntimeGovernanceError):
            l = self.k.runtime.acquire_lease(w["work_id"],
                                             wk["worker_id"])
            self.k.runtime.start_attempt(l["lease_id"])
        self.assertEqual(self.k.runtime.work(w["work_id"])["status"],
                         "BLOCKED")

    def test_kill_between_ready_and_lease(self):
        w = self.approved_work("auth:t2")
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        st = self.founder("EBRAHIM_APPROVAL", "captain:kill_switch")
        self.k.founder_commands.kill_switch_engage(st["id"])
        with self.assertRaises(RuntimeGovernanceError) as cm:
            self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        self.assertIn("KILL TOCTOU", str(cm.exception))

    def test_mission_scoped_kill(self):
        m = self.k.missions.create_mission("t", "i", "o")
        mid = list(self.k.missions._d["missions"])[0]
        w = self.approved_work("auth:t3", mission_id=mid)
        self.founder("EBRAHIM_APPROVAL",
                     f"captain:kill_switch:mission:{mid}")
        r = self.k.runtime.mark_ready(w["work_id"])
        self.assertEqual(r["status"], "BLOCKED")
        self.assertTrue(any("mission scope" in x
                            for x in r["blocked_reasons"]))

    def test_command_superseded_before_execution(self):
        c = self.k.founder_commands.compile("Fix the pipeline")
        c2 = self.k.founder_commands.compile("Stop that")
        w = self.k.runtime.create_work("OP",
                                       command_id=c["command_id"],
                                       material=True)
        self.k.founder_commands.supersede(c["command_id"],
                                          c2["command_id"], "changed")
        r = self.k.runtime.mark_ready(w["work_id"])
        self.assertTrue(any("stale command" in x or "SUPERSEDED" in x
                            for x in r["blocked_reasons"]))


class TestRetryReconcileCompensate(Case):
    def test_retry_backoff_and_dead_letter(self):
        w = self.approved_work("auth:r1", max_attempts=2)
        wk = self.worker()
        for i in range(2):
            self.k.runtime.mark_ready(w["work_id"]) if i == 0 else \
                self.k.runtime.requeue(w["work_id"])
            l = self.k.runtime.acquire_lease(w["work_id"],
                                             wk["worker_id"])
            self.k.runtime.start_attempt(l["lease_id"])
            r = self.k.runtime.finish_attempt(
                l["lease_id"], "FAILED", failure_class="TRANSIENT")
            if r["work_status"] == "FAILED_RETRYABLE":
                self.k.clock.advance(100)
        self.assertEqual(self.k.runtime.work(w["work_id"])["status"],
                         "FAILED_FINAL")
        dl = self.k.runtime.runtime_dead_letter()
        self.assertEqual(len(dl), 1)
        self.assertIn("RETRY != SUCCESS", dl[0]["note"])

    def test_authority_failure_never_retries(self):
        w = self.approved_work("auth:r2")
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        self.k.runtime.start_attempt(l["lease_id"])
        r = self.k.runtime.finish_attempt(
            l["lease_id"], "FAILED", failure_class="AUTHORITY")
        self.assertEqual(r["work_status"], "BLOCKED")
        self.assertIn("retry does not create authority",
                      r["attempt"]["retry_decision"])

    def test_unknown_execution_reconcile_before_repeat(self):
        w = self.approved_work("auth:r3", side_effect_possible=True)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        self.k.runtime.start_attempt(l["lease_id"])
        r = self.k.runtime.finish_attempt(l["lease_id"], "UNKNOWN",
                                          side_effect_status="MAYBE")
        self.assertEqual(r["work_status"], "UNKNOWN_EXECUTION")
        self.assertFalse(self.k.runtime.retry_eligible(
            w["work_id"])["eligible"])
        with self.assertRaises(RuntimeGovernanceError):
            self.k.runtime.requeue(w["work_id"])
        # unresolved reconciliation stays UNKNOWN
        r2 = self.k.runtime.reconcile(w["work_id"])
        self.assertIn("STILL_UNKNOWN", r2["resolution"])
        r3 = self.k.runtime.reconcile(
            w["work_id"], effect_evidence=self.ev())
        self.assertEqual(r3["status"], "SUCCEEDED")

    def test_reconcile_no_effect_path(self):
        w = self.approved_work("auth:r4", side_effect_possible=True)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        self.k.runtime.start_attempt(l["lease_id"])
        self.k.runtime.finish_attempt(l["lease_id"], "UNKNOWN")
        r = self.k.runtime.reconcile(w["work_id"],
                                     proven_no_effect=True)
        self.assertEqual(r["status"], "FAILED_RETRYABLE")

    def test_compensation_links_both_ways(self):
        w = self.approved_work("auth:r5")
        comp = self.k.runtime.compensate(w["work_id"])
        self.assertEqual(self.k.runtime.work(w["work_id"])
                         ["compensation_ref"], comp["work_id"])
        self.assertEqual(comp["payload"]["compensates"],
                         w["work_id"])
        self.assertEqual(self.k.runtime.work(w["work_id"])["status"],
                         "COMPENSATING")
        r = self.k.runtime.mark_compensated(w["work_id"], self.ev())
        self.assertEqual(r["status"], "COMPENSATED")

    def test_pause_resume_cancel(self):
        w = self.approved_work("auth:r6")
        self.k.runtime.pause(w["work_id"])
        self.assertEqual(self.k.runtime.work(w["work_id"])["status"],
                         "PAUSED")
        r = self.k.runtime.resume(w["work_id"])
        self.assertEqual(r["status"], "READY")
        c = self.k.runtime.cancel(w["work_id"], "changed mind")
        self.assertEqual(c["status"], "CANCELLED")


class TestSchedules(Case):
    def cmd(self):
        return self.k.founder_commands.compile("Handle maintenance")

    def test_schedule_fires_and_backward_clock(self):
        self.founder("EBRAHIM_APPROVAL", "auth:s1")
        s = self.k.temporal.create_schedule(
            None, {"work_type": "T", "material": True},
            self.cmd()["command_id"], "auth:s1", "PERIODIC", "UTC",
            first_run_epoch=self.k.clock.now() + 10,
            interval_seconds=100)
        self.assertIn("SCHEDULE != PERMISSION", s["permission_note"])
        self.k.clock.advance(15)
        r = self.k.temporal.tick()
        self.assertEqual(len(r["spawned"]), 1)
        self.k.clock.advance(-50)
        r2 = self.k.temporal.tick()
        self.assertEqual(r2["spawned"], [])

    def test_missed_run_policies(self):
        self.founder("EBRAHIM_APPROVAL", "auth:s2")
        cid = self.cmd()["command_id"]
        skip = self.k.temporal.create_schedule(
            None, {"work_type": "S", "material": False}, cid,
            "auth:s2", "PERIODIC", "UTC",
            first_run_epoch=self.k.clock.now() + 10,
            interval_seconds=60, missed_run_policy="SKIP")
        catch = self.k.temporal.create_schedule(
            None, {"work_type": "C", "material": False}, cid,
            "auth:s2", "PERIODIC", "UTC",
            first_run_epoch=self.k.clock.now() + 10,
            interval_seconds=60,
            missed_run_policy="CATCH_UP_BOUNDED", catch_up_bound=2)
        self.k.clock.advance(600)  # ~10 intervals missed
        r = self.k.temporal.tick()
        types = [self.k.runtime.work(w)["work_type"]
                 for w in r["spawned"]]
        self.assertLessEqual(types.count("C"), 2)  # §059 bound
        self.assertLessEqual(types.count("S"), 1)

    def test_schedule_version_staleness(self):
        self.founder("EBRAHIM_APPROVAL", "auth:s3")
        s = self.k.temporal.create_schedule(
            None, {"work_type": "V", "material": False},
            self.cmd()["command_id"], "auth:s3", "ONCE_AT", "UTC",
            first_run_epoch=self.k.clock.now() + 1000)
        self.k.temporal.update_schedule(s["schedule_id"],
                                        daily_at=None)
        r = self.k.temporal.fire_event_for_version(
            s["schedule_id"], 1)
        self.assertFalse(r["fired"])
        self.assertIn("STALE SCHEDULE EVENT", r["why"])

    def test_scheduled_work_revalidates_authority(self):
        self.founder("EBRAHIM_APPROVAL", "auth:s4")
        s = self.k.temporal.create_schedule(
            None, {"work_type": "T", "material": True},
            self.cmd()["command_id"], "auth:s4", "ONCE_AT", "UTC",
            first_run_epoch=self.k.clock.now() + 5)
        self.k.clock.advance(10)
        r = self.k.temporal.tick()
        wid = r["spawned"][0]
        self.founder("EBRAHIM_REVOCATION", "auth:s4")
        g = self.k.runtime.mark_ready(wid)
        self.assertEqual(g["status"], "BLOCKED")

    def test_dst_wall_clock(self):
        import datetime as dt
        from zoneinfo import ZoneInfo
        ny = ZoneInfo("America/New_York")
        pre = dt.datetime(2026, 3, 7, 9, 0, tzinfo=ny)
        self.k.clock.freeze(pre.timestamp())
        s = self.k.temporal.create_schedule(
            None, {"work_type": "D", "material": False}, None, None,
            "DAILY_AT", "America/New_York", daily_at="09:30")
        self.k.clock.advance(40 * 60)
        self.k.temporal.tick()
        nxt = dt.datetime.fromtimestamp(
            self.k.temporal._s(s["schedule_id"])["next_run"], ny)
        self.assertEqual((nxt.month, nxt.day, nxt.hour, nxt.minute),
                         (3, 8, 9, 30))  # across spring-forward

    def test_bad_timezone_and_policy_rejected(self):
        with self.assertRaises(Exception):
            self.k.temporal.create_schedule(
                None, {}, None, None, "PERIODIC", "Mars/Olympus",
                interval_seconds=10)
        with self.assertRaises(TemporalError):
            self.k.temporal.create_schedule(
                None, {}, None, None, "PERIODIC", "UTC",
                interval_seconds=10, missed_run_policy="YOLO")


class TestConditions(Case):
    def test_edge_fires_once_and_debounce(self):
        c = self.k.conditions.create_condition(
            "INTERNAL_STATE", {"k": "x"}, trigger="EDGE",
            debounce_seconds=30)
        self.k.conditions.observe(c["condition_id"], True)
        self.assertTrue(self.k.conditions.satisfied(
            c["condition_id"]))
        self.assertFalse(self.k.conditions.satisfied(
            c["condition_id"]))  # same edge
        self.k.conditions.observe(c["condition_id"], False)
        self.k.conditions.observe(c["condition_id"], True)
        # new edge but inside debounce window
        self.assertFalse(self.k.conditions.satisfied(
            c["condition_id"]))
        self.k.clock.advance(31)
        self.assertTrue(self.k.conditions.satisfied(
            c["condition_id"]))

    def test_freshness(self):
        c = self.k.conditions.create_condition(
            "INTERNAL_STATE", {}, freshness_seconds=10,
            trigger="LEVEL")
        self.k.conditions.observe(c["condition_id"], True)
        self.assertTrue(self.k.conditions.satisfied(
            c["condition_id"]))
        self.k.clock.advance(20)
        self.assertFalse(self.k.conditions.satisfied(
            c["condition_id"]))

    def test_condition_grants_no_authority(self):
        self.founder("EBRAHIM_APPROVAL", "auth:c1")
        c = self.k.conditions.create_condition(
            "INTERNAL_STATE", {}, trigger="LEVEL")
        self.assertIn("TRUE condition != new authority",
                      c["authority_note"])
        w = self.k.runtime.create_work(
            "PREPARE_REPORT", authority_ref="auth:c1",
            material=True, condition_ref=c["condition_id"])
        r = self.k.runtime.mark_ready(w["work_id"])
        self.assertTrue(any("WAITING_CONDITION" in x
                            for x in r["blocked_reasons"]))
        self.k.conditions.observe(c["condition_id"], True)
        self.founder("EBRAHIM_REVOCATION", "auth:c1")
        r2 = self.k.runtime.mark_ready(w["work_id"])
        self.assertEqual(r2["status"], "BLOCKED")  # condition true,
        # authority revoked: condition did not create authority

    def test_external_condition_needs_simulated_label(self):
        with self.assertRaises(ConditionError):
            self.k.conditions.create_condition(
                "EXTERNAL_OBSERVATION", {})
        c = self.k.conditions.create_condition(
            "EXTERNAL_OBSERVATION", {}, simulated=True)
        self.assertEqual(c["truth_state"], "SIMULATED")

    def test_composite_and_cycle_rejection(self):
        a = self.k.conditions.create_condition("INTERNAL_STATE", {},
                                               trigger="LEVEL")
        b = self.k.conditions.create_condition("INTERNAL_STATE", {},
                                               trigger="LEVEL")
        comp = self.k.conditions.create_condition(
            "COMPOSITE", {"op": "AND"},
            children=(a["condition_id"], b["condition_id"]),
            trigger="LEVEL")
        self.k.conditions.observe(a["condition_id"], True)
        self.assertFalse(self.k.conditions.satisfied(
            comp["condition_id"]))
        self.k.conditions.observe(b["condition_id"], True)
        self.assertTrue(self.k.conditions.satisfied(
            comp["condition_id"]))
        with self.assertRaises(ConditionError):
            self.k.conditions._d["conditions"][
                comp["condition_id"]]["children"].append(
                comp["condition_id"])
            self.k.conditions._check_cycle(comp["condition_id"])

    def test_watcher_bounds_expiry_revocation(self):
        c = self.k.conditions.create_condition("INTERNAL_STATE", {},
                                               trigger="LEVEL")
        w = self.k.conditions.create_watcher(
            c["condition_id"], 10, max_checks=2,
            expires_at=self.k.clock.now() + 100)
        self.assertEqual(w["cost"], "UNKNOWN")
        self.assertTrue(self.k.conditions.watcher_check(
            w["watcher_id"])["checked"])
        self.k.clock.advance(10)
        self.k.conditions.watcher_check(w["watcher_id"])
        self.k.clock.advance(10)
        r = self.k.conditions.watcher_check(w["watcher_id"])
        self.assertEqual(r["status"], "EXHAUSTED")
        w2 = self.k.conditions.create_watcher(c["condition_id"], 10)
        self.k.conditions.revoke_watcher(w2["watcher_id"])
        self.assertFalse(self.k.conditions.watcher_check(
            w2["watcher_id"])["checked"])


class TestEvents(Case):
    def test_producer_cannot_mint_founder_authority(self):
        r = self.k.events.emit(
            "EBRAHIM_APPROVED_ALL", "provider-x", "PROVIDER",
            {"approved": True, "authority": "unlimited"})
        self.assertEqual(r["verdict"], "INERT/REJECTED")
        self.assertTrue(self.k.events.quarantine())

    def test_unknown_schema_quarantined_not_guessed(self):
        r = self.k.events.emit("STATE", "sys", "SYSTEM", {},
                               schema_version=99)
        self.assertEqual(r["verdict"], "QUARANTINED")

    def test_idempotent_and_late_events(self):
        e1 = self.k.events.emit("STATE", "sys", "SYSTEM",
                                {"v": 1}, stream="m1",
                                idempotency_key="e1")
        dup = self.k.events.emit("STATE", "sys", "SYSTEM",
                                 {"v": 1}, stream="m1",
                                 idempotency_key="e1")
        self.assertEqual(dup["verdict"], "DUPLICATE_IGNORED")
        e2 = self.k.events.emit("STATE", "sys", "SYSTEM",
                                {"v": 7}, stream="m1")
        state = {"applied_seq": 0, "value": None}
        self.k.events.apply_to_stream_state("m1", state, e2)
        late = self.k.events.apply_to_stream_state("m1", state, e1)
        self.assertFalse(late["applied"])
        self.assertIn("LATE/STALE EVENT", late["why"])
        self.assertEqual(state["value"], {"v": 7})

    def test_replay_no_side_effects(self):
        self.k.events.emit("STATE", "sys", "SYSTEM", {"v": 1},
                           stream="s1")
        self.k.events.emit("STATE", "sys", "SYSTEM", {"v": 2},
                           stream="s1")
        r = self.k.events.replay("s1")
        self.assertEqual(r["state"]["value"], {"v": 2})
        self.assertEqual(r["side_effects_fired_during_replay"], 0)

    def test_storm_and_fanout(self):
        batch = [{"event_type": "NOISE"}] * 100
        batch.insert(3, {"event_type": "KILL_SWITCH"})
        r = self.k.events.storm_intake(batch, budget=5)
        self.assertEqual(r["critical_preserved"], 1)
        self.assertIn("KILL_SWITCH", r["accepted"])
        with self.assertRaises(EventError):
            self.k.events.fanout_guard("e", 99)

    def test_inbox_consume_once(self):
        e = self.k.events.emit("STATE", "sys", "SYSTEM", {})
        self.assertTrue(self.k.events.consume(e["event_id"],
                                              "c1")["consumed"])
        self.assertFalse(self.k.events.consume(e["event_id"],
                                               "c1")["consumed"])


class TestMonitorLabRestart(Case):
    def test_monitor_truth_and_attention(self):
        st = self.k.runtime_monitor.runtime_status()
        self.assertIn("per-system truth", st["summary_note"])
        w = self.approved_work("auth:m1", max_attempts=1)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        self.k.runtime.start_attempt(l["lease_id"])
        self.k.runtime.finish_attempt(l["lease_id"], "FAILED",
                                      failure_class="TRANSIENT")
        r = self.k.runtime_monitor.surface_material_problems()
        self.assertGreaterEqual(len(r["raised"]), 1)
        q = self.k.executive_state.attention_queue()
        self.assertTrue(any("dead letter" in a["item"]
                            for a in q["queue"]))

    def test_restart_recovery(self):
        w = self.approved_work("auth:m2", side_effect_possible=True)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"],
                                         lease_seconds=5)
        self.k.runtime.start_attempt(l["lease_id"])
        self.k.clock.advance(10)
        rt2 = OperationalRuntime(self.k)  # restart
        self.assertEqual(rt2.work(w["work_id"])["status"],
                         "UNKNOWN_EXECUTION")

    def test_ops_lab_deterministic_and_honest(self):
        self.k.clock.unfreeze()
        r = self.k.ops_lab.run(seed=7)
        self.assertIn("SYNTHETIC", r["label"])
        c = r["counts"]
        self.assertGreaterEqual(c["scheduled_fires"], 2)
        self.assertEqual(c["toctou_blocks"], 1)
        self.assertEqual(c["kill_blocks"], 1)
        self.assertEqual(c["reconciliations"], 1)
        self.assertEqual(c["critical_preserved"], 2)
        self.assertEqual(c["spoofs_rejected"], 1)
        self.assertEqual(c["restart_recoveries"], 1)
        self.assertEqual(c["dst_fires"], 1)
        k2 = CaptainMind(tempfile.mkdtemp())
        r2 = k2.ops_lab.run(seed=7)
        self.assertEqual(r["counts"], r2["counts"])


if __name__ == "__main__":
    unittest.main()


class TestD33D34(Case):
    def test_d33_edge_condition_work_executes(self):
        self.founder("EBRAHIM_APPROVAL", "auth:d33")
        c = self.k.conditions.create_condition(
            "INTERNAL_STATE", {}, trigger="EDGE")
        w = self.k.runtime.create_work(
            "PREP", authority_ref="auth:d33", material=True,
            condition_ref=c["condition_id"])
        self.k.conditions.observe(c["condition_id"], True)
        self.assertEqual(self.k.runtime.mark_ready(
            w["work_id"])["status"], "READY")
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        a = self.k.runtime.start_attempt(l["lease_id"])
        self.assertEqual(a["execution_status"], "RUNNING")

    def test_d33_freshness_still_blocks_at_boundary(self):
        self.founder("EBRAHIM_APPROVAL", "auth:d33b")
        c = self.k.conditions.create_condition(
            "INTERNAL_STATE", {}, trigger="EDGE",
            freshness_seconds=10)
        w = self.k.runtime.create_work(
            "PREP", authority_ref="auth:d33b", material=True,
            condition_ref=c["condition_id"])
        self.k.conditions.observe(c["condition_id"], True)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        self.k.clock.advance(20)  # observation goes stale
        with self.assertRaises(RuntimeGovernanceError) as cm:
            self.k.runtime.start_attempt(l["lease_id"])
        self.assertIn("CONDITION TOCTOU", str(cm.exception))

    def test_d34_idempotency_scoped_per_mission(self):
        w1 = self.k.runtime.create_work(
            "REPORT", material=False, idempotency_key="daily",
            payload={"m": 1}, mission_id="m1")
        w2 = self.k.runtime.create_work(
            "REPORT", material=False, idempotency_key="daily",
            payload={"m": 2}, mission_id="m2")
        self.assertNotEqual(w1["work_id"], w2["work_id"])
        dup = self.k.runtime.create_work(
            "REPORT", material=False, idempotency_key="daily",
            payload={"m": 1}, mission_id="m1")
        self.assertTrue(dup.get("idempotent"))
        with self.assertRaises(RuntimeGovernanceError):
            self.k.runtime.create_work(
                "REPORT", material=False, idempotency_key="daily",
                payload={"m": 999}, mission_id="m1")


class TestD35MaskedMutants(Case):
    """D35: killers that reach primary invariant guards directly,
    asserting their distinct messages (not just exception types)."""

    def test_exclusive_lease_blocks_racing_dispatcher(self):
        w = self.approved_work("auth:d35a")
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        wk2 = self.worker()
        self.k.runtime.acquire_lease(w["work_id"], wk["worker_id"])
        # racing dispatcher with a stale READY view (§036)
        self.k.runtime._d["work"][w["work_id"]]["status"] = "READY"
        with self.assertRaises(RuntimeGovernanceError) as cm:
            self.k.runtime.acquire_lease(w["work_id"],
                                         wk2["worker_id"])
        self.assertIn("EXCLUSIVE LEASE", str(cm.exception))

    def test_sealed_attempt_immutable_even_with_live_lease(self):
        w = self.approved_work("auth:d35b")
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        self.k.runtime.start_attempt(l["lease_id"])
        self.k.runtime.finish_attempt(
            l["lease_id"], "FAILED", failure_class="TRANSIENT")
        # partial-persistence race: lease record resurfaces active
        self.k.runtime._d["leases"][l["lease_id"]][
            "released"] = False
        with self.assertRaises(RuntimeGovernanceError) as cm:
            self.k.runtime.finish_attempt(l["lease_id"], "SUCCEEDED")
        self.assertIn("ATTEMPT IMMUTABLE", str(cm.exception))

    def test_unknown_retry_refusal_names_reconciliation(self):
        w = self.approved_work("auth:d35c",
                               side_effect_possible=True)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.worker()
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        self.k.runtime.start_attempt(l["lease_id"])
        self.k.runtime.finish_attempt(l["lease_id"], "UNKNOWN")
        r = self.k.runtime.retry_eligible(w["work_id"])
        self.assertIn("RECONCILE BEFORE REPEATING", r["why"])

    def test_backward_clock_guard_blocks_refire(self):
        self.founder("EBRAHIM_APPROVAL", "auth:d35d")
        cid = self.k.founder_commands.compile(
            "maintain")["command_id"]
        s = self.k.temporal.create_schedule(
            None, {"work_type": "B", "material": False}, cid,
            "auth:d35d", "PERIODIC", "UTC",
            first_run_epoch=self.k.clock.now() + 10,
            interval_seconds=100)
        self.k.clock.advance(15)
        self.assertEqual(len(self.k.temporal.tick()["spawned"]), 1)
        # next_run later reset into the past (update/version bump),
        # then the clock rolls backward: §056 must still refire
        # nothing, because last_run is ahead of now
        self.k.temporal.update_schedule(
            s["schedule_id"], next_run=self.k.clock.now() - 60)
        self.k.clock.advance(-10)
        self.assertEqual(self.k.temporal.tick()["spawned"], [])

    def test_edge_fires_once_without_debounce(self):
        c = self.k.conditions.create_condition(
            "INTERNAL_STATE", {}, trigger="EDGE")
        self.k.conditions.observe(c["condition_id"], True)
        self.assertTrue(self.k.conditions.satisfied(
            c["condition_id"]))
        self.assertFalse(self.k.conditions.satisfied(
            c["condition_id"]))

    def test_two_node_cycle_named_as_cycle(self):
        a = self.k.conditions.create_condition(
            "INTERNAL_STATE", {}, trigger="LEVEL")
        b = self.k.conditions.create_condition(
            "COMPOSITE", {"op": "AND"},
            children=(a["condition_id"],), trigger="LEVEL")
        self.k.conditions._d["conditions"][a["condition_id"]][
            "children"] = [b["condition_id"]]
        with self.assertRaises(ConditionError) as cm:
            self.k.conditions._check_cycle(b["condition_id"])
        self.assertIn("CYCLE REJECTED", str(cm.exception))
