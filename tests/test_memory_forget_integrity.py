import json
import os
import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.memory import (WriteAuthority, MemoryIntegrityError,
                                 MemoryAuthorityError, MemoryValidationError,
                                 StaleMemoryUpdate, UnknownMemory, _record_hash)


class MemCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)
        self.mc = self.k.memory

    def tearDown(self):
        self.dir.cleanup()

    def mk(self, subject="s", content="c", mtype="FOUNDER_STATEMENT",
           domain="PERSONAL", **kw):
        return self.mc.create(subject=subject, content=content,
                              memory_type=mtype, domain=domain, **kw)

    def raw(self):
        with open(self.k.store.path("memories.json")) as f:
            return json.load(f)

    def write_raw(self, data):
        with open(self.k.store.path("memories.json"), "w") as f:
            json.dump(data, f)


SECRET = "the-secret-ivory-lounge-password-phrase"


class TestForget(MemCase):
    def test_forget_removes_from_all_normal_retrieval(self):
        a = self.mk(subject="sec", content=SECRET)
        self.mc.forget(a["memory_id"])
        self.assertEqual(self.mc.retrieve(subject="sec"), [])
        self.assertEqual(self.mc.retrieve(), [])
        self.assertIsNone(self.mc.effective("sec"))
        with self.assertRaises(UnknownMemory):
            self.mc.get(a["memory_id"])
        ids = [r["memory_id"] for r in self.mc.retrieve()]
        self.assertNotIn(a["memory_id"], ids)

    def test_forget_purges_content_from_disk(self):
        a = self.mk(subject="sec", content=SECRET)
        self.mc.forget(a["memory_id"])
        with open(self.k.store.path("memories.json")) as f:
            disk = f.read()
        self.assertNotIn(SECRET, disk)
        self.assertNotIn("sec", json.loads(disk)["records"][a["memory_id"]].get("subject", ""))

    def test_forget_tombstones_entire_supersession_chain(self):
        a = self.mk(subject="sec", content=SECRET + " v1")
        b = self.mc.correct(a["memory_id"], SECRET + " v2")
        self.mc.forget(b["memory_id"])
        with open(self.k.store.path("memories.json")) as f:
            disk = f.read()
        self.assertNotIn(SECRET, disk)
        for mid in (a["memory_id"], b["memory_id"]):
            self.assertEqual(self.raw()["records"][mid]["status"], "TOMBSTONED")

    def test_forgotten_content_never_in_audit(self):
        a = self.mk(subject="sec", content=SECRET)
        self.mc.explain("sec")
        self.mc.forget(a["memory_id"])
        with open(os.path.join(self.dir.name, "var", "audit.jsonl")) as f:
            self.assertNotIn(SECRET, f.read())

    def test_forget_survives_restart(self):
        a = self.mk(subject="sec", content=SECRET)
        self.mc.forget(a["memory_id"])
        k2 = CaptainMind(self.dir.name)
        self.assertEqual(k2.memory.retrieve(subject="sec"), [])
        with self.assertRaises(UnknownMemory):
            k2.memory.get(a["memory_id"])

    def test_forget_replay_refused(self):
        a = self.mk(subject="sec", content=SECRET)
        self.mc.forget(a["memory_id"])
        with self.assertRaises(StaleMemoryUpdate):
            self.mc.forget(a["memory_id"])

    def test_forget_is_founder_only(self):
        a = self.mk(subject="sec", content=SECRET)
        with self.assertRaises(MemoryAuthorityError):
            self.mc.forget(a["memory_id"], actor="CAPTAIN")
        self.assertEqual(len(self.mc.retrieve(subject="sec")), 1)

    def test_tombstone_keeps_minimum_evidence(self):
        a = self.mk(subject="sec", content=SECRET)
        self.mc.forget(a["memory_id"])
        tomb = self.raw()["records"][a["memory_id"]]
        self.assertEqual(tomb["status"], "TOMBSTONED")
        self.assertEqual(tomb["content_hash"], a["content_hash"])
        self.assertIn("tombstoned_at", tomb)
        self.assertNotIn("content", tomb)
        self.assertNotIn("subject", tomb)


