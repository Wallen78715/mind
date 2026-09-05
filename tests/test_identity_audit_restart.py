import json
import os
import tempfile
import unittest

from captain_mind.kernel import CaptainMind
from captain_mind.identity import IdentityIntegrityError
from captain_mind.audit import AuditLedger, AuditIntegrityError


class TestIdentity(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.k = CaptainMind(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_identity_fields_exist(self):
        s = self.k.identity.summary()
        for field in ("captain_id", "mind_version", "boot_id", "session_id",
                      "boot_count", "created_at", "provenance"):
            self.assertIn(field, s)
        self.assertTrue(s["captain_id"].startswith("captain-"))
        self.assertEqual(s["provenance"]["creator"], "Ebrahim")

    def test_identity_integrity_passes_clean(self):
        self.assertTrue(self.k.identity.verify_integrity())

    def test_identity_tamper_detected(self):
        p = self.k.store.path("identity.json")
        with open(p) as f:
            data = json.load(f)
        data["core"]["captain_id"] = "captain-forged"
        with open(p, "w") as f:
            json.dump(data, f)
        with self.assertRaises(IdentityIntegrityError):
            self.k.identity.verify_integrity()

    def test_identity_file_missing_detected(self):
        os.remove(self.k.store.path("identity.json"))
        with self.assertRaises(IdentityIntegrityError):
            self.k.identity.verify_integrity()


class TestRestartContinuity(unittest.TestCase):
    def test_restart_preserves_captain_id_and_increments_boot(self):
        with tempfile.TemporaryDirectory() as d:
            k1 = CaptainMind(d)
            cid, boot1, count1 = k1.identity.captain_id, k1.identity.boot_id, k1.identity.boot_count
            del k1
            k2 = CaptainMind(d)  # simulated process restart from disk
            self.assertEqual(k2.identity.captain_id, cid)
            self.assertNotEqual(k2.identity.boot_id, boot1)
            self.assertEqual(k2.identity.boot_count, count1 + 1)

    def test_restart_preserves_capabilities_authority_audit(self):
        with tempfile.TemporaryDirectory() as d:
            k1 = CaptainMind(d)
            k1.authority.record("EBRAHIM", "EBRAHIM_APPROVAL", subject="asset-x")
            n1 = k1.audit.verify_chain()
            del k1
            k2 = CaptainMind(d)
            self.assertTrue(k2.authority.is_approved("asset-x"))
            self.assertEqual(k2.capabilities.truth("planning")["state"], "LOCAL REAL")
            self.assertGreater(k2.audit.verify_chain(), n1)  # boot audited on chain


class TestAudit(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "audit.jsonl")
        self.ledger = AuditLedger(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def test_chain_verifies(self):
        for i in range(5):
            self.ledger.append({"event": "E", "i": i})
        self.assertEqual(self.ledger.verify_chain(), 5)

    def test_tamper_content_detected(self):
        self.ledger.append({"event": "A"})
        self.ledger.append({"event": "B"})
        with open(self.path) as f:
            lines = f.read().splitlines()
        e = json.loads(lines[0])
        e["event"] = "FORGED"
        lines[0] = json.dumps(e, sort_keys=True)
        with open(self.path, "w") as f:
            f.write("\n".join(lines) + "\n")
        with self.assertRaises(AuditIntegrityError):
            AuditLedger(self.path).verify_chain()

    def test_delete_line_detected(self):
        for i in range(3):
            self.ledger.append({"event": "E", "i": i})
        with open(self.path) as f:
            lines = f.read().splitlines()
        with open(self.path, "w") as f:
            f.write("\n".join(lines[:1] + lines[2:]) + "\n")
        with self.assertRaises(AuditIntegrityError):
            AuditLedger(self.path).verify_chain()

    def test_reserved_fields_rejected(self):
        with self.assertRaises(AuditIntegrityError):
            self.ledger.append({"event": "X", "hash": "spoof"})

    def test_concurrent_writers_resync_chain(self):
        """D10 regression: a second ledger instance appending to the same
        file must link onto the real disk tail, not its stale cache."""
        l2 = AuditLedger(self.path)
        self.ledger.append({"event": "A"})
        l2.append({"event": "B"})
        self.ledger.append({"event": "C"})
        self.assertEqual(AuditLedger(self.path).verify_chain(), 3)

    def test_reload_continues_chain(self):
        self.ledger.append({"event": "A"})
        l2 = AuditLedger(self.path)
        l2.append({"event": "B"})
        self.assertEqual(l2.verify_chain(), 2)


if __name__ == "__main__":
    unittest.main()


class TestIdentityFingerprintIndependent(unittest.TestCase):
    def test_provenance_tamper_caught_on_fresh_boot(self):
        """Kills mutant identity_fingerprint_constant: tampering any core
        field on disk must be caught by the fingerprint alone when a fresh
        kernel boots (no in-memory drift check available)."""
        with tempfile.TemporaryDirectory() as d:
            k1 = CaptainMind(d)
            p = k1.store.path("identity.json")
            del k1
            with open(p) as f:
                data = json.load(f)
            data["core"]["provenance"]["creator"] = "Impostor"
            with open(p, "w") as f:
                json.dump(data, f)
            with self.assertRaises(IdentityIntegrityError):
                CaptainMind(d)

    def test_mind_version_tamper_caught_on_fresh_boot(self):
        with tempfile.TemporaryDirectory() as d:
            k1 = CaptainMind(d)
            p = k1.store.path("identity.json")
            del k1
            with open(p) as f:
                data = json.load(f)
            data["core"]["mind_version"] = "999.0-forged"
            with open(p, "w") as f:
                json.dump(data, f)
            with self.assertRaises(IdentityIntegrityError):
                CaptainMind(d)
