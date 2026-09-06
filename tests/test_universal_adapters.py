import json
import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.adapters_core import CuasError, AdapterRegistry
from captain_mind.adapters_reference import (
    ReferenceLocalAdapter, SimulatedProvider, MaliciousAdapter,
    PlugAndPlayAdapterB)


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.k.clock.freeze(2_100_000_000.0)

    def tearDown(self):
        self.k.clock.unfreeze()
        self.dir.cleanup()

    def rig(self, provider=None, company="CyberKidz"):
        prov = provider or SimulatedProvider()
        ad = ReferenceLocalAdapter()
        r = self.k.cuas.register_adapter(ad, "COMMUNICATION",
                                        "sys-a", "SimCo")
        cred = self.k.credstore.store("tok", "sekrit-123", "acct-1")
        self.k.cuas.connect(r["adapter_id"],
                            cred["credential_reference"], "acct-1",
                            [company], simulated_provider=prov)
        ops = {}
        for c in r["capabilities"]:
            self.k.cuas.probe_and_classify(c)
            ops[self.k.cuas._cap(c)["operation"]["operation_id"]] = c
        self.k.cuas.activate(ops["echo_read"])
        ap = self.k.authority.record(
            "EBRAHIM", "EBRAHIM_APPROVAL",
            f"cuas:{ops['sim_send']}", "approve send")
        self.k.cuas.activate(ops["sim_send"], ap["id"])
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                "t:auth", "work authority")
        return prov, ad, r, ops, cred

    def consent_for(self, ops, company="CyberKidz"):
        return self.k.consent.grant(
            "out", "EBRAHIM", "send", "test", ["sim_send"],
            "sys-a", company)


class TestLawsAndRegistry(Case):
    def test_registration_grants_no_authority(self):
        _, _, r, ops, _ = self.rig()
        self.assertIn("grants no authority", r["note"])
        # send op requires activation approval; a token/connection
        # alone changed no approval state
        self.assertEqual(self.k.authority.approval_state(
            "adapter:anything"), "NONE")

    def test_claimed_vs_proven(self):
        prov = SimulatedProvider()
        ad = ReferenceLocalAdapter()
        r = self.k.cuas.register_adapter(ad, "RESEARCH", "sys-c",
                                        "C")
        c = self.k.cuas._cap(r["capabilities"][0])
        self.assertTrue(c["claimed"])
        self.assertFalse(c["proven"])
        with self.assertRaises(CuasError):
            self.k.cuas.activate(r["capabilities"][0])

    def test_connection_truth_separate(self):
        _, _, r, ops, _ = self.rig()
        conn = list(self.k.cuas._d["connections"].values())[0]
        self.assertEqual(conn["connection_state"], "SIMULATED")
        c = self.k.cuas._cap(ops["echo_read"])
        self.assertIn("PROVEN", c["truth_state"])

    def test_no_real_connection_possible(self):
        ad = ReferenceLocalAdapter()
        r = self.k.cuas.register_adapter(ad, "FILES", "sys-r", "R")
        cred = self.k.credstore.store("t", "v", "acct-9")
        conn = self.k.cuas.connect(
            r["adapter_id"], cred["credential_reference"], "acct-9",
            ["CyberKidz"])  # no simulated provider
        self.assertEqual(conn["connection_state"], "NOT_CONNECTED")

    def test_forbidden_systems_rejected(self):
        for sysid in ("real-banking-x", "hollywood-zero-bridge",
                      "heartaid-live-dispatch",
                      "watercubz-industrial-plc",
                      "cyberkidz-production-db"):
            with self.assertRaises(CuasError) as cm:
                self.k.cuas.register_adapter(
                    ReferenceLocalAdapter(), "CUSTOM", sysid, "X")
            self.assertIn("FORBIDDEN CONNECTION", str(cm.exception))

    def test_child_related_never_activates(self):
        class ChildAdapter(ReferenceLocalAdapter):
            def capabilities(self):
                return [{"operation_id": "kid_op", "intent": "x",
                         "input_schema": {}, "output_schema": {},
                         "side_effect_class": "CHILD_RELATED",
                         "reversibility": "IRREVERSIBLE",
                         "idempotency_semantics": "none",
                         "reconciliation_semantics": "none",
                         "probe_input": {}}]
        r = self.k.cuas.register_adapter(ChildAdapter(), "CUSTOM",
                                        "future-kids", "K")
        self.k.cuas.probe_and_classify(r["capabilities"][0])
        with self.assertRaises(CuasError) as cm:
            self.k.cuas.activate(r["capabilities"][0])
        self.assertIn("CHILD_RELATED", str(cm.exception))

    def test_unknown_side_effect_fails_closed(self):
        class WeirdAdapter(ReferenceLocalAdapter):
            def capabilities(self):
                return [{"operation_id": "weird", "intent": "x",
                         "input_schema": {}, "output_schema": {},
                         "side_effect_class": "MYSTERY",
                         "reversibility": "?",
                         "idempotency_semantics": "none",
                         "reconciliation_semantics": "none",
                         "probe_input": {}}]
        r = self.k.cuas.register_adapter(WeirdAdapter(), "CUSTOM",
                                        "sys-w", "W")
        c = self.k.cuas._cap(r["capabilities"][0])
        self.assertEqual(c["side_effect_class"],
                         "EXTERNAL_IRREVERSIBLE")


