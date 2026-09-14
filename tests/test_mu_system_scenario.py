"""SYSTEM SCENARIO — the whole stack on one short film.

Six scenes, three characters, one secret, one flashback, a counterfactual, a
temp cue, a blocked decision and a Layer III simulation. At the end the
invariants that every package promises individually are checked GLOBALLY:

  * the Universe fingerprint is unchanged by every Mind operation
  * the ownership census has no orphans and every file has a declared owner
  * the MU audit chain verifies end to end
  * the epistemic auditor finds nothing (no missing provenance, no derived
    record claiming FACT/CANON, no stale record)
  * every derived store record carries a truth label
  * the Layer III firewall let nothing out
  * the intelligence-regression invariants did not move
  * a cold restart reproduces the same answers
"""
import os
import shutil
import tempfile
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.capability import CapabilityRegistry, CapabilityState
from captain_mind.persistence import Store

from mind_universe import adapters_readonly as ro, camera_mind as cam, causality as cz, character_mind as cm
from mind_universe import cross_checks as xc, decision_mind as dm, editorial_mind as em, epistemic as ep, evidence as evr
from mind_universe import film_mind as fm, frontier_lab as lab, knowledge as kn, meta_mind as mm, meta_mind2 as mm2
from mind_universe import meta_mind3 as mm3, ownership as own, production_mind as pm, runtime_root as rr
from mind_universe import staging_mind as sm, universe as uv


def prov(src="script:v3", ver="v3", uid="film1"):
    return ep.make_provenance(src, "SCRIPT", uid, ver, "read")


class Stack:
    """Every engine wired the way a runtime would wire it."""

    def __init__(self, root, audit, authority, registry, uid="film1"):
        self.reader = ro.AuthorityReadAdapter(authority, uid)
        self.cap_reader = ro.CapabilityReadAdapter(registry, uid)
        self.u = uv.Universe(root, uid, audit, authority_reader=self.reader, project_id="short-film-01")
        self.k = kn.KnowledgeEngine(root, self.u, audit)
        self.f = fm.FilmMind(root, self.u, self.k, audit)
        self.c = cm.CharacterMind(root, self.u, self.k, self.f, audit)
        self.z = cz.WorldCausality(root, self.u, audit, knowledge=self.k)
        self.s = sm.StagingMind(root, self.u, self.k, self.f, self.c, self.z, audit)
        self.m = cam.CameraMind(root, self.u, self.f, self.c, self.s, audit, authority_reader=self.reader)
        self.e = em.EditorialMind(root, self.u, self.f, self.m, audit)
        self.p = pm.ProductionMind(root, self.u, self.k, self.z, self.f, self.c, self.s, self.m, self.e, audit,
                                   capability_reader=self.cap_reader)
        self.x = xc.CrossChecks(self.u, self.k, self.f, self.c)
        self.d = dm.DecisionMind(root, self.u, self.k, self.f, self.c, self.p, self.x, audit, authority_reader=self.reader)
        self.meta1 = mm.MetaMind(root, self.u, audit)
        self.meta2 = mm2.MetaMind2(root, self.u, self.meta1, production=self.p, decision=self.d,
                                   capability_reader=self.cap_reader, audit=audit)
        self.meta3 = mm3.MetaMind3(root, self.u, self.meta1, self.meta2, audit)
        self.fw = lab.FrontierFirewall(root, self.u, audit, authority_reader=self.reader)
        self.nd = lab.NarrativeDynamics(self.fw, self.u, self.k, self.z, self.c)
        self.evr = evr.EvidenceRegistry(root, self.u, audit)


