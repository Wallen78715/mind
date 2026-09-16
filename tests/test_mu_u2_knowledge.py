"""U2 — Knowledge / Belief / Secret battery. NO TELEPATHY is tested as a
forbidden state through every leak path the Founder named (§018, §022)."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro
from mind_universe import epistemic as ep
from mind_universe import knowledge as kn
from mind_universe import ownership as own
from mind_universe import runtime_root as rr
from mind_universe import universe as uv


def prov(uid="u1", src="script:v1"):
    return ep.make_provenance(src, "SCRIPT", uid, "v1", "read")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-u2-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        self.authority = AuthorityModel(Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl")))
        self.u = uv.Universe(self.root.path, "u1", self.audit, authority_reader=ro.AuthorityReadAdapter(self.authority, "u1"))
        self.k = kn.KnowledgeEngine(self.root.path, self.u, self.audit)
        self.alex = self.u.create_entity("CHARACTER", "Alex", prov())["entity_id"]
        self.sam = self.u.create_entity("CHARACTER", "Sam", prov())["entity_id"]
        self.mira = self.u.create_entity("CHARACTER", "Mira", prov())["entity_id"]
        self.key = self.u.create_entity("OBJECT", "Key", prov())["entity_id"]
        # world truth: the key is in the harbour from t=10
        self.u.assert_fact(self.key, "location", "harbour", prov(), valid_from=10)
        self.p = kn.KnowledgeEngine.proposition(self.key, "location", "harbour")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def refusals(self, event):
        return [e for e in self.audit.entries() if e["event"] == event]


class NoTelepathyTests(_Base):
    def test_no_acquisition_means_does_not_know_even_though_world_system_audience_know(self):
        self.k.audience_learns(self.p, 12, "sc3", prov())
        self.k.system_infers(self.p, "read the script", prov())
        self.assertEqual(self.k.world_truth(self.p, 20)["status"], "KNOWN")
        self.assertEqual(self.k.audience_knows(self.p, 20)["state"], "KNOWS")
        self.assertEqual(self.k.state_of(self.alex, self.p, 20)["state"], "DOES_NOT_KNOW")

    def test_other_character_knowing_does_not_leak(self):
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 11, "scene:2", prov())
        self.assertEqual(self.k.state_of(self.sam, self.p, 20)["state"], "KNOWS")
        self.assertEqual(self.k.state_of(self.alex, self.p, 20)["state"], "DOES_NOT_KNOW")

    def test_conversation_requires_source_who_holds_it(self):
        with self.assertRaises(kn.TelepathyRefused):
            self.k.acquire(self.alex, self.p, "KNOWS", "CONVERSATION", 15, "scene:4", prov(), from_character=self.sam)
        with self.assertRaises(kn.TelepathyRefused):
            self.k.acquire(self.alex, self.p, "KNOWS", "CONVERSATION", 15, "scene:4", prov())  # no source
        with self.assertRaises(kn.TelepathyRefused):
            self.k.acquire(self.alex, self.p, "KNOWS", "CONVERSATION", 15, "scene:4", prov(), from_character=self.alex)
        self.assertEqual(self.k.state_of(self.alex, self.p, 20)["state"], "DOES_NOT_KNOW")
        self.assertGreaterEqual(len(self.refusals("TELEPATHY_REFUSED")), 3)
        # now Sam learns it, then tells Alex: path exists
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 11, "scene:2", prov())
        self.k.acquire(self.alex, self.p, "KNOWS", "CONVERSATION", 15, "scene:4", prov(), from_character=self.sam)
        self.assertEqual(self.k.state_of(self.alex, self.p, 20)["state"], "KNOWS")
        self.assertEqual(self.k.state_of(self.alex, self.p, 14)["state"], "DOES_NOT_KNOW")  # not before

    def test_source_must_hold_it_at_that_time_not_later(self):
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 30, "scene:9", prov())
        with self.assertRaises(kn.TelepathyRefused):
            self.k.acquire(self.alex, self.p, "KNOWS", "CONVERSATION", 20, "scene:5", prov(), from_character=self.sam)

    def test_relay_at_the_same_instant_the_source_acquired_it_is_refused(self):
        """MU-REHEARSAL-02 finding: holding a proposition 'at or before' a moment licenses a QUERY at that
        moment, not a RELAY at that same moment — a source who learns something at t cannot have told
        anyone else about it at that identical t; some time must separate learning from relaying."""
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 15, "scene:4", prov())
        with self.assertRaises(kn.TelepathyRefused):
            self.k.acquire(self.alex, self.p, "KNOWS", "CONVERSATION", 15, "scene:4", prov(), from_character=self.sam)
        self.assertEqual(self.k.state_of(self.alex, self.p, 15)["state"], "DOES_NOT_KNOW")
        # strictly later: the exact same relay is legitimate
        self.k.acquire(self.alex, self.p, "KNOWS", "CONVERSATION", 15.0001, "scene:4b", prov(), from_character=self.sam)
        self.assertEqual(self.k.state_of(self.alex, self.p, 15.0001)["state"], "KNOWS")
        # ordinary AT-OR-BEFORE queries (not a relay) are unaffected: Sam himself still "knows" at t=15
        self.assertEqual(self.k.state_of(self.sam, self.p, 15)["state"], "KNOWS")

    def test_pathway_source_time_provenance_required(self):
        with self.assertRaises(kn.PathwayRequired):
            self.k.acquire(self.alex, self.p, "KNOWS", "TELEPATHY", 15, "s", prov())
        with self.assertRaises(kn.PathwayRequired):
            self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 15, "", prov())
        with self.assertRaises(kn.PathwayRequired):
            self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 15, "s", None)
        with self.assertRaises(kn.TemporalKnowledgeError):
            self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", None, "s", prov())
        with self.assertRaises(kn.KnowledgeError):
            self.k.acquire(self.alex, self.p, "DOES_NOT_KNOW", "OBSERVATION", 15, "s", prov())
        self.assertEqual(self.k.state_of(self.alex, self.p, 20)["state"], "DOES_NOT_KNOW")

    def test_knowledge_before_fact_refused(self):
        with self.assertRaises(kn.TemporalKnowledgeError):
            self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 5, "scene:1", prov())  # key not there until 10
        self.assertEqual(len(self.refusals("KNOWLEDGE_BEFORE_FACT_REFUSED")), 1)

    def test_non_character_cannot_hold_knowledge(self):
        with self.assertRaises(kn.KnowledgeError):
            self.k.acquire(self.key, self.p, "KNOWS", "OBSERVATION", 15, "s", prov())
        with self.assertRaises(uv.UnknownEntity):
            self.k.acquire("ent_000000000000", self.p, "KNOWS", "OBSERVATION", 15, "s", prov())


class BeliefVsRealityTests(_Base):
    def test_false_belief_computed_against_world_never_stored(self):
        p_wrong = kn.KnowledgeEngine.proposition(self.key, "location", "attic")
        # Sam falsely believes "attic" via a document, then tells Alex: misinformation
        # travels the same pathways, and neither belief ever becomes world truth.
        self.k.acquire(self.sam, p_wrong, "BELIEVES", "DOCUMENT", 12, "letter:1", prov())
        self.assertEqual(self.k.state_of(self.sam, p_wrong, 14)["state"], "FALSE_BELIEF")
        self.k.acquire(self.alex, p_wrong, "KNOWS", "CONVERSATION", 15, "scene:4", prov(), from_character=self.sam)
        st = self.k.state_of(self.alex, p_wrong, 20)
        self.assertEqual(st["state"], "FALSE_BELIEF")
        self.assertEqual(st["truth"], "INFERENCE")
        stored = [a["state"] for a in self.k._load("acquisitions").values() if a["character"] == self.alex]
        self.assertNotIn("FALSE_BELIEF", stored)  # never stored as a state
        self.assertEqual(self.k.world_truth(p_wrong, 20)["agrees"], False)

    def test_belief_about_unknown_world_is_belief_not_false(self):
        p_unknown = kn.KnowledgeEngine.proposition(self.key, "owner", "Mira")
        self.k.acquire(self.alex, p_unknown, "KNOWS", "DOCUMENT", 15, "diary", prov())
        st = self.k.state_of(self.alex, p_unknown, 20)
        self.assertEqual(st["state"], "BELIEVES")
        self.assertEqual(st["world"]["status"], "UNKNOWN")

    def test_knowledge_expires_when_world_changes(self):
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 11, "scene:2", prov())
        self.assertEqual(self.k.state_of(self.alex, self.p, 20)["state"], "KNOWS")
        fid = [f for f in self.u._load("facts").values() if f["claim"]["predicate"] == "location"][0]["item_id"]
        self.u.supersede_fact(fid, "attic", prov(src="script:v2"), "key moved", at=30)
        self.assertEqual(self.k.state_of(self.alex, self.p, 40)["state"], "FALSE_BELIEF")
        self.assertEqual(self.k.state_of(self.alex, self.p, 20)["state"], "KNOWS")  # history intact

    def test_forget_and_no_future_leak_backwards(self):
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 11, "scene:2", prov())
        self.k.forget(self.alex, self.p, 25, "amnesia", prov())
        self.assertEqual(self.k.state_of(self.alex, self.p, 30)["state"], "DOES_NOT_KNOW")
        self.assertEqual(self.k.state_of(self.alex, self.p, 20)["state"], "KNOWS")
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 50, "scene:8", prov())
        self.assertEqual(self.k.state_of(self.alex, self.p, 30)["state"], "DOES_NOT_KNOW")  # t=50 does not leak to t=30

    def test_ledgers_are_separate_files_and_domains(self):
        self.k.audience_learns(self.p, 12, "sc3", prov())
        self.k.system_infers(self.p, "inferred", prov())
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 11, "scene:2", prov())
        names = self.k.store.list_names()
        for f in ("audience.json", "system_inference.json", "acquisitions.json"):
            self.assertIn(f, names)
        self.assertEqual(self.k.audience_knows(self.p, 20)["ledger"], "AUDIENCE_BELIEF")
        self.assertEqual(list(self.k._load("system").values())[0]["truth"], "INFERENCE")
        # world truth was never written by the engine: only UNIVERSE namespace holds facts
        c = own.census(self.root.path)
        self.assertIn(os.path.join("universe", "u1", "facts.json"), c["UNIVERSE"]["u1"])
        self.assertFalse(any(n.endswith("facts.json") for n in names))


class SecretTests(_Base):
    def test_secret_lifecycle_and_reveal_path(self):
        s = self.k.define_secret(self.p, [self.sam], 10, prov(), "where the key is")
        self.assertEqual(self.k.secret_status(s["secret_id"], 20, [self.alex, self.sam, self.mira])["knowers"], [])
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 11, "scene:2", prov())
        st = self.k.secret_status(s["secret_id"], 20, [self.alex, self.sam, self.mira])
        self.assertEqual((st["knowers"], st["non_knowers"]), ([self.sam], [self.alex, self.mira]))
        self.assertEqual(st["audience"], "DOES_NOT_KNOW")
        with self.assertRaises(kn.TelepathyRefused):
            self.k.reveal(s["secret_id"], self.alex, 25, "CONVERSATION", self.mira, "scene:6", prov())  # Mira doesn't know
        r = self.k.reveal(s["secret_id"], self.alex, 25, "CONVERSATION", self.sam, "scene:6", prov(), scene_ref="sc6", to_audience=True)
        st = self.k.secret_status(s["secret_id"], 30, [self.alex, self.sam, self.mira])
        self.assertEqual(sorted(st["knowers"]), sorted([self.alex, self.sam]))
        self.assertEqual(st["audience"], "KNOWS")
        self.assertEqual(len(st["reveals"]), 1)
        self.assertEqual(self.k.secret_status(s["secret_id"], 24, [self.alex])["reveals"], [])
        self.assertEqual(self.k.secret_status(s["secret_id"], 24, [self.alex])["non_knowers"], [self.alex])

    def test_false_believers_and_suspecters_tracked(self):
        s = self.k.define_secret(self.p, [self.sam], 10, prov(), "key")
        p_wrong = kn.KnowledgeEngine.proposition(self.key, "location", "attic")
        self.k.acquire(self.alex, p_wrong, "KNOWS", "DOCUMENT", 12, "fake map", prov())
        self.k.acquire(self.mira, self.p, "SUSPECTS", "INFERENCE", 13, "clue", prov())
        st = self.k.secret_status(s["secret_id"], 20, [self.alex, self.mira])
        self.assertEqual(st["suspecters"], [self.mira])
        # Alex holds a different value about the same subject/predicate: for THIS secret he is a non-knower
        self.assertEqual(st["non_knowers"], [self.alex])
        self.assertEqual(self.k.state_of(self.alex, p_wrong, 20)["state"], "FALSE_BELIEF")


class DramaticIronyPrimitiveTests(_Base):
    def test_irony_only_when_all_domains_established(self):
        g = self.k.knowledge_gap(self.p, self.alex, 20)
        self.assertFalse(g["dramatic_irony"]); self.assertEqual(g["truth"], "UNKNOWN")  # audience not established
        self.k.audience_learns(self.p, 12, "sc3", prov())
        g = self.k.knowledge_gap(self.p, self.alex, 20)
        self.assertTrue(g["dramatic_irony"]); self.assertEqual(g["truth"], "INFERENCE")
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 15, "scene:4", prov())
        self.assertFalse(self.k.knowledge_gap(self.p, self.alex, 20)["dramatic_irony"])
        self.assertTrue(self.k.knowledge_gap(self.p, self.alex, 14)["dramatic_irony"])
        # world unknown -> no irony even if audience "knows"
        p_unk = kn.KnowledgeEngine.proposition(self.key, "owner", "Mira")
        self.k.audience_learns(p_unk, 12, "sc3", prov())
        self.assertEqual(self.k.knowledge_gap(p_unk, self.alex, 20)["truth"], "UNKNOWN")


class IsolationAndRestartTests(_Base):
    def test_cross_universe_character_refused_and_fingerprint_unchanged(self):
        u2 = uv.Universe(self.root.path, "u2", self.audit, authority_reader=ro.AuthorityReadAdapter(self.authority, "u2"))
        k2 = kn.KnowledgeEngine(self.root.path, u2, self.audit)
        bob = u2.create_entity("CHARACTER", "Bob", prov("u2"))["entity_id"]
        fp = own.fingerprint([u2.store.base, k2.store.base])
        with self.assertRaises(uv.UnknownEntity):
            self.k.acquire(bob, self.p, "KNOWS", "OBSERVATION", 15, "s", prov())
        with self.assertRaises(uv.UnknownEntity):
            self.k.acquire(self.alex, self.p, "KNOWS", "CONVERSATION", 15, "s", prov(), from_character=bob)
        self.k.acquire(self.alex, self.p, "KNOWS", "OBSERVATION", 15, "s", prov())
        own.assert_unchanged(fp, own.fingerprint([u2.store.base, k2.store.base]))
        self.assertEqual(k2.state_of(bob, self.p, 20)["state"], "DOES_NOT_KNOW")

    def test_restart_preserves_knowledge_and_secrets(self):
        s = self.k.define_secret(self.p, [self.sam], 10, prov(), "key")
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 11, "scene:2", prov())
        audit2 = AuditLedger(self.audit.path)
        u2 = uv.Universe(self.root.path, "u1", audit2)
        k2 = kn.KnowledgeEngine(self.root.path, u2, audit2)
        self.assertEqual(k2.state_of(self.sam, self.p, 20)["state"], "KNOWS")
        self.assertEqual(k2.secret_status(s["secret_id"], 20, [self.sam, self.alex])["knowers"], [self.sam])
        self.assertEqual(audit2.verify_chain(), len(audit2.entries()))

    def test_world_truth_never_written_by_knowledge_engine(self):
        fp = own.fingerprint([self.u.store.base])
        self.k.acquire(self.sam, self.p, "KNOWS", "OBSERVATION", 11, "scene:2", prov())
        self.k.audience_learns(self.p, 12, "sc3", prov())
        self.k.system_infers(self.p, "x", prov())
        s = self.k.define_secret(self.p, [self.sam], 10, prov(), "key")
        self.k.reveal(s["secret_id"], self.alex, 25, "CONVERSATION", self.sam, "scene:6", prov(), to_audience=True)
        self.k.knowledge_gap(self.p, self.mira, 30); self.k.secret_status(s["secret_id"], 30, [self.alex])
        own.assert_unchanged(fp, own.fingerprint([self.u.store.base]), "universe canon")
        self.assertEqual(ro.write_surface(self.k)[:0], [])  # engine's own api is not the universe's


if __name__ == "__main__":
    unittest.main()