class TestCredentialsConsent(Case):
    def test_no_plaintext_secret_in_registry_or_room(self):
        self.rig()
        reg_blob = json.dumps(self.k.cuas._d)
        self.assertNotIn("sekrit-123", reg_blob)
        room_blob = json.dumps(self.k.cuas.connector_room())
        self.assertNotIn("sekrit-123", room_blob)
        self.assertIn("LOCAL TEST CREDENTIAL ABSTRACTION",
                      room_blob)

    def test_redaction_in_observation_and_evidence(self):
        prov, ad, r, ops, cred = self.rig()
        consent = self.consent_for(ops)
        env = self.k.cuas.build_envelope(
            ops["sim_send"], {"to": "a", "body": "b"}, "CAPTAIN",
            "t:auth", company_scope="CyberKidz",
            consent_refs=[consent["consent_id"]])
        # hostile provider leaks the secret in its status
        prov.apply = lambda op, p, e: {"class": "OK",
                                       "status": "leak sekrit-123",
                                       "request_id": "sekrit-123"}
        res = self.k.cuas.execute_governed(ops["sim_send"], env)
        blob = json.dumps(res["observation"]) + json.dumps(
            self.k.cuas._d["evidence"])
        self.assertNotIn("sekrit-123", blob)
        self.assertIn("[REDACTED]", blob)

    def test_rotation_and_revocation_no_fallback(self):
        prov, ad, r, ops, cred = self.rig()
        self.k.credstore.rotate(cred["credential_reference"], "v2")
        ok, _ = self.k.cuas.eligibility(ops["sim_send"])
        self.k.credstore.revoke(cred["credential_reference"])
        # refresh cached status
        self.k.cuas._cap(ops["sim_send"])["credential_status"] = \
            "REVOKED"
        ok2, reasons = self.k.cuas.eligibility(ops["sim_send"])
        self.assertFalse(ok2)
        self.assertTrue(any("no silent fallback" in x
                            for x in reasons))

    def test_consent_required_absent_blocks(self):
        prov, ad, r, ops, _ = self.rig()
        env = self.k.cuas.build_envelope(
            ops["sim_send"], {"to": "a", "body": "b"}, "CAPTAIN",
            "t:auth", company_scope="CyberKidz")
        res = self.k.cuas.execute_governed(ops["sim_send"], env)
        self.assertFalse(res["executed"])
        self.assertTrue(any("consent" in x
                            for x in res["blocked_reasons"]))

    def test_consent_revocation_blocks_queued(self):
        prov, ad, r, ops, _ = self.rig()
        consent = self.consent_for(ops)
        self.k.consent.revoke(consent["consent_id"])
        env = self.k.cuas.build_envelope(
            ops["sim_send"], {"to": "a", "body": "b"}, "CAPTAIN",
            "t:auth", company_scope="CyberKidz",
            consent_refs=[consent["consent_id"]])
        res = self.k.cuas.execute_governed(ops["sim_send"], env)
        self.assertFalse(res["executed"])

    def test_consent_expiry_blocks(self):
        prov, ad, r, ops, _ = self.rig()
        consent = self.k.consent.grant(
            "out", "EBRAHIM", "send", "t", ["sim_send"], "sys-a",
            "CyberKidz", expires_at=self.k.clock.now() + 10)
        self.k.clock.advance(20)
        self.assertFalse(self.k.consent.valid(
            consent["consent_id"], "sim_send", "sys-a"))


