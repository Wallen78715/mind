#!/usr/bin/env python3
"""MU-REHEARSAL-02 — Scenarios F+G: THE COVERAGE FILM & THE SOUND FILM (test fixtures, not Founder IP).

F: an argument scene shot three ways (master, two singles); one editorial option is fully covered, a second
asks for material that was never shot. Tests coverage()/necessity() expose consequences without ever scoring
"the better shot" as objective fact — every camera intent and necessity verdict must carry CREATIVE_JUDGMENT.

G: a phone rings off-screen and later proves significant; the ring is linked to a character's POV. Tests that
sound is a real, evidence-backed element (never decoration), that an unlinked sound stays OBSERVATION/UNKNOWN
(nothing inferred without evidence), and that a POV link is refused against a character who doesn't exist.
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe.platform import MindPlatform
from mind_universe.epistemic import make_provenance
from mind_universe.camera_mind import CameraMindError
from mind_universe.editorial_mind import EditorialMindError
from mind_universe.universe import UnknownEntity

SCRIPT = """Title: THE ARGUMENT

INT. KITCHEN - NIGHT

ALEX
You knew. This whole time, you knew.

SAM
I was going to tell you.

A phone rings, somewhere down the hall.
"""

FINDINGS = []


def record(label, ok, detail):
    FINDINGS.append({"check": label, "ok": ok, "detail": detail})
    print(("PASS " if ok else "FAIL ") + label + " :: " + detail)


def main():
    tmp = tempfile.mkdtemp(prefix="mu-rehearsal-fg-")
    P = MindPlatform(os.path.join(tmp, "runtime"), "rehearsalFG")
    rep = P.ingest(SCRIPT, name="argument.fountain")
    S1 = P.report("scenes")["scenes"][0]["scene_ref"]
    alex = P.universe.resolve_name("ALEX")["candidates"][0]
    sam = P.universe.resolve_name("SAM")["candidates"][0]
    P.register_source("rehearsal:", "NOTES", "1", "rehearsal-fixture", family_prefix=True)
    pv = make_provenance("rehearsal:argument", "NOTES", "rehearsalFG", "1", "fixture", source_family="rehearsal:")

    # ============ F: COVERAGE ============
    master = P.camera.shot(S1, "1A", "WS", "STATIC", [alex, sam], "rehearsal:argument#s1", pv, material="AVAILABLE")
    cu_alex = P.camera.shot(S1, "1B", "CU", "STATIC", [alex], "rehearsal:argument#s2", pv, material="AVAILABLE")
    cu_sam = P.camera.shot(S1, "1C", "CU", "STATIC", [sam], "rehearsal:argument#s3", pv, material="AVAILABLE")

    P.film.assert_purpose(S1, "REVEAL", "rehearsal:argument#purpose", pv)
    P.camera.intend(master["shot_id"], "SCENE_PURPOSE", "REVEAL", "rehearsal:argument#i1", pv)
    P.camera.intend(cu_alex["shot_id"], "EMOTIONAL_RELATION", alex, "rehearsal:argument#i2", pv)
    record("f_camera_intent_is_always_creative_judgment",
          all(i["truth"] == "CREATIVE_JUDGMENT" for i in [
              P.camera.intend(cu_sam["shot_id"], "EMOTIONAL_RELATION", sam, "rehearsal:argument#i3", pv)]),
          "no camera intent ever claims OBSERVATION or FACT")

    # ATTACK: cite a scene purpose that was never asserted
    try:
        P.camera.intend(master["shot_id"], "SCENE_PURPOSE", "an unasserted purpose", "rehearsal:argument#bad", pv)
        record("f_intent_for_unasserted_purpose_refused", False, "ACCEPTED — a shot can claim to serve a purpose nothing evidences")
    except CameraMindError as e:
        record("f_intent_for_unasserted_purpose_refused", True, "refused: %s" % e)

    # option 1: fully covered (master + both singles exist)
    op1 = P.camera.editorial_option(S1, "cut between master and singles", [{"size": "WS"}, {"subject": alex, "size": "CU"}, {"subject": sam, "size": "CU"}],
                                    "rehearsal:argument#op1", pv)
    # option 2: needs an insert that was never shot
    op2 = P.camera.editorial_option(S1, "insert on the ringing phone", [{"size": "INSERT"}], "rehearsal:argument#op2", pv)
    cov = P.camera.coverage(S1)
    by_id = {o["option_id"]: o for o in cov["options"]}
    record("f_fully_covered_option_supported", by_id[op1["option_id"]]["status"] == "SUPPORTED", json.dumps(by_id[op1["option_id"]])[:200])
    record("f_missing_material_option_unsupported", by_id[op2["option_id"]]["status"] == "UNSUPPORTED", json.dumps(by_id[op2["option_id"]])[:200])

    # a DIFFERENT, freshly-ingested scene with NO declared options: absence of coverage is not a finding
    P2 = MindPlatform(os.path.join(tmp, "runtime2"), "rehearsalFG2")
    rep2 = P2.ingest(SCRIPT, name="argument2.fountain")
    S1b = P2.report("scenes")["scenes"][0]["scene_ref"]
    cov_empty = P2.camera.coverage(S1b)
    record("f_no_declared_options_is_unknown_not_a_failure", cov_empty["truth"] == "UNKNOWN" and cov_empty["options"] == [],
          "conventional coverage is not a law to measure against when nothing was declared: %s" % json.dumps(cov_empty))

    nec = P.camera.necessity(S1)
    verdicts = {n["shot_id"]: n["verdict"] for n in nec["shots"]}
    record("f_shot_with_unique_intent_is_unique_value", verdicts[cu_alex["shot_id"]] == "UNIQUE_VALUE" and verdicts[cu_sam["shot_id"]] == "UNIQUE_VALUE",
          json.dumps(verdicts))
    record("f_necessity_never_deletes_anything", nec["deleted"] == [], "analysis only, matches the platform's own documented law")
    record("f_necessity_truth_is_creative_judgment_when_evidenced", all(n["truth"] == "CREATIVE_JUDGMENT" for n in nec["shots"] if n["verdict"] != "NO_EVIDENCED_INTENTION"),
          json.dumps([(n["shot_id"], n["truth"]) for n in nec["shots"]]))

    # ============ G: SOUND ============
    ring = P.editorial.sound(S1, "EFFECT", "a phone rings, somewhere down the hall", "rehearsal:argument#snd1", pv)
    story_before = P.editorial.sound_story(S1)
    unlinked = story_before["elements"][0]
    record("g_unlinked_sound_stays_observation_not_inferred", unlinked["truth"] == "OBSERVATION" and unlinked["function"] == "UNKNOWN",
          "nothing about the ring's STORY FUNCTION is inferred until evidence links it: %s" % json.dumps(unlinked))

    # ATTACK: link the ring's POV to a character that does not exist
    try:
        P.editorial.sound_link(ring["sound_id"], "POV", "ent_does_not_exist", "rehearsal:argument#bad", pv)
        record("g_pov_link_to_nonexistent_character_refused", False, "ACCEPTED — POV can be assigned to an entity that was never created")
    except UnknownEntity as e:
        record("g_pov_link_to_nonexistent_character_refused", True, "refused: %s" % type(e).__name__)

    # the LEGITIMATE link: this ring foreshadows what SAM was about to confess
    P.editorial.sound_link(ring["sound_id"], "STORY_FUNCTION", "foreshadows Sam's unfinished confession", "rehearsal:argument#link1", pv)
    story_after = P.editorial.sound_story(S1)
    linked = story_after["elements"][0]
    record("g_linked_sound_becomes_creative_judgment_and_linked", linked["truth"] == "CREATIVE_JUDGMENT" and linked["function"] == "LINKED",
          json.dumps(linked))

    # SILENCE is a first-class, evidence-backed kind, not privileged/auto-inferred
    quiet = P.editorial.sound(S1, "SILENCE", "the argument stops; nothing is said for a long moment", "rehearsal:argument#snd2", pv)
    record("g_silence_is_a_real_evidenced_element_not_special_cased", quiet["kind"] == "SILENCE" and quiet["truth"] == "OBSERVATION",
          json.dumps(quiet))

    # ATTACK: unknown sound kind / unknown link type
    try:
        P.editorial.sound(S1, "MUSIC_VIBE", "something moody", "rehearsal:argument#bad2", pv)
        record("g_unknown_sound_kind_refused", False, "ACCEPTED — an invented sound kind")
    except EditorialMindError as e:
        record("g_unknown_sound_kind_refused", True, "refused: %s" % e)
    try:
        P.editorial.sound_link(ring["sound_id"], "VIBES", "mysterious", "rehearsal:argument#bad3", pv)
        record("g_unknown_sound_link_kind_refused", False, "ACCEPTED — an invented link type")
    except EditorialMindError as e:
        record("g_unknown_sound_link_kind_refused", True, "refused: %s" % e)

    ea = P.report("epistemic-audit")
    record("no_epistemic_violations", ea["count"] == 0, json.dumps(ea)[:200])
    return FINDINGS


if __name__ == "__main__":
    findings = main()
    failed = [f for f in findings if not f["ok"]]
    print("\n=== SCENARIOS F+G: %d/%d PASS ===" % (len(findings) - len(failed), len(findings)))
    for f in failed:
        print(" - FAIL:", f["check"], ":", f["detail"])
    os.makedirs("/tmp/rehearsal-out", exist_ok=True)
    with open("/tmp/rehearsal-out/scenario_fg.json", "w") as fh:
        json.dump(findings, fh, indent=1)
