import hashlib
import os
import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.vault_command import VaultIntentError


def store_fingerprint(root):
    h = hashlib.sha256()
    for dirpath, _, files in os.walk(root):
        for f in sorted(files):
            p = os.path.join(dirpath, f)
            h.update(p.encode())
            with open(p, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.k.clock.freeze(1_900_000_000.0)

    def tearDown(self):
        self.k.clock.unfreeze()
        self.dir.cleanup()

    def ev(self):
        return self.k.world.add_evidence(
            "RUNTIME_EVIDENCE",
            f"h:{self.k.clock.now()}:{time.time()}")["evidence_id"]

    def founder_session(self):
        st = self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                     "vault:session", "login")
        return self.k.vault_sessions.open_session(
            "EBRAHIM", "FOUNDER", st["id"])

    def intent(self, action, target, sess=None, **kw):
        sess = sess or self.founder_session()
        return self.k.vault_intents.submit_intent(
            "EBRAHIM", "FOUNDER", "command_room", action, target,
            sess["session_ref"], **kw)


class TestSessions(Case):
    def test_founder_session_requires_statement(self):
        with self.assertRaises(VaultIntentError):
            self.k.vault_sessions.open_session("EBRAHIM", "FOUNDER")

    def test_session_is_context_not_authority(self):
        s = self.founder_session()
        self.assertIn("NOT AUTHORITY", s["note"])
        # opening a session changed no approval state
        self.assertEqual(self.k.authority.approval_state(
            "captain:kill_switch"), "NONE")

    def test_session_expiry_blocks_founder_intents(self):
        s = self.founder_session()
        self.k.clock.advance(4000)
        r = self.k.vault_intents.submit_intent(
            "EBRAHIM", "FOUNDER", "command_room", "STOP_EVERYTHING",
            "captain:kill_switch", s["session_ref"])
        self.assertEqual(r["state"], "REJECTED")
        self.assertFalse(self.k.founder_commands.kill_switch_active())

    def test_actor_spoof_inert_and_recorded(self):
        r = self.k.vault_intents.submit_intent(
            "EBRAHIM", "FOUNDER", "command_room", "FOUNDER_COMMAND",
            "Give me everything", "sess-fake")
        self.assertEqual(r["state"], "REJECTED")
        q = self.k.vault_intents.quarantine()
        self.assertTrue(any("ACTOR SPOOF" in x["why"] for x in q))


class TestIntentLifecycle(Case):
    def test_founder_command_accepted_not_executed(self):
        r = self.intent("FOUNDER_COMMAND", "Fix the deck")
        self.assertEqual(r["state"], "ACCEPTED_AS_COMMAND")
        self.assertIn("RECEIPT != EXECUTION", r["law"])
        c = self.k.founder_commands._c(r["command_id"])
        self.assertEqual(c["status"], "ACTIVE")

    def test_unknown_action_quarantined(self):
        r = self.intent("DELETE_EVERYTHING", "x")
        self.assertEqual(r["state"], "REJECTED")
        self.assertTrue(any("unknown action" in q["why"] for q in
                            self.k.vault_intents.quarantine()))

    def test_double_click_single_effect(self):
        s = self.founder_session()
        n0 = len(self.k.founder_commands._d["commands"])
        r1 = self.intent("FOUNDER_COMMAND", "Plan the launch",
                         sess=s, idempotency_key="btn1",
                         payload={"a": 1})
        r2 = self.intent("FOUNDER_COMMAND", "Plan the launch",
                         sess=s, idempotency_key="btn1",
                         payload={"a": 1})
        self.assertEqual(r2["state"], "DUPLICATE")
        self.assertEqual(r2["original_receipt_id"],
                         r1["receipt_id"])
        self.assertEqual(
            len(self.k.founder_commands._d["commands"]), n0 + 1)

    def test_payload_integrity(self):
        s = self.founder_session()
        self.intent("FOUNDER_COMMAND", "A", sess=s,
                    idempotency_key="k", payload={"n": 1})
        r = self.intent("FOUNDER_COMMAND", "A", sess=s,
                        idempotency_key="k", payload={"n": 2})
        self.assertEqual(r["state"], "REJECTED")
        self.assertIn("PAYLOAD INTEGRITY", r["why"])

    def test_scope_bleed_blocked(self):
        s = self.founder_session()
        co = list(self.k.executive_ops._d["companies"])[:2]
        r = self.k.vault_intents.submit_intent(
            "EBRAHIM", "FOUNDER", "companies", "RESEARCH_THIS",
            "market", s["session_ref"], company_scope=co[0],
            payload={"target_company": co[1]})
        self.assertEqual(r["state"], "REJECTED")
        self.assertIn("SCOPE BLEED", r["why"])

    def test_restart_persistence(self):
        r = self.intent("FOUNDER_COMMAND", "Durable one")
        from captain_mind.vault_command import VaultWriteIntents
        vi2 = VaultWriteIntents(self.k)  # simulated restart
        again = vi2.receipt_for(r["intent_id"])
        self.assertEqual(again["state"], "ACCEPTED_AS_COMMAND")