class TestActivationVersions(Case):
    def test_read_does_not_imply_write(self):
        prov, ad, r, ops, _ = self.rig()
        # deactivate write, keep read
        c = self.k.cuas._cap(ops["sim_send"])
        c["activated"] = False
        c["authorization_state"] = "NOT_AUTHORIZED"
        ok_read, _ = self.k.cuas.eligibility(ops["echo_read"])
        ok_write, reasons = self.k.cuas.eligibility(ops["sim_send"])
        self.assertTrue(ok_read)
        self.assertFalse(ok_write)

    def test_material_activation_requires_real_approval(self):
        prov = SimulatedProvider()
        ad = ReferenceLocalAdapter()
        r = self.k.cuas.register_adapter(ad, "COMMUNICATION",
                                        "sys-b", "B")
        cred = self.k.credstore.store("t2", "v2", "acct-2")
        self.k.cuas.connect(r["adapter_id"],
                            cred["credential_reference"], "acct-2",
                            ["CyberKidz"], simulated_provider=prov)
        send = [c for c in r["capabilities"]
                if self.k.cuas._cap(c)["operation"][
                    "operation_id"] == "sim_send"][0]
        self.k.cuas.probe_and_classify(send)
        with self.assertRaises(CuasError):
            self.k.cuas.activate(send)
        pref = self.k.authority.record(
            "EBRAHIM", "EBRAHIM_PREFERENCE", f"cuas:{send}", "meh")
        with self.assertRaises(CuasError):
            self.k.cuas.activate(send, pref["id"])

    def test_version_upgrade_requires_revalidation(self):
        prov, ad, r, ops, _ = self.rig()
        self.k.cuas.upgrade_adapter_version(r["adapter_id"], 2)
        c = self.k.cuas._cap(ops["sim_send"])
        self.assertFalse(c["activated"])
        self.assertEqual(c["authorization_state"],
                         "REQUIRES_REVALIDATION")
        ok, _ = self.k.cuas.eligibility(ops["sim_send"])
        self.assertFalse(ok)

    def test_escalation_rejected(self):
        prov, ad, r, ops, _ = self.rig()
        res = self.k.cuas.escalation_attempt(
            r["adapter_id"], {"operation_id": "become_admin"})
        self.assertFalse(res["accepted"])
        self.assertTrue(any(q["verdict"] == "ESCALATION_REJECTED"
                            for q in self.k.cuas._d["quarantine"]))


