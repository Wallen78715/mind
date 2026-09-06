import hashlib
import os
import tempfile
import time
import unittest

from captain_mind.kernel import CaptainMind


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

    def tearDown(self):
        self.dir.cleanup()

    def ev(self):
        return self.k.world.add_evidence(
            "RUNTIME_EVIDENCE", f"v:{time.time()}")["evidence_id"]


class TestVaultReadOnly(Case):
    def test_full_vault_writes_nothing(self):
        # populate governed state first
        self.k.missions.create_mission("m", "i", "t")
        self.k.executive_state.needs_ebrahim(
            "q", "d", ["a"], "a", self.ev())
        self.k.executive_ops.add_blocker("m:x", "EXTERNAL", "d", "o",
                                         "i")
        before = store_fingerprint(self.dir.name)
        v = self.k.vault.full_vault()
        after = store_fingerprint(self.dir.name)
        self.assertEqual(before, after,
                         "vault surfaces must be strictly read-only")
        self.assertTrue(v["read_only"])
        self.assertEqual(len(v["surfaces"]), 13)

    def test_vault_grants_no_authority(self):
        v = self.k.vault.full_vault()
        self.assertIn("VAULT != AUTHORITY", v["authority_note"])
        for s in v["surfaces"].values():
            self.assertIn("VAULT != AUTHORITY", s["authority_note"])
        self.assertFalse(hasattr(self.k.vault, "approve"))
        self.assertFalse(hasattr(self.k.vault, "execute"))

    def test_no_mutators_exposed(self):
        public = [m for m in dir(self.k.vault)
                  if not m.startswith("_")]
        for m in public:
            self.assertFalse(any(m.startswith(v) for v in
                                 ("set", "add", "create", "update",
                                  "delete", "write", "grant",
                                  "approve", "engage", "release")),
                             f"mutator-like surface method: {m}")


class TestVaultTruth(Case):
    def test_hz_doorway_locked_and_truthful(self):
        d = self.k.vault.hz_doorway()
        self.assertEqual(d["state"], "NOT_CONNECTED")
        self.assertEqual(d["doorway"], "LOCKED")
        self.assertIn("does not create a connection", d["note"])

    def test_canon_doorway_body_truth(self):
        d = self.k.vault.canon_doorway()
        self.assertEqual(d["captain_body"],
                         "AWAITING APPROVED PRODUCTION ASSET")

    def test_mission_wall_percentage_firewall_survives(self):
        self.k.missions.create_mission("m", "i", "t")
        w = self.k.vault.mission_wall()
        self.assertIsNone(w["progress"][0]["percentage"])
        self.assertIn("PERCENTAGE FIREWALL",
                      w["progress"][0]["percentage_note"])

    def test_mission_wall_shows_open_blockers(self):
        b = self.k.executive_ops.add_blocker(
            "m:x", "EXTERNAL", "vendor wait", "vendor", "delay")
        w = self.k.vault.mission_wall()
        ids = [x["blocker_id"] for x in w["open_blockers"]]
        self.assertIn(b["blocker_id"], ids)
        self.k.executive_ops.resolve_blocker(b["blocker_id"],
                                             self.ev())
        w2 = self.k.vault.mission_wall()
        self.assertEqual(w2["open_blockers"], [])

    def test_capability_lab_never_hides_degraded(self):
        cid = self.k.capability2e.register_capability(
            "d", "REASONING", "p")["capability_id"]
        self.k.promotion.degrade(cid, "quality_regression",
                                 self.ev())
        lab = self.k.vault.capability_lab()
        self.assertEqual(len(lab["degraded"]), 1)
        self.assertTrue(lab["degraded_never_hidden"])

    def test_decision_desk_open_items_and_laundering_note(self):
        n = self.k.executive_state.needs_ebrahim(
            "q", "d", ["a"], "a", self.ev(), batch_key="k")
        desk = self.k.vault.decision_desk()
        self.assertEqual(len(desk["open_needs_ebrahim"]), 1)
        self.assertIn("never becomes a founder decision",
                      desk["laundering_note"])
        st = self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                     "decision:q", "a")["id"]
        self.k.executive_state.close_needs(n["needs_id"], "a", st)
        self.assertEqual(
            self.k.vault.decision_desk()["open_needs_ebrahim"], [])

    def test_command_room_kill_and_constraints(self):
        self.k.founder_commands.compile("Don't spend money.")
        r = self.k.vault.command_room()
        self.assertFalse(r["kill_switch_active"])
        self.assertIn("zero_spend", r["active_constraints"])
        st = self.k.authority.record("EBRAHIM", "EBRAHIM_APPROVAL",
                                     "captain:kill_switch", "x")["id"]
        self.k.founder_commands.kill_switch_engage(st)
        self.assertTrue(
            self.k.vault.command_room()["kill_switch_active"])

    def test_lions_room_sixteen_and_hz_note(self):
        r = self.k.vault.lions_room()
        self.assertEqual(len(r["hq_lions"]), 8)
        self.assertEqual(len(r["hz_lions"]), 8)
        self.assertIn("NOT CONNECTED", r["hz_note"])

    def test_opportunity_labels_survive(self):
        self.k.executive_ops.add_opportunity("x", "maybe big")
        b = self.k.vault.opportunity_board()
        self.assertEqual(b["opportunities"][0]["label"],
                         "SPECULATIVE")

    def test_morning_brief_data_no_side_effects_and_honest(self):
        before_briefs = len(self.k.executive_state._d["briefs"])
        before_snaps = len(self.k.executive_state._d["snapshots"])
        d = self.k.vault.morning_brief_data()
        self.assertIn("No autonomous execution occurred",
                      d["overnight_truth"])
        self.assertEqual(len(self.k.executive_state._d["briefs"]),
                         before_briefs)
        self.assertEqual(len(self.k.executive_state._d["snapshots"]),
                         before_snaps)

    def test_projects_room_connection_truth(self):
        r = self.k.vault.projects_room()
        self.assertEqual(r["projects"]["Hollywood Zero"]
                         ["connection"], "NOT_CONNECTED")
        self.assertEqual(r["projects"]["Captain Mind"]["connection"],
                         "CONNECTED")


if __name__ == "__main__":
    unittest.main()


class TestVaultAliasing(Case):
    def test_hostile_consumer_cannot_poison_kernel(self):
        self.k.founder_commands.compile("Don't spend money.")
        n = self.k.executive_state.needs_ebrahim(
            "q", "d", ["a"], "rec", self.ev())
        v = self.k.vault.full_vault()
        v["surfaces"]["command_room"]["active_constraints"].get(
            "zero_spend", {})["value"] = False
        for x in v["surfaces"]["decision_desk"][
                "open_needs_ebrahim"]:
            x["captain_recommendation"] = "POISONED"
            x["options"].append("POISONED")
        v["surfaces"]["projects"]["projects"]["Hollywood Zero"][
            "connection"] = "CONNECTED"
        self.assertTrue(self.k.founder_commands.active_constraints()
                        ["zero_spend"]["value"])
        nn = self.k.executive_state._d["needs_ebrahim"][n["needs_id"]]
        self.assertEqual(nn["captain_recommendation"], "rec")
        self.assertNotIn("POISONED", nn["options"])
        self.assertEqual(self.k.executive_ops._d["projects"]
                         ["Hollywood Zero"]["connection"],
                         "NOT_CONNECTED")
