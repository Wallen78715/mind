"""FINAL CLOSURE §012 — known limitations must remain visible, pinned as contracts (CHARACTERISED), so the Brain
Passport can cite machine evidence for each. If a pin fires, the behaviour changed: make that a recorded act."""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from mind_universe import epistemic as ep, knowledge as kn, runtime_root as rr, universe as uv
from mind_universe.platform import MindPlatform


class LimitationPins(unittest.TestCase):
    def test_conflicting_belief_about_a_true_proposition_reads_does_not_know_CHARACTERISED(self):
        # Truthful but less specific: Alex believes the key is in the cellar (world: harbour). Asked about the TRUE
        # proposition, Alex 'DOES_NOT_KNOW' it — correct, but the conflicting belief is not named on that query.
        tmp = tempfile.mkdtemp(prefix="fc1-pin-")
        try:
            root = rr.IsolatedRuntimeRoot(os.path.join(tmp, "runtime"))
            audit = AuditLedger(os.path.join(root.subdir("_audit"), "audit.jsonl"))
            u = uv.Universe(root.path, "u1", audit)
            k = kn.KnowledgeEngine(root.path, u, audit)
            prov = ep.make_provenance("script:v1", "SCRIPT", "u1", "v1", "read")
            alex = u.create_entity("CHARACTER", "Alex", prov)["entity_id"]
            key = u.create_entity("OBJECT", "Key", prov)["entity_id"]
            u.assert_fact(key, "location", "harbour", prov, valid_from=10)
            k.acquire(alex, kn.KnowledgeEngine.proposition(key, "location", "cellar"), "BELIEVES", "OBSERVATION", 12, "s", prov)
            self.assertEqual(k.state_of(alex, kn.KnowledgeEngine.proposition(key, "location", "harbour"), 14)["state"], "DOES_NOT_KNOW")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_ingest_extracts_no_causal_links_or_events_CHARACTERISED(self):
        # Causality is operator-entered: prose that states a cause is not turned into a causal link or an event.
        tmp = tempfile.mkdtemp(prefix="fc1-pin-")
        try:
            P = MindPlatform(os.path.join(tmp, "rt"), "u1")
            P.ingest("EXT. BRIDGE - NIGHT\n\nBecause the storm hits, the bridge collapses.\n\nNIA\nIt fell because of the storm.\n",
                     fmt="fountain", name="t.fountain")
            self.assertEqual(P.causality._load("links"), {})
            self.assertEqual(P.universe._load("events"), {})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