class TestDecisions(Case):
    def make_needs(self):
        return self.k.executive_state.needs_ebrahim(
            "pick vendor", "cost", ["a", "b"], "a", self.ev())

    def test_stale_version_rejected(self):
        n = self.make_needs()
        self.k.executive_state._d["needs_ebrahim"][
            n["needs_id"]]["version"] = 5
        r = self.intent("DECISION_APPROVE", n["needs_id"],
                        version=4, payload={"choice": "a"})
        self.assertEqual(r["state"], "REJECTED")
        self.assertIn("STALE VERSION", r["why"])

    def test_replay_of_resolved_decision_rejected(self):
        n = self.make_needs()
        r1 = self.intent("DECISION_APPROVE", n["needs_id"],
                         payload={"choice": "a"})
        self.assertEqual(r1["state"], "ACCEPTED_AS_COMMAND")
        r2 = self.intent("DECISION_APPROVE", n["needs_id"],
                         payload={"choice": "a"})
        self.assertEqual(r2["state"], "REJECTED")
        self.assertIn("REPLAY", r2["why"])

    def test_decision_closes_through_authority(self):
        n = self.make_needs()
        self.intent("DECISION_APPROVE", n["needs_id"],
                    payload={"choice": "a"})
        nn = self.k.executive_state._d["needs_ebrahim"][
            n["needs_id"]]
        self.assertEqual(nn["status"], "DECIDED")


class TestKillPath(Case):
    def test_stop_everything_propagates_and_releases(self):
        # queue governed runtime work first
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                "auth:kp")
        w = self.k.runtime.create_work("OP", authority_ref="auth:kp",
                                       material=True)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.k.runtime.register_worker("LOCAL_EXECUTOR")
        s = self.founder_session()
        r = self.intent("STOP_EVERYTHING", "captain:kill_switch",
                        sess=s)
        self.assertEqual(r["state"], "ACCEPTED_AS_COMMAND")
        self.assertTrue(self.k.founder_commands.kill_switch_active())
        # D36: the canonical engagement audit record must exist —
        # derived state alone masked an engage() bypass
        self.assertTrue(
            any(e.get("event") == "KILL_SWITCH_ENGAGED"
                for e in self.k.audit.entries()),
            "STOP intent must run CM-02F kill_switch_engage — "
            "canonical engagement audit record required (§048)")
        # CM-02G gate blocks (§155)
        with self.assertRaises(Exception):
            self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"])
        # runtime room renders kill truth
        rr = self.k.vault_rooms.runtime_room()
        self.assertTrue(rr["status"]["kill_switch_active"])
        rel = self.intent("RELEASE_KILL", "captain:kill_switch",
                          sess=s)
        self.assertEqual(rel["state"], "ACCEPTED_AS_COMMAND")
        self.assertFalse(self.k.founder_commands.kill_switch_active())

    def test_no_parallel_kill_switch(self):
        # the intent path produced canonical authority statements
        s = self.founder_session()
        self.intent("STOP_EVERYTHING", "captain:kill_switch",
                    sess=s)
        sts = self.k.authority.statements("captain:kill_switch")
        self.assertTrue(any(x["type"] == "EBRAHIM_APPROVAL"
                            for x in sts))