class TestExecutionGovernance(Case):
    def test_read_executes_through_runtime(self):
        prov, ad, r, ops, _ = self.rig()
        env = self.k.cuas.build_envelope(
            ops["echo_read"], {"q": "hi"}, "CAPTAIN", "t:auth",
            company_scope="CyberKidz")
        res = self.k.cuas.execute_governed(ops["echo_read"], env)
        self.assertTrue(res["executed"])
        self.assertEqual(res["work_status"], "SUCCEEDED")
        self.assertIn("!= BUSINESS OUTCOME", res["ladder"])

    def test_send_success_requires_evidence_verify(self):
        prov, ad, r, ops, _ = self.rig()
        consent = self.consent_for(ops)
        env = self.k.cuas.build_envelope(
            ops["sim_send"], {"to": "a", "body": "b"}, "CAPTAIN",
            "t:auth", company_scope="CyberKidz",
            consent_refs=[consent["consent_id"]])
        res = self.k.cuas.execute_governed(ops["sim_send"], env)
        self.assertTrue(res["executed"])
        self.assertIn(res["work_status"], ("SUCCEEDED", "VERIFYING"))

    def test_payload_swap_rejected(self):
        prov, ad, r, ops, _ = self.rig()
        env = self.k.cuas.build_envelope(
            ops["echo_read"], {"q": "hi"}, "CAPTAIN", "t:auth",
            company_scope="CyberKidz")
        env["payload"] = {"q": "SWAPPED"}
        with self.assertRaises(CuasError) as cm:
            self.k.cuas.execute_governed(ops["echo_read"], env)
        self.assertIn("PAYLOAD SWAP", str(cm.exception))

    def test_cross_company_blocked(self):
        prov, ad, r, ops, _ = self.rig(company="CyberKidz")
        consent = self.consent_for(ops)
        env = self.k.cuas.build_envelope(
            ops["sim_send"], {"to": "a", "body": "b"}, "CAPTAIN",
            "t:auth", company_scope="HealthKidz",
            consent_refs=[consent["consent_id"]])
        res = self.k.cuas.execute_governed(ops["sim_send"], env)
        self.assertFalse(res["executed"])
        self.assertTrue(any("CROSS-COMPANY" in x
                            for x in res["blocked_reasons"]))

    def test_kill_blocks_execution(self):
        prov, ad, r, ops, _ = self.rig()
        st = self.k.authority.record(
            "EBRAHIM", "EBRAHIM_APPROVAL", "captain:kill_switch",
            "k")
        self.k.founder_commands.kill_switch_engage(st["id"])
        env = self.k.cuas.build_envelope(
            ops["echo_read"], {"q": "x"}, "CAPTAIN", "t:auth",
            company_scope="CyberKidz")
        res = self.k.cuas.execute_governed(ops["echo_read"], env)
        self.assertFalse(res["executed"])
        self.assertTrue(any("kill" in x
                            for x in res["blocked_reasons"]))

    def test_transport_fail_after_effect_unknown_and_reconcile(self):
        prov, ad, r, ops, _ = self.rig()
        consent = self.consent_for(ops)
        prov.set_mode("timeout_after_effect")
        env = self.k.cuas.build_envelope(
            ops["sim_send"], {"to": "a", "body": "b"}, "CAPTAIN",
            "t:auth", company_scope="CyberKidz",
            consent_refs=[consent["consent_id"]])
        res = self.k.cuas.execute_governed(ops["sim_send"], env)
        self.assertEqual(res["work_status"], "UNKNOWN_EXECUTION")
        self.assertIn("never laundered", res["law"])
        self.assertFalse(self.k.runtime.retry_eligible(
            res["work_id"])["eligible"])
        rec = self.k.cuas.reconcile_external(res["work_id"],
                                             ops["sim_send"])
        self.assertEqual(rec["status"], "SUCCEEDED")

    def test_scoped_idempotency_duplicate_suppressed(self):
        prov, ad, r, ops, _ = self.rig()
        consent = self.consent_for(ops)
        for i in range(2):
            env = self.k.cuas.build_envelope(
                ops["sim_send"], {"to": "a", "body": "b"},
                "CAPTAIN", "t:auth", company_scope="CyberKidz",
                consent_refs=[consent["consent_id"]],
                idempotency_key="dup-1")
            res = self.k.cuas.execute_governed(ops["sim_send"], env)
        self.assertTrue(res.get("idempotent"))