class TestIntegrityAttacks(MemCase):
    def test_disk_tamper_detected_on_fresh_boot(self):
        a = self.mk(subject="s", content="real")
        data = self.raw()
        data["records"][a["memory_id"]]["content"] = "forged"
        self.write_raw(data)
        with self.assertRaises(MemoryIntegrityError):
            CaptainMind(self.dir.name)

    def test_foreign_captain_record_refused(self):
        a = self.mk(subject="s", content="real")
        data = self.raw()
        rec = data["records"][a["memory_id"]]
        rec["captain_id"] = "captain-intruder"
        body = {k: v for k, v in rec.items() if k != "record_hash"}
        rec["record_hash"] = _record_hash(body)  # attacker even fixes the hash
        self.write_raw(data)
        with self.assertRaises(MemoryIntegrityError):
            CaptainMind(self.dir.name)

    def test_foreign_store_refused(self):
        data = self.raw()
        data["captain_id"] = "captain-somebody-else"
        self.write_raw(data)
        with self.assertRaises(MemoryIntegrityError):
            CaptainMind(self.dir.name)

    def test_truncated_store_fails_closed(self):
        self.mk()
        p = self.k.store.path("memories.json")
        with open(p) as f:
            blob = f.read()
        with open(p, "w") as f:
            f.write(blob[: len(blob) // 2])
        with self.assertRaises(MemoryIntegrityError):
            CaptainMind(self.dir.name)

    def test_broken_supersession_link_detected(self):
        a = self.mk(subject="s", content="v1")
        b = self.mc.correct(a["memory_id"], "v2")
        data = self.raw()
        rec = data["records"][b["memory_id"]]
        rec["supersedes"] = "mem-ghost"
        body = {k: v for k, v in rec.items() if k != "record_hash"}
        rec["record_hash"] = _record_hash(body)
        self.write_raw(data)
        with self.assertRaises(MemoryIntegrityError):
            CaptainMind(self.dir.name)

    def test_future_and_malformed_timestamps_refused_on_write(self):
        with self.assertRaises(MemoryValidationError):
            self.mk(observed_at=time.time() + 9999)
        with self.assertRaises(MemoryValidationError):
            self.mk(observed_at="yesterday")
        with self.assertRaises(MemoryValidationError):
            self.mk(observed_at=True)

    def test_integrity_failure_is_audited(self):
        a = self.mk(subject="s", content="real")
        data = self.raw()
        data["records"][a["memory_id"]]["content"] = "forged"
        self.write_raw(data)
        try:
            CaptainMind(self.dir.name)
        except MemoryIntegrityError:
            pass
        with open(os.path.join(self.dir.name, "var", "audit.jsonl")) as f:
            self.assertIn("MEMORY_INTEGRITY_FAILURE", f.read())


class TestRestartReconstruction(MemCase):
    def test_exact_effective_state_reconstructs(self):
        self.mk(subject="design", content="dark cinematic", mtype="PREFERENCE",
                domain="PREFERENCE", scope="PRODUCT:captain_world")
        g = self.mk(subject="design", content="global default", mtype="PREFERENCE",
                    domain="PREFERENCE", scope="GLOBAL")
        self.mc.correct(g["memory_id"], "global default v2")
        snapshot = {
            "cw": self.mc.effective("design", "PRODUCT:captain_world")["content"],
            "gl": self.mc.effective("design", "GLOBAL")["content"],
        }
        k2 = CaptainMind(self.dir.name)
        self.assertEqual(k2.memory.effective("design", "PRODUCT:captain_world")["content"],
                         snapshot["cw"])
        self.assertEqual(k2.memory.effective("design", "GLOBAL")["content"],
                         snapshot["gl"])
        self.assertEqual(k2.memory.effective("design", "GLOBAL")["version"], 2)

    def test_identity_fingerprint_compatible_with_memory_ops(self):
        self.mk()
        self.assertTrue(self.k.identity.verify_integrity())
        k2 = CaptainMind(self.dir.name)
        self.assertTrue(k2.identity.verify_integrity())
        self.assertEqual(k2.identity.captain_id, self.k.identity.captain_id)


class TestMemoryCommandsAndDemo(MemCase):
    def test_remember_returns_exactly_what_was_stored(self):
        out = self.k.memory_commands.remember(
            "Remember that I prefer cinematic dark presentation for Captain World.")
        stored = self.mc.get(out["stored"]["memory_id"])
        self.assertEqual(stored, out["stored"])
        self.assertEqual(stored["memory_type"], "PREFERENCE")
        self.assertEqual(stored["scope"], "PRODUCT:captain_world")
        self.assertEqual(stored["authority"], "EBRAHIM_EXPLICIT")

    def test_conservative_classification_is_flagged(self):
        out = self.k.memory_commands.remember("Remember that the lion is golden.")
        self.assertTrue(out["classification"]["conservative"])
        self.assertEqual(out["stored"]["memory_type"], "FOUNDER_STATEMENT")
        self.assertEqual(out["stored"]["scope"], "GLOBAL")

    def test_commands_are_founder_only(self):
        with self.assertRaises(MemoryAuthorityError):
            self.k.memory_commands.remember("Remember X", actor="CAPTAIN")
        a = self.mk()
        for op in (lambda: self.k.memory_commands.correct(a["memory_id"], "y", actor="SYSTEM"),
                   lambda: self.k.memory_commands.forget(a["memory_id"], actor="CAPTAIN"),
                   lambda: self.k.memory_commands.what_do_you_remember("s", actor="TOOL")):
            with self.assertRaises(MemoryAuthorityError):
                op()

    def test_spec_demo_end_to_end(self):
        mcmd = self.k.memory_commands
        cw = mcmd.remember(
            "Remember that I prefer cinematic dark presentation for Captain World.")
        ans = mcmd.what_do_you_remember("captain_world.presentation",
                                        "PRODUCT:captain_world")
        self.assertIn("cinematic dark", ans["current"])
        self.assertEqual(ans["type"], "PREFERENCE")
        self.assertEqual(ans["scope"], "PRODUCT:captain_world")
        self.assertTrue(ans["founder_authored"])
        time.sleep(0.01)
        mcmd.remember("For HealthKidz I prefer warm ivory and green presentation.")
        # HealthKidz preference must NOT overwrite Captain World preference
        again = mcmd.what_do_you_remember("captain_world.presentation",
                                          "PRODUCT:captain_world")
        self.assertIn("cinematic dark", again["current"])
        hk = mcmd.what_do_you_remember("healthkidz.presentation",
                                       "PRODUCT:healthkidz")
        self.assertIn("warm ivory and green", hk["current"])
        # temporary preference, then forget, then restart: gone
        tmp = mcmd.remember(
            "Remember that temporarily I prefer the test palette for Captain World.")
        self.assertEqual(tmp["stored"]["memory_type"], "TEMPORARY_CONTEXT")
        mcmd.forget(tmp["stored"]["memory_id"])
        k2 = CaptainMind(self.dir.name)
        self.assertEqual(k2.memory.retrieve(memory_type="TEMPORARY_CONTEXT"), [])
        with self.assertRaises(UnknownMemory):
            k2.memory.get(tmp["stored"]["memory_id"])
        self.assertIn("cinematic dark",
                      k2.memory.effective("captain_world.presentation",
                                          "PRODUCT:captain_world")["content"])

    def test_explain_reports_history_and_no_fake_confidence(self):
        a = self.mk(subject="s", content="v1")
        self.mc.correct(a["memory_id"], "v2")
        ans = self.mc.explain("s")
        self.assertEqual(ans["current"], "v2")
        self.assertEqual([h["version"] for h in ans["history"]], [1, 2])
        self.assertEqual(ans["confidence"]["kind"], "SOURCE_CERTAIN")

    def test_explain_unknown_subject_truthful(self):
        ans = self.mc.explain("never-stored")
        self.assertIsNone(ans["current"])
        self.assertIn("no active memory", ans["note"])

    def test_memory_audit_events_present(self):
        a = self.mk(subject="s", content="v1")
        self.mc.correct(a["memory_id"], "v2")
        self.mc.explain("s")
        b = self.mk(subject="q", content="x")
        self.mc.forget(b["memory_id"])
        events = [e["event"] for e in self.k.audit.entries()]
        for ev in ("MEMORY_CREATE", "MEMORY_SUPERSEDE", "MEMORY_READ",
                   "MEMORY_FORGET"):
            self.assertIn(ev, events)
        self.assertEqual(self.k.audit.verify_chain(), len(events))

    def test_memory_core_capability_registered_truthfully(self):
        self.assertEqual(self.k.capabilities.truth("memory_core")["state"], "LOCAL REAL")
        self.assertTrue(self.k.capabilities.truth("memory_core")["evidence"])


if __name__ == "__main__":
    unittest.main()