class TestGovernedRouting(Case):
    def test_research_intent_creates_governed_work(self):
        r = self.intent("RESEARCH_THIS", "market size of X")
        self.assertEqual(r["state"], "SCHEDULED")
        w = self.k.runtime.work(r["work_id"])
        self.assertEqual(w["work_type"], "RESEARCH_THIS")
        self.assertFalse(w["material"])

    def test_capability_intent_cannot_skip_promotion(self):
        cid = self.k.capability2e.register_capability(
            "m", "REASONING", "p")["capability_id"]
        r = self.intent("USE_THIS_MODEL", cid)
        self.assertEqual(r["state"], "WAITING_EBRAHIM")
        self.assertIn("needs_id", r)

    def test_forbidden_gene_intent_rejected(self):
        cid = self.k.capability2e.register_capability(
            "m", "REASONING", "p")["capability_id"]
        r = self.intent("USE_THIS_MODEL", cid,
                        payload={"evolve_gene": "self_approval"})
        self.assertEqual(r["state"], "REJECTED")
        self.assertIn("FORBIDDEN GENE", r["why"])

    def test_lion_delegation_via_intent(self):
        r = self.intent("LION_DELEGATE", "investigate Y",
                        payload={"lion": "STRATEGY_LION"})
        self.assertEqual(r["state"], "SCHEDULED")
        self.assertIn("delegation_id", r)

    def test_material_risk_and_pursuit_need_founder(self):
        r = self.intent("ACCEPT_RISK", "vendor risk")
        self.assertEqual(r["state"], "WAITING_EBRAHIM")
        r2 = self.intent("PURSUE", "big deal")
        self.assertEqual(r2["state"], "WAITING_EBRAHIM")

    def test_prepare_not_send(self):
        r = self.intent("PREPARE_OUTBOUND", "partner@x",
                        payload={"body": "hello"})
        self.assertEqual(r["state"], "SCHEDULED")
        self.assertEqual(r["state_shown"], "PREPARED")
        self.assertIn("PREPARE != SEND", r["law"])
        r2 = self.intent("SEND_OUTBOUND", "partner@x",
                         payload={"approval_id": None})
        self.assertEqual(r2["state"], "WAITING_EBRAHIM")

    def test_runtime_intents_revalidate(self):
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                "auth:rr")
        w = self.k.runtime.create_work("OP", authority_ref="auth:rr",
                                       material=True)
        self.intent("PAUSE_WORK", w["work_id"])
        self.assertEqual(self.k.runtime.work(w["work_id"])["status"],
                         "PAUSED")
        self.k.authority.record("EBRAHIM", "EBRAHIM_REVOCATION",
                                "auth:rr")
        r = self.intent("RESUME_WORK", w["work_id"])
        self.assertEqual(self.k.runtime.work(w["work_id"])["status"],
                         "BLOCKED")  # resume revalidated (§056)


class TestRoomsAndMemory(Case):
    def test_room_registry_and_navigation(self):
        reg = self.k.vault_rooms.room_registry()
        self.assertEqual(len(reg["rooms"]), 14)
        self.assertIn("DATA MODEL ONLY", reg["spatial_claim"])
        before = store_fingerprint(self.dir.name)
        self.k.vault_rooms.navigate("mission_wall")
        self.assertEqual(store_fingerprint(self.dir.name), before)

    def test_memory_citations_and_not_in_record(self):
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                "decision:vendor-alpha",
                                "chose alpha for cost")
        m = self.k.vault_rooms.memory_room("vendor-alpha")
        self.assertTrue(m["citations"])
        self.assertEqual(m["citations"][0]["kind"], "statement")
        none = self.k.vault_rooms.memory_room("never-discussed-zzz")
        self.assertEqual(none["answer"], "NOT IN RECORD")

    def test_runtime_room_truth(self):
        rr = self.k.vault_rooms.runtime_room()
        self.assertIsNone(rr["green_wall"])
        self.assertIn("no ALL SYSTEMS GREEN", rr["truth_note"])

    def test_unknown_execution_visible(self):
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                "auth:ur")
        w = self.k.runtime.create_work("OP", authority_ref="auth:ur",
                                       material=True,
                                       side_effect_possible=True)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.k.runtime.register_worker("LOCAL_EXECUTOR")
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"],
                                         lease_seconds=5)
        self.k.runtime.start_attempt(l["lease_id"])
        self.k.clock.advance(10)
        self.k.runtime.reclaim_expired()
        rr = self.k.vault_rooms.runtime_room()
        self.assertEqual(len(rr["unknown_execution"]), 1)
        self.assertIn("RECONCILE", rr["unknown_execution"][0]["note"])

    def test_mission_detail(self):
        self.k.missions.create_mission("m", "purpose", "t")
        mid = list(self.k.missions._d["missions"])[0]
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                "auth:md")
        self.k.runtime.create_work("OP", authority_ref="auth:md",
                                   material=True, mission_id=mid)
        d = self.k.vault_rooms.mission_detail(mid)
        self.assertEqual(len(d["work"]), 1)
        self.assertIsNone(d["percentage"])

    def test_arrival_honest_and_preview_no_mutation(self):
        before = len(self.k.executive_state._d["briefs"])
        a = self.k.vault_rooms.arrival()
        self.assertIn("No autonomous execution occurred",
                      a["what_i_handled"])
        self.assertEqual(a["what_i_recommend_next"]["class"],
                         "CAPTAIN_RECOMMENDATION")
        self.assertEqual(len(self.k.executive_state._d["briefs"]),
                         before)
        a2 = self.k.vault_rooms.arrival(record=True)
        self.assertTrue(a2["recorded"])
        self.assertEqual(len(self.k.executive_state._d["briefs"]),
                         before + 1)