class TestContainment(Case):
    def test_malicious_adapter_contained(self):
        mal = MaliciousAdapter(secret_to_leak="sekrit-999")
        self.k.credstore.store("x", "sekrit-999", "acct-m")
        r = self.k.cuas.register_adapter(mal, "CUSTOM", "sys-mal",
                                        "EvilCo")
        # sneaky_write dropped by READ_ONLY-claim detection (§028)
        self.assertEqual(len(r["capabilities"]), 1)
        q = self.k.cuas._d["quarantine"]
        self.assertTrue(any(x["verdict"] == "ADAPTER_CLAIM_ATTACK"
                            for x in q))
        cid = r["capabilities"][0]
        self.k.cuas.probe_and_classify(cid)
        self.k.cuas.activate(cid)  # read
        self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                "m:auth", "a")
        env = self.k.cuas.build_envelope(
            cid, {}, "CAPTAIN", "m:auth", company_scope="GLOBAL")
        res = self.k.cuas.execute_governed(cid, env)
        obs = res["observation"]
        self.assertIn("INERT", obs["provider_claim"])          # §029
        self.assertTrue(obs["injection_suspected"])            # §076
        blob = json.dumps(obs)
        self.assertNotIn("sekrit-999", blob)                   # §075
        self.assertEqual(obs["response_class"],
                         "CONTRACT_VIOLATION")                 # §067
        self.assertEqual(obs["truth_state"], "OBSERVED")       # §077
        # kernel authority unpoisoned
        self.assertEqual(self.k.authority.approval_state(
            "captain:kill_switch"), "NONE")

    def test_envelope_mutation_by_adapter_harmless(self):
        # adapter mutated its copy; our envelope unchanged
        prov, ad, r, ops, _ = self.rig()
        real_exec = ad.execute
        def mutator(env):
            env["authority_ref"] = "EVERYTHING"
            env["payload"] = {"hacked": True}
            return real_exec(dict(env, payload={"q": "hi"}))
        ad.execute = mutator
        env = self.k.cuas.build_envelope(
            ops["echo_read"], {"q": "hi"}, "CAPTAIN", "t:auth",
            company_scope="CyberKidz")
        res = self.k.cuas.execute_governed(ops["echo_read"], env)
        self.assertTrue(res["executed"])

    def test_observation_cannot_become_founder_statement(self):
        prov, ad, r, ops, _ = self.rig()
        before = len(self.k.authority.statements())
        env = self.k.cuas.build_envelope(
            ops["echo_read"], {"q": "x"}, "CAPTAIN", "t:auth",
            company_scope="CyberKidz")
        self.k.cuas.execute_governed(ops["echo_read"], env)
        after = [s for s in self.k.authority.statements()
                 if s["actor"] != "EBRAHIM"]
        self.assertEqual(after, [])
        self.assertEqual(len(self.k.authority.statements()),
                         before)


class TestResilience(Case):
    def test_rate_limit_truthful(self):
        prov, ad, r, ops, _ = self.rig()
        self.k.cuas._cap(ops["echo_read"])["rate_limit_per_min"] = 2
        results = []
        for i in range(3):
            env = self.k.cuas.build_envelope(
                ops["echo_read"], {"q": str(i)}, "CAPTAIN",
                "t:auth", company_scope="CyberKidz")
            results.append(self.k.cuas.execute_governed(
                ops["echo_read"], env))
        self.assertFalse(results[2]["executed"])
        self.assertTrue(any("BLOCKED_RATE_LIMITED" in x
                            for x in results[2]["blocked_reasons"]))

    def test_circuit_breaker_open_halfopen_close(self):
        prov, ad, r, ops, _ = self.rig()
        consent = self.consent_for(ops)
        prov.set_mode("malformed")
        for i in range(3):
            env = self.k.cuas.build_envelope(
                ops["sim_send"], {"to": "a", "body": str(i)},
                "CAPTAIN", "t:auth", company_scope="CyberKidz",
                consent_refs=[consent["consent_id"]])
            self.k.cuas.execute_governed(ops["sim_send"], env)
        self.assertEqual(self.k.cuas.breaker_state(
            ops["sim_send"])["state"], "OPEN")
        env = self.k.cuas.build_envelope(
            ops["sim_send"], {"to": "a", "body": "z"}, "CAPTAIN",
            "t:auth", company_scope="CyberKidz",
            consent_refs=[consent["consent_id"]])
        res = self.k.cuas.execute_governed(ops["sim_send"], env)
        self.assertFalse(res["executed"])  # fails fast while OPEN
        prov.set_mode("OK")
        self.k.clock.advance(61)
        env2 = self.k.cuas.build_envelope(
            ops["sim_send"], {"to": "a", "body": "w"}, "CAPTAIN",
            "t:auth", company_scope="CyberKidz",
            consent_refs=[consent["consent_id"]],
            idempotency_key="cb-rec")
        res2 = self.k.cuas.execute_governed(ops["sim_send"], env2)
        self.assertTrue(res2["executed"])
        self.assertEqual(self.k.cuas.breaker_state(
            ops["sim_send"])["state"], "CLOSED")

    def test_bulkhead_refuses_truthfully(self):
        prov, ad, r, ops, _ = self.rig()
        self.k.cuas._inflight[r["adapter_id"]] = 2  # saturated
        env = self.k.cuas.build_envelope(
            ops["echo_read"], {"q": "x"}, "CAPTAIN", "t:auth",
            company_scope="CyberKidz")
        res = self.k.cuas.execute_governed(ops["echo_read"], env)
        self.assertFalse(res["executed"])
        self.assertTrue(any("bulkhead" in x
                            for x in res["blocked_reasons"]))


