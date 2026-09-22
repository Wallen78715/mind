"""MU-WORKSTATION-01 demo project (§080). NOT Founder canon, NOT commercial content — a synthetic fixture
built to showcase character knowledge, audience asymmetry, continuity, and causality through the workstation.
Uses the same real engine calls MU-REHEARSAL-02 already proved correct; no new reasoning logic here (§004)."""
from mind_universe.epistemic import make_provenance
from mind_universe.platform import MindPlatform

DEMO_SCRIPT = """Title: THE LETTER (WORKSTATION DEMO — SYNTHETIC FIXTURE, NOT FOUNDER CANON)

INT. STUDY - NIGHT

ALEX finds an old letter tucked behind a portrait.

ALEX
The boathouse. It was the boathouse all along.

INT. KITCHEN - CONTINUOUS

SAM
Still no sign of that letter?

INT. STUDY - LATER

ALEX
Sam. I need to tell you something about the money.

SAM
What is it?
"""


def build_demo_project(registry):
    rec = registry.create("The Letter (Demo)", "the-letter-demo.fountain", "fountain")
    P = MindPlatform(rec["runtime_root"], rec["project_id"])
    report = P.ingest(DEMO_SCRIPT, name="the-letter-demo.fountain")
    # FINAL CLOSURE (found by looking at the beauty render): the demo path discarded the ingest report, so the project page
    # told a demo project its observations were missing because it was 'imported before they were kept' — a false
    # reason. Record them exactly as the import routes do, through the same helper (lazy import: app imports this module).
    from mind_workstation.app import _ingest_observations
    registry.record_ingest_observations(rec["project_id"], _ingest_observations(report))
    scenes = P.report("scenes")["scenes"]
    s1, s2, s3 = [s["scene_ref"] for s in scenes]
    alex = P.universe.resolve_name("ALEX")["candidates"][0]
    sam = P.universe.resolve_name("SAM")["candidates"][0]

    P.register_source("demo:", "NOTES", "1", "workstation-demo", family_prefix=True)
    pv = make_provenance("demo:letter", "NOTES", rec["project_id"], "1", "workstation demo fixture", source_family="demo:")
    P.anchor(s1, 1.0, "demo:letter"); P.anchor(s2, 1.0, "demo:letter", reason="concurrent, elsewhere in the house")
    P.anchor(s3, 3.0, "demo:letter")

    # world fact + ALEX's real knowledge (character knowledge / belief)
    prop = P.knowledge.proposition(alex, "MONEY_LOCATION", "BOATHOUSE")
    P.universe.assert_fact(alex, "MONEY_LOCATION", "BOATHOUSE", pv, valid_from=1.0)
    P.knowledge.acquire(alex, prop, "KNOWS", "OBSERVATION", 1.0, "demo:letter#s1", pv)
    P.knowledge.audience_learns(prop, 1.0, s1, pv)   # audience learns it too (knowledge ledger, story-time based)
    P.film.audience_learns(prop, s1, pv)             # and the screen-order ledger the Audience surface reads (§36: two ledgers)
    sec = P.knowledge.define_secret(prop, [alex], 1.0, pv, "money location")

    # SAM's separate, old wrong belief (a different value for a different predicate — genuinely distinct)
    wrong = P.knowledge.proposition(alex, "MONEY_LOCATION_RUMOUR", "HOUSE_SAFE")
    P.knowledge.acquire(sam, wrong, "BELIEVES", "DOCUMENT", 0.5, "demo:old-inventory", pv)

    # the legitimate reveal, strictly after Alex's own acquisition (respects the NO-TELEPATHY boundary)
    P.knowledge.reveal(sec["secret_id"], sam, 3.0, "CONVERSATION", alex, "demo:letter#s3", pv, scene_ref=s3)
    P.character.record_line(alex, s3, "Sam. I need to tell you something about the money.", "demo:letter#s3:l1", pv)

    # continuity: the letter itself, tracked as an object moving through the story
    letter = P.universe.create_entity("OBJECT", "The Letter", pv)["entity_id"]
    P.production.observe_attribute(letter, s1, "LOCATION", "BEHIND_PORTRAIT", "demo:letter#o1", pv)
    P.production.observe_attribute(letter, s3, "LOCATION", "ALEX_POCKET", "demo:letter#o2", pv)

    # causality: finding the letter is what leads Alex to tell Sam (a real, evidenced link)
    found = P.universe.record_event("Alex finds the letter", 1.0, pv, participants=[alex, letter])
    tells = P.universe.record_event("Alex tells Sam about the money", 3.0, pv, participants=[alex, sam])
    P.causality.link(found["event_id"], tells["event_id"], "CAUSES", "finding the letter is what makes Alex decide to tell Sam",
                     "demo:letter#mechanism", pv)
    # a second downstream step, so a what-if that removes the finding shows a real chain of consequences
    reconcile = P.universe.record_event("Alex and Sam reconcile", 4.0, pv, participants=[alex, sam])
    P.causality.link(tells["event_id"], reconcile["event_id"], "CAUSES", "the truth is what lets them reconcile",
                     "demo:letter#mechanism2", pv)
    # an ENABLES link too, so the Story surface shows more than one kind of causal relationship
    search = P.universe.record_event("Sam searches the house", 2.0, pv, participants=[sam])
    P.causality.link(found["event_id"], search["event_id"], "ENABLES", "the letter is what gives Sam a place to look",
                     "demo:letter#mechanism3", pv)

    # --- staging + camera for the Director Desk (§29/§30): scene 1 is shot three ways, in one room ---
    study = P.universe.create_entity("LOCATION", "The Study", pv)["entity_id"]
    P.staging.define_zone(study, "desk", "demo:letter#z1", pv)
    P.staging.place(alex, s1, study, "desk", "demo:letter#p1", pv)          # Alex at the desk in S1
    master = P.camera.shot(s1, "1A", "WS", "STATIC", [alex], "demo:letter#sh1", pv, material="AVAILABLE")
    cu = P.camera.shot(s1, "1B", "CU", "STATIC", [alex], "demo:letter#sh2", pv, material="AVAILABLE")
    insert = P.camera.shot(s1, "1C", "INSERT", "STATIC", [letter], "demo:letter#sh3", pv, material="AVAILABLE")
    P.film.assert_purpose(s1, "REVEAL", "demo:letter#purpose", pv)
    P.camera.intend(master["shot_id"], "SCENE_PURPOSE", "REVEAL", "demo:letter#i1", pv)
    P.camera.intend(cu["shot_id"], "EMOTIONAL_RELATION", alex, "demo:letter#i2", pv)
    P.camera.intend(insert["shot_id"], "AUDIENCE_INFORMATION", "the letter's contents", "demo:letter#i3", pv)
    # a declared editorial option that IS covered, and one that needs an unshot medium of Sam
    P.camera.editorial_option(s1, "reveal on the master then punch to the insert",
                              [{"size": "WS"}, {"size": "INSERT"}], "demo:letter#op1", pv)
    P.camera.editorial_option(s1, "cut to Sam's reaction",
                              [{"subject": sam, "size": "MCU"}], "demo:letter#op2", pv)

    # --- editorial rhythm + sound for the Edit Room (§31) and Sound Desk (§32) ---
    # transitions between consecutive scenes (screen order S1->S2->S3)
    P.editorial.transition(s1, s2, "CUT", {"IDEA": "from Alex's discovery to Sam's ignorance", "SOUND": "hard cut, kitchen clatter"},
                           "demo:letter#t1", pv)
    P.editorial.transition(s2, s3, "DISSOLVE", {"TIME": "a few hours pass", "EMOTION": "unease settles"},
                           "demo:letter#t2", pv)
    # sound: a phone rings off-screen in S1 and is later linked to story function; silence in S3
    ring = P.editorial.sound(s1, "EFFECT", "a phone rings, somewhere down the hall", "demo:letter#snd1", pv)
    P.editorial.sound_link(ring["sound_id"], "STORY_FUNCTION", "foreshadows the call Sam is dreading", "demo:letter#sl1", pv)
    P.editorial.sound(s3, "SILENCE", "neither of them speaks for a long moment", "demo:letter#snd2", pv)
    # a temp music cue, approved twice (temp-love), never cleared
    cue = P.editorial.cue(s3, "reconciliation-theme-temp", ["EMOTIONAL", "THEME"], "demo:letter#cue1", pv, clearance="TEMP")
    P.editorial.approve_cue(cue["cue_id"], "director", "demo:letter#ap1", pv)
    P.editorial.approve_cue(cue["cue_id"], "editor", "demo:letter#ap2", pv)

    # --- setup / payoff (§002/§003): the letter is set up in S1 and paid off in S3; a lone photograph in S1
    # is set up but never paid off (a POSSIBLE orphan — may be intentional, never called a defect) ---
    P.film.mark(s1, "the letter", "SETUP", "demo:letter#m1", pv, note="Alex finds it behind the portrait")
    P.film.mark(s3, "the letter", "PAYOFF", "demo:letter#m2", pv, note="Alex uses it to tell Sam the truth")
    P.film.mark(s1, "the photograph", "SETUP", "demo:letter#m3", pv, note="a photograph sits on the desk, unremarked")
    return rec