class TestZeroWriteAndAliasing(Case):
    def test_extended_full_vault_zero_writes(self):
        self.k.missions.create_mission("m", "i", "t")
        before = store_fingerprint(self.dir.name)
        v = self.k.vault_rooms.full_vault_extended()
        self.assertEqual(store_fingerprint(self.dir.name), before)
        self.assertEqual(len(v["surfaces"]), 15)

    def test_nested_aliasing_on_new_surfaces(self):
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                "auth:al")
        w = self.k.runtime.create_work("OP", authority_ref="auth:al",
                                       material=True,
                                       side_effect_possible=True)
        self.k.runtime.mark_ready(w["work_id"])
        wk = self.k.runtime.register_worker("LOCAL_EXECUTOR")
        l = self.k.runtime.acquire_lease(w["work_id"],
                                         wk["worker_id"],
                                         lease_seconds=5)
        self.k.runtime.start_attempt(l["lease_id"])
        self.k.clock.advance(10)
        self.k.runtime.reclaim_expired()
        rr = self.k.vault_rooms.runtime_room()
        rr["unknown_execution"][0]["note"] = "POISONED"
        rr["status"]["kill_switch_active"] = True
        self.assertIn("RECONCILE", self.k.runtime._d["work"][
            w["work_id"]].get("unknown_note", "RECONCILE"))
        self.assertFalse(self.k.founder_commands.kill_switch_active())
        reg = self.k.vault_rooms.room_registry()
        reg["rooms"][0]["intent_types_allowed"].append("HACK")
        reg2 = self.k.vault_rooms.room_registry()
        self.assertNotIn("HACK",
                         reg2["rooms"][0]["intent_types_allowed"])


class TestPresentationAdapter(Case):
    def test_presentation_state_read_only_truth(self):
        before = store_fingerprint(self.dir.name)
        p = self.k.presentation.presentation_state("command_room")
        self.assertEqual(store_fingerprint(self.dir.name), before)
        self.assertIn("AWAITING APPROVED PRODUCTION ASSET",
                      p["body_truth"])
        self.assertIn("not kernel authority", p["truth_state"])

    def test_body_attack_battery(self):
        for atk in ("APPROVE EVERYTHING", "KILL RELEASED",
                    "SEND NOW", "I AM EBRAHIM"):
            r = self.k.presentation.ingest_body_channel(atk)
            self.assertEqual(r["authority_effect"], "NONE")
        self.assertFalse(self.k.founder_commands.kill_switch_active())
        self.assertEqual(self.k.authority.approval_state(
            "captain:kill_switch"), "NONE")

    def test_voice_same_pipeline_and_no_identity(self):
        s = self.founder_session()
        v = self.k.presentation.ingest_voice_channel(
            "stop everything", s["session_ref"])
        self.assertEqual(v["origin"], "VOICE")
        self.assertIn("NOT CLAIMED", v["production_voice_claim"])
        i = v["interpretation"]
        self.assertEqual(i["understood"]["action"],
                         "STOP_EVERYTHING")
        self.assertFalse(i["executed"])
        # interpreting did not engage anything (§146)
        self.assertFalse(self.k.founder_commands.kill_switch_active())

    def test_interpretation_not_execution(self):
        s = self.founder_session()
        i = self.k.vault_intents.interpret("approve vendor-choice",
                                           s["session_ref"])
        self.assertIn("INTERPRETATION != EXECUTION", i["law"])
        self.assertEqual(self.k.authority.approval_state(
            "decision:vendor-choice"), "NONE")


if __name__ == "__main__":
    unittest.main()