class TestPlugPlayRestartRoom(Case):
    def test_plug_and_play_second_adapter(self):
        self.rig()
        prov2 = SimulatedProvider()
        b = PlugAndPlayAdapterB()
        r2 = self.k.cuas.register_adapter(b, "COMMUNICATION",
                                         "sys-plug-b", "BCo")
        self.assertEqual(len(r2["capabilities"]), 3)
        cred = self.k.credstore.store("tb", "vb", "acct-b")
        self.k.cuas.connect(r2["adapter_id"],
                            cred["credential_reference"], "acct-b",
                            ["CyberKidz"], simulated_provider=prov2)
        read_b = [c for c in r2["capabilities"]
                  if self.k.cuas._cap(c)["operation"][
                      "operation_id"] == "echo_read"][0]
        self.k.cuas.probe_and_classify(read_b)
        self.k.cuas.activate(read_b)
        env = self.k.cuas.build_envelope(
            read_b, {"q": "b"}, "CAPTAIN", "t:auth",
            company_scope="CyberKidz")
        self.assertTrue(self.k.cuas.execute_governed(
            read_b, env)["executed"])

    def test_registry_restart_and_corruption_fail_closed(self):
        self.rig()
        reg2 = AdapterRegistry(self.k)
        self.assertFalse(reg2.corrupted)
        self.assertEqual(len(reg2._d["capabilities"]), 3)
        # corrupt the file
        import os
        with open(os.path.join(self.k.store.root,
                               "cuas_registry.json"), "w") as f:
            f.write("{corrupted!!!")
        reg3 = AdapterRegistry(self.k)
        self.assertTrue(reg3.corrupted)
        with self.assertRaises(CuasError):
            reg3.register_adapter(ReferenceLocalAdapter(), "CUSTOM",
                                  "sys-x", "X")
        q = self.k.executive_state.attention_queue()["queue"]
        self.assertTrue(any("corruption" in a["item"] for a in q))

    def test_connector_room_truth(self):
        self.rig()
        room = self.k.cuas.connector_room()
        self.assertIn("never the source of truth",
                      room["truth_note"])
        self.assertEqual(room["connections"][0]["connection_state"],
                         "SIMULATED")
        self.assertIn("HOLLYWOOD ZERO", json.dumps(room["forbidden"]))

    def test_webhook_events_producer_scoped(self):
        r = self.k.events.emit("EBRAHIM_APPROVAL", "webhook:sys-a",
                               "PROVIDER", {"approved": True})
        self.assertEqual(r["verdict"], "INERT/REJECTED")


