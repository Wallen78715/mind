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
    P.ingest(DEMO_SCRIPT, name="the-letter-demo.fountain")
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
    return rec