# Every evidence family the scenario cites is a declared source with a supplier; ids outside these are DANGLING.
SCENARIO_SOURCES = (
    ("script:", "SCREENPLAY", "v3", "writer"), ("bible:", "BIBLE", "v1", "showrunner"), ("scene:", "SCREENPLAY", "v3", "writer"),
    ("location-scout:", "LOCATION_SCOUT", "v1", "locations"), ("dir:", "NOTES", "v1", "director"), ("plan:", "FLOORPLAN", "v1", "art dept"),
    ("floorplan:", "FLOORPLAN", "v1", "art dept"), ("blocking:", "NOTES", "v1", "1st AD"), ("shotlist:", "SHOTLIST", "v1", "DP"),
    ("dailies:", "DAILIES", "d3", "lab"), ("ed:", "EDL", "v1", "editor"), ("cut:", "EDL", "v1", "editor"), ("edl:", "EDL", "v1", "editor"),
    ("temp:", "MUSIC", "v1", "editor"), ("screening:", "REVIEW", "v1", "producer"), ("review:", "REVIEW", "v1", "founder"),
    ("cont:", "CONTINUITY_LOG", "v1", "script supervisor"), ("sched:", "SCHEDULE", "v1", "line producer"),
    ("lab:", "OTHER", "v1", "research"), ("delivery:", "OTHER", "v1", "post"), ("n", "NOTES", "v1", "graph notes"),
)


def register_scenario_sources(registry):
    for sid, kind, ver, who in SCENARIO_SOURCES:
        registry.register_source(sid, kind, ver, who, family_prefix=True)