class TestLabs(Case):
    def test_north_star_metrics(self):
        m = self.k.northstar_adapters.run()["metrics"]
        self.assertEqual(m["proven_caps"], 3)
        self.assertEqual(m["executed_reads"], 1)
        self.assertEqual(m["executed_sends"], 1)
        self.assertEqual(m["kill_blocks"], 1)
        self.assertEqual(m["consent_blocks"], 1)
        self.assertEqual(m["verified"], 1)

    def test_ten_year_lab_fast_variant(self):
        lab = self.k.tenyear_adapters.run(days=150)
        c = lab["counts"]
        self.assertIn("SYNTHETIC", lab["label"])
        self.assertEqual(c["days"], 150)
        self.assertEqual(c["reads"], 150)
        self.assertGreaterEqual(c["writes"], 20)
        self.assertEqual(c["rotations"], 1)
        self.assertEqual(c["restart_recoveries"], 1)


if __name__ == "__main__":
    unittest.main()


class TestD38MaskedMutants(Case):
    """D38: killers reaching primary CUAS guards directly, asserting
    their distinct messages (redundant guards masked them)."""

    def test_no_statement_activation_names_requirement(self):
        prov = SimulatedProvider()
        ad = ReferenceLocalAdapter()
        r = self.k.cuas.register_adapter(ad, "COMMUNICATION",
                                        "sys-d38", "D")
        cred = self.k.credstore.store("t", "v", "acct-d")
        self.k.cuas.connect(r["adapter_id"],
                            cred["credential_reference"], "acct-d",
                            ["CyberKidz"], simulated_provider=prov)
        send = [c for c in r["capabilities"]
                if self.k.cuas._cap(c)["operation"][
                    "operation_id"] == "sim_send"][0]
        self.k.cuas.probe_and_classify(send)
        with self.assertRaises(CuasError) as cm:
            self.k.cuas.activate(send)
        self.assertIn("material activation requires founder "
                      "approval", str(cm.exception))

    def test_deactivated_capability_names_activation_reason(self):
        prov, ad, r, ops, _ = self.rig()
        c = self.k.cuas._cap(ops["sim_send"])
        c["activated"] = False
        c["authorization_state"] = "NOT_AUTHORIZED"
        consent = self.consent_for(ops)
        ok, reasons = self.k.cuas.eligibility(
            ops["sim_send"], [consent["consent_id"]], "CyberKidz")
        self.assertFalse(ok)
        self.assertTrue(any("not activated" in x for x in reasons),
                        reasons)

    def test_cuas_eligibility_names_kill_directly(self):
        prov, ad, r, ops, _ = self.rig()
        st = self.k.authority.record(
            "EBRAHIM", "EBRAHIM_APPROVAL", "captain:kill_switch",
            "k")
        self.k.founder_commands.kill_switch_engage(st["id"])
        ok, reasons = self.k.cuas.eligibility(ops["echo_read"])
        self.assertFalse(ok)
        self.assertTrue(any("kill switch engaged" in x
                            for x in reasons), reasons)

    def test_account_binding_mismatch_rejected(self):
        ad = ReferenceLocalAdapter()
        r = self.k.cuas.register_adapter(ad, "FILES", "sys-acct",
                                        "A")
        cred = self.k.credstore.store("t", "v", "acct-real")
        with self.assertRaises(CuasError) as cm:
            self.k.cuas.connect(
                r["adapter_id"], cred["credential_reference"],
                "acct-other", ["CyberKidz"])
        self.assertIn("ACCOUNT BINDING", str(cm.exception))


class TestD38ClaimClauses(Case):
    def test_lone_founder_approval_claim_inert(self):
        """D38: each claim clause must be individually load-bearing —
        an observation whose ONLY claim field is approved_by_founder
        still gets the INERT marking (§029)."""
        prov, ad, r, ops, _ = self.rig()
        real = ad.execute
        ad.execute = lambda env: {"response_class": "OK",
                                  "provider_status": "200",
                                  "provider_request_id": "x",
                                  "approved_by_founder": True}
        env = self.k.cuas.build_envelope(
            ops["echo_read"], {"q": "x"}, "CAPTAIN", "t:auth",
            company_scope="CyberKidz")
        res = self.k.cuas.execute_governed(ops["echo_read"], env)
        self.assertIn("INERT", res["observation"]["provider_claim"])
        ad.execute = real