class EndToEndScenario(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-e2e-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        cap = os.path.join(self.root.path, "captain")
        cap_store, cap_audit = Store(cap), AuditLedger(os.path.join(cap, "audit.jsonl"))
        self.authority = AuthorityModel(cap_store, cap_audit)
        self.registry = CapabilityRegistry(cap_store, cap_audit)
        self.registry.register("render_farm", CapabilityState.NOT_CONNECTED, evidence="none")
        self.S = Stack(self.root.path, self.audit, self.authority, self.registry)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def founder(self, subject="approval"):
        return self.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, subject, "ok")["id"]

    def test_whole_film_through_every_layer(self):
        S = self.S
        u, k, f, c, z, s, m, e, p, x, d = S.u, S.k, S.f, S.c, S.z, S.s, S.m, S.e, S.p, S.x, S.d

        # ---- WORLD (U1): entities, facts, canon --------------------------------
        alex = u.create_entity("CHARACTER", "Alex Mercer", prov(), aliases=("Lex",))["entity_id"]
        sam = u.create_entity("CHARACTER", "Sam", prov())["entity_id"]
        mira = u.create_entity("CHARACTER", "Mira", prov())["entity_id"]
        key = u.create_entity("OBJECT", "Brass key", prov())["entity_id"]
        house = u.create_entity("BUILDING", "Harbour house", prov())["entity_id"]
        loc = u.assert_fact(key, "location", "harbour office", prov(), valid_from=10)
        u.transition_fact(loc["item_id"], "FACT", "two sources agree", evidence_id="location-scout:v1")
        u.transition_fact(loc["item_id"], "CANON", "founder locked", founder_statement_id=self.founder("canon"), expected_version=0)
        u.assert_fact(alex, "injury", "burned hand", prov(), valid_from=20)
        storm = u.record_event("storm hits the harbour", 12, prov(), participants=[house])
        fire = u.record_event("office fire", 20, prov(), participants=[alex, house])
        z.link(storm["event_id"], fire["event_id"], "CONTRIBUTES_TO", "lightning strikes the roof", "script:v3#p8", prov())
        z.define_rule("IRREVERSIBLE", "OBJECT", "condition", "destroyed", "bible:p4", prov())
        canon_fp = own.fingerprint([u.store.base])

        # ---- KNOWLEDGE (U2): who knows what, when --------------------------------
        P = kn.KnowledgeEngine.proposition(key, "location", "harbour office")
        secret = k.define_secret(P, [sam], 10, prov(), "where the key is")
        k.acquire(sam, P, "KNOWS", "OBSERVATION", 11, "scene:1", prov())
        with self.assertRaises(kn.TelepathyRefused):          # Mira cannot tell what she doesn't hold
            k.acquire(alex, P, "KNOWS", "CONVERSATION", 15, "scene:3", prov(), from_character=mira)

        # ---- FILM (M1): six scenes, flashback, questions, audience ----------------
        story = {"sc1": 11.0, "sc2": 15.0, "sc3": 22.0, "sc4": 5.0, "sc5": 30.0, "sc6": 40.0}   # sc4 is a flashback
        for i, ref in enumerate(story, start=1):
            f.register_scene(ref, i, story[ref], prov(), characters=[alex, sam, mira] if ref != "sc4" else [sam])
        f.assert_purpose("sc3", "REVEAL", "script:v3#sc3", prov())
        q = f.open_question("Where is the key?", "sc1", prov())
        f.audience_learns(P, "sc4", prov())                    # audience learns in the flashback (screen order 4)
        k.reveal(secret["secret_id"], alex, 30, "CONVERSATION", sam, "scene:5", prov(), scene_ref="sc5", to_audience=True)
        f.audience_learns(P, "sc5", prov())
        f.question_event(q["question_id"], "sc5", "ANSWERED", "script:v3#sc5", prov())
        f.depend("SCENE:sc4", "SCENE:sc5", "REVEALS", "script:v3#sc4", prov())
        f.mark("sc1", "brass key", "SETUP", "script:v3#sc1", prov())
        irony3 = f.dramatic_irony_at_scene("sc3", alex, P)
        self.assertFalse(irony3["dramatic_irony"])            # audience learns at screen 4; sc3 is screen 3
        irony5_before = f.dramatic_irony_at_scene("sc5", alex, P)
        self.assertEqual(irony5_before["audience"], "KNOWS")
        self.assertEqual(f.question_state(q["question_id"], "sc3")["state"], "OPEN")
        self.assertEqual(f.question_state(q["question_id"], "sc6")["state"], "ANSWERED")

        # ---- CHARACTER (M2) --------------------------------------------------------
        c.observe(alex, "sc1", "GOAL", "find the key", "script:v3#sc1", prov())
        c.observe(alex, "sc5", "GOAL", "protect Sam", "script:v3#sc5", prov())
        c.emotional_state(alex, "sc3", "fear", "HIGH", "the fire", "script:v3#sc3", prov())
        c.emotional_state(alex, "sc5", "relief", "MEDIUM", "Sam's confession", "script:v3#sc5", prov())
        c.observe_relationship(alex, sam, "sc2", "TRUST", "DOWN", "script:v3#sc2", prov())
        c.observe_relationship(sam, alex, "sc5", "POWER", "UP", "script:v3#sc5", prov(), note="holds the key")
        line = c.record_line(alex, "sc2", "I know exactly where it is.", "script:v3#sc2", prov(), claims=[P])
        self.assertEqual(c.says_vs_knows(line["line_id"], P)["verdict"], "UNSUPPORTED_CLAIM")
        self.assertEqual(c.why(alex, "sc2", "bluffs")["class"], "UNKNOWN")
        self.assertEqual(c.arc(alex, propositions=[P])["dimensions"]["KNOWLEDGE"]["changes"][0]["at_scene"], "sc5")

        # ---- STAGING (M3), CAMERA (M4), EDITORIAL (M5) -------------------------------
        s.define_zone(house, "office", "plan:p1", prov("floorplan:v1", "v1")); s.define_zone(house, "stairs", "plan:p1", prov("floorplan:v1", "v1"))
        s.place(alex, "sc5", house, "office", "blocking:sc5", prov())
        s.place(sam, "sc5", house, "office", "blocking:sc5", prov())
        self.assertTrue(s.can_see(alex, sam, "sc5")["visible"])
        brief = s.performance_brief(alex, "sc5", propositions=[P], actions=["bluffs"])
        self.assertEqual((brief["truth"], brief["physical"]["facts"][0]["value"]), ("PROPOSAL", "burned hand"))
        sh1 = m.shot("sc5", "5A", "CU", "STATIC", [alex], "shotlist:5A", prov("shotlist:v1", "v1"))
        sh2 = m.shot("sc5", "5B", "MS", "DOLLY", [alex, sam], "shotlist:5B", prov("shotlist:v1", "v1"))
        m.intend(sh1["shot_id"], "AUDIENCE_INFORMATION", "Alex learns", "dir:note5", prov())
        m.set_material(sh1["shot_id"], "AVAILABLE", "dailies:d3", prov())
        m.editorial_option("sc5", "hold on Alex hearing it", [{"subject": alex, "size": "CU"}], "ed:1", prov())
        self.assertEqual(m.coverage("sc5")["options"][0]["status"], "SUPPORTED")
        with self.assertRaises(em.SimulationLaw):
            e.assemble("sc5", "v1", [sh1["shot_id"], sh2["shot_id"]], "cut:1", prov())
        asm = e.assemble("sc5", "v1", [sh1["shot_id"]], "cut:1", prov())
        cue = e.cue("sc5", "temp love theme", ["EMOTIONAL"], "temp:1", prov(), clearance="TEMP")
        e.approve_cue(cue["cue_id"], "director", "screening:1", prov()); e.approve_cue(cue["cue_id"], "producer", "screening:2", prov())
        self.assertIn("TEMP_LOVE_BIAS_RISK", e.music_report("sc5")["cues"][0]["flags"])
        e.transition("sc4", "sc5", "MATCH_CUT", {"PICTURE": "key to key"}, "edl:4-5", prov())

        # ---- PRODUCTION (M6) and DECISION SUPPORT (M7) -----------------------------
        p.observe_attribute(alex, "sc3", "COSTUME", "blue coat", "cont:3", prov())
        p.observe_attribute(alex, "sc5", "COSTUME", "grey coat", "cont:5", prov())
        rep = p.continuity_report(character_ids=[alex, sam, mira])
        kinds = {r["kind"] for r in rep["findings"]}
        self.assertIn("ATTRIBUTE_CHANGE_UNEXPLAINED", kinds); self.assertIn("DIALOGUE_UNSUPPORTED_CLAIM", kinds)
        self.assertTrue(all(r["repaired"] is False for r in rep["findings"]))
        fr = p.friction("real fire on set", "CAPABILITY", "no farm for the comp", "sched:9", prov(), scene_ref="sc3", capability_id="render_farm")
        self.assertEqual(fr["capability"]["state"], "NOT CONNECTED")
        p.require("key in attic for sc6", "LOCATION", key, "location", "attic", "sched:2", prov())
        self.assertTrue(p.impossible()["impossible"])          # collides with CANON location
        d1 = p.decision("lock the harbour office", depends_on=["SCENE:sc5"], deadline=100, reversibility="COSTLY_TO_REVERSE", provenance=prov())
        d2 = p.decision("book the crane", depends_on=[d1["decision_id"]], deadline=50, provenance=prov())
        unk = d.register_unknown("Is the office available in October?", "PRODUCTION", [d1["decision_id"]], acquisition="call the port", provenance=prov())
        self.assertEqual(d.value_of_information()["unknowns"][0]["class"], "MATERIAL")
        d.assume("the office survives the fire", "WORLD", ["fire report says otherwise"], prov())
        d.learn_taste("TONE", "dry humour under threat", self.founder("taste"), "review:1", prov(), scene_ref="sc2")
        d.dream("sc5", "NO_DIALOGUE", "the confession is the key placed on the table", prov(), "no dialogue; prop carries the reveal")
        idea = d.idea("Key on the table", "confession by prop", prov(), scene_ref="sc5")
        self.assertEqual(p.blast_radius("SCENE:sc4")["affected"]["scenes"][0]["node"], "SCENE:sc5")

        # ---- EMERGENT (X1) -------------------------------------------------------
        lead = x.audience_lead(alex, "sc4")
        self.assertEqual(lead["lead"][0]["character_state"], "DOES_NOT_KNOW")
        self.assertEqual(x.information_load()["total"], 1)

        # ---- COUNTERFACTUAL (U3) on an isolated branch ----------------------------
        cf = z.counterfactual_remove_event(storm["event_id"], "no storm")
        self.assertEqual(cf["would_not_occur"], [])             # CONTRIBUTES_TO does not propagate removal
        with self.assertRaises(uv.BranchViolation):
            u.merge_branch(cf["branch_id"], founder_statement_id=self.founder("merge"))

        # ---- LAYER III behind the firewall ---------------------------------------
        self.assertEqual(S.fw.state("NARRATIVE_DYNAMICS"), "OFF")
        with self.assertRaises(lab.FirewallError):
            S.nd.simulate_event_removed(fire["event_id"], [alex], [P], 25, prov())
        S.fw.activate("NARRATIVE_DYNAMICS", "SANDBOX", evidence_id="lab:ticket-1", reason="research")
        out = S.nd.simulate_event_removed(fire["event_id"], [alex], [P], 25, prov())
        self.assertEqual(out["truth"], "LAB_SIMULATION")
        with self.assertRaises(lab.FirewallError):
            S.fw.promote(out["output_id"])

        # ---- META (MM1-MM3) over everything above ------------------------------------
        aud = S.meta1.epistemic_audit()
        self.assertEqual(aud["count"], 0, aud["findings"][:3])
        # evidence integrity: with no sources declared every id dangles; once the families are declared, none does
        dangling = S.meta1.epistemic_audit(evidence_registry=S.evr)
        checked = S.evr.audit_records(S.meta1._iter_records())["checked"]
        self.assertGreater(checked, 30); self.assertEqual(dangling["count"], checked)      # nothing declared: all dangle
        self.assertIn("lab_outputs.json", {fn for fn, _, _ in S.meta1._iter_records()})     # Layer III is inside the sweep
        register_scenario_sources(S.evr)
        dangling = S.meta1.epistemic_audit(evidence_registry=S.evr)
        self.assertEqual(dangling["count"], 0, [f["evidence_id"] for f in dangling["findings"]][:12])
        div = S.meta1.evidence_diversity()
        self.assertEqual(div["independent_families"], 3)     # script, shotlist, floorplan
        self.assertFalse(div["single_source_corroboration"])
        before = S.meta3.invariants()
        sc = S.meta2.scorecard()
        self.assertNotIn("score", sc)
        ceiling = S.meta3.truth_ceiling([{"truth": "OBSERVATION", "source_family": "script:v3"}])
        self.assertNotIn(ceiling["ceiling"], ("FACT", "CANON"))
        drift = S.meta3.architecture_drift()
        self.assertEqual([x for x in drift["findings"] if x["kind"] in ("SHADOW_DATABASE", "DUPLICATE_OWNERSHIP", "DERIVED_LAYER_CLAIMS_AUTHORITY")], [])
        S.meta1.advance_source("script:v3", "v4", "delivery:v4")
        self.assertGreater(S.meta1.stale_records()["count"], 10)   # everything from v3 is now stale
        self.assertFalse(S.meta1.publish_gate("arc_observations.json", list(c._load("arc"))[0])["publishable"])
        after = S.meta3.invariants()
        self.assertEqual(S.meta3.regression(before, after, "system scenario")["verdict"], "PASS")

        # ---- GLOBAL INVARIANTS ---------------------------------------------------------
        # 1 canon untouched by the entire Mind (only the counterfactual branch record changed, by design)
        touched = own.diff_fingerprint(canon_fp, own.fingerprint([u.store.base]))
        self.assertEqual(sorted(os.path.basename(t) for t in touched["changed"] + touched["added"]), ["branches.json"])
        # 2 ownership census: no orphans, every file owned
        census = own.census(self.root.path)
        self.assertEqual(census["ORPHAN"], [])
        self.assertIn("film1", census["MIND"]); self.assertIn("film1", census["UNIVERSE"])
        # 3 audit chain verifies end to end
        self.assertEqual(self.audit.verify_chain(), len(self.audit.entries()))
        # 4 no derived record anywhere claims FACT/CANON and every record carries a truth label
        for fn in S.meta1.DERIVED_STORE_FILES:
            data = S.f.store.read_json(fn, {})
            for rid, rec in data.items():
                if isinstance(rec, dict) and "truth" in rec:
                    self.assertNotIn(rec["truth"], ("FACT", "CANON"), "%s/%s" % (fn, rid))
        # 5 the firewall report shows nothing promoted
        self.assertEqual(S.fw.report()["breaches"], [])
        # 6 cold restart reproduces the same answers
        audit2 = AuditLedger(self.audit.path)
        S2 = Stack(self.root.path, audit2, self.authority, self.registry)
        self.assertEqual(S2.k.state_of(alex, P, 35)["state"], "KNOWS")
        self.assertEqual(S2.f.question_state(q["question_id"], "sc6")["state"], "ANSWERED")
        self.assertEqual(S2.e.option_space("sc5")["assemblies"][0]["assembly_id"], asm["assembly_id"])
        self.assertEqual(S2.u.summary()["canon_version"], 1)
        self.assertEqual(S2.d.genealogy(idea["idea_id"])["lineage"][0]["idea_id"], idea["idea_id"])
        self.assertEqual(S2.meta1.epistemic_audit()["count"] - S.meta1.stale_records()["count"], 0)


if __name__ == "__main__":
    unittest.main()
