#!/usr/bin/env python3
"""MU-WORKSTATION-SCALE — drive the workstation UI and the NL layer at realistic screenplay scale.

Closes the gap the workstation performance fact pack recorded: "the workstation has not been driven against a
100-scene project through the UI specifically."

Method (honest):
  * Reuses the EXISTING deterministic 100-scene synthetic fixture (rehearsal/scenario_scale_rehearsal.py's
    build_screenplay) rather than inventing a second generator.
  * Ingests it through the real workstation import path, anchors every scene, then drives the real HTTP routes
    over a LIVE SOCKET (not the Flask test client) and the real NL layer.
  * MEASURES. It does not optimize. Per the standing rule: measure before optimizing; no caching was added.

This is a measurement harness, not a product claim. Timings are single-run, single-user, in this sandbox.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from rehearsal.scenario_scale_rehearsal import build_screenplay, N_SCENES   # reuse, don't duplicate


def _t(fn):
    t0 = time.perf_counter()
    out = fn()
    return out, (time.perf_counter() - t0) * 1000.0


def build_project(home):
    """Ingest the 100-scene fixture through the real project/ingest path and anchor every scene."""
    os.environ["MIND_WORKSTATION_HOME"] = home
    from mind_workstation.projects import ProjectRegistry
    from mind_universe.platform import MindPlatform
    text, specs = build_screenplay()
    reg = ProjectRegistry()
    rec = reg.create("Scale Project (100 scenes)", "scale.fountain", "fountain")
    P = MindPlatform(rec["runtime_root"], rec["project_id"])
    _, ingest_ms = _t(lambda: P.ingest(text, name="scale.fountain"))
    scenes = P.report("scenes")["scenes"]
    # anchor every scene so knowledge/who-knows are placeable (the realistic working state)
    src = [s for s in P.evidence.sources()["sources"] if s["kind"] == "SCREENPLAY"][0]["source_id"]

    def anchor_all():
        for s in sorted(scenes, key=lambda s: s["screen_order"]):
            P.anchor(s["scene_ref"], float(s["screen_order"]), src, reason="scale anchor")
    _, anchor_ms = _t(anchor_all)
    return rec, P, len(scenes), ingest_ms, anchor_ms


def enrich_at_scale(P, rec, n_props=50, n_objects=6):
    """Add KNOWLEDGE/CONTINUITY/CAUSALITY at scale so the expensive paths are actually exercised.

    Without this the who-knows grid, story, audience and threads surfaces render EMPTY and any timing taken
    from them is vacuous (a fast empty page proves nothing). This builds a realistic working state:
    ~n_props tracked propositions across the cast, audience reveals, object continuity, and a causal chain.
    Deterministic (no randomness) so the measurement is repeatable.
    """
    from mind_universe.epistemic import make_provenance
    scenes = sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
    chars = sorted([eid for eid, e in P.universe._load("entities").items()
                    if e["kind"] == "CHARACTER" and not e["retired"]])
    P.register_source("scale:", "NOTES", "1", "scale-fixture", family_prefix=True)
    pv = make_provenance("scale:facts", "NOTES", rec["project_id"], "1", "scale fixture", source_family="scale:")

    # propositions spread across the cast; each learned by a rotating subset of characters at rising times
    props = []
    for i in range(n_props):
        subject = chars[i % len(chars)]
        pred, val = "FACT_%02d" % i, "V%02d" % i
        P.universe.assert_fact(subject, pred, val, pv, valid_from=1.0)
        prop = P.knowledge.proposition(subject, pred, val)
        props.append(prop)
        # 1-3 characters learn it, at a scene-derived story time (never all, so the grid has real variety)
        learn_at = float((i % len(scenes)) + 1)
        for k in range((i % 3) + 1):
            who = chars[(i + k) % len(chars)]
            P.knowledge.acquire(who, prop, "KNOWS", "OBSERVATION", learn_at, "scale:facts#%d" % i, pv)
        # every third proposition is also revealed to the audience (screen-order ledger)
        if i % 3 == 0:
            sc = scenes[i % len(scenes)]["scene_ref"]
            P.knowledge.audience_learns(prop, learn_at, sc, pv)
            P.film.audience_learns(prop, sc, pv)

    # object continuity across the film
    for j in range(n_objects):
        oid = P.universe.create_entity("OBJECT", "Prop %02d" % j, pv)["entity_id"]
        for step in range(4):
            sc = scenes[(j * 7 + step * 11) % len(scenes)]["scene_ref"]
            P.production.observe_attribute(oid, sc, "LOCATION", "PLACE_%d" % step, "scale:facts#o%d%d" % (j, step), pv)

    # a causal chain of events
    prev = None
    for i in range(12):
        ev = P.universe.record_event("Scale event %02d" % i, float(i + 1), pv, participants=[chars[i % len(chars)]])
        if prev is not None:
            P.causality.link(prev, ev["event_id"], "CAUSES", "scale chain %d" % i, "scale:facts#c%d" % i, pv)
        prev = ev["event_id"]

    # setup/payoff marks
    for i in range(8):
        P.film.mark(scenes[i * 5]["scene_ref"], "element %02d" % i, "SETUP", "scale:facts#m%d" % i, pv)
        if i % 2 == 0:
            P.film.mark(scenes[i * 5 + 20]["scene_ref"], "element %02d" % i, "PAYOFF", "scale:facts#p%d" % i, pv)
    return {"propositions": len(props), "objects": n_objects, "characters": len(chars)}


def main():
    home = tempfile.mkdtemp(prefix="mu-ws-scale-")
    print("== MU-WORKSTATION-SCALE: %d-scene synthetic project ==" % N_SCENES)
    rec, P, n_scenes, ingest_ms, anchor_ms = build_project(home)
    chars = len([e for e in P.universe._load("entities").values() if e["kind"] == "CHARACTER" and not e["retired"]])
    print("ingested %d scenes, %d characters | ingest %.0f ms | anchor-all %.0f ms"
          % (n_scenes, chars, ingest_ms, anchor_ms))

    # enrich so the expensive paths are genuinely exercised (an empty grid would make timings vacuous)
    enrich, enrich_ms = _t(lambda: enrich_at_scale(P, rec))
    print("enriched: %d propositions, %d objects, %d characters | %.0f ms"
          % (enrich["propositions"], enrich["objects"], enrich["characters"], enrich_ms))

    # prove the expensive surface is NON-EMPTY before timing it (guards against a vacuous measurement)
    from mind_workstation import queries as Q
    _scenes = sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])
    _mid = _scenes[len(_scenes) // 2]["scene_ref"]
    _rows = len(Q.who_knows_what(P, _mid)["rows"])
    print("who-knows grid rows at mid scene: %d (must be > 0 or the measurement is vacuous)" % _rows)
    if _rows == 0:
        print("REFUSING to report scale timings: the grid is empty; timings would be meaningless.")
        return {"vacuous": True}

    results = {"scenes": n_scenes, "characters": chars, "propositions": enrich["propositions"],
               "who_knows_rows_at_mid_scene": _rows,
               "ingest_ms": round(ingest_ms, 1), "anchor_all_ms": round(anchor_ms, 1),
               "enrich_ms": round(enrich_ms, 1), "routes": {}, "nl": {}}

    # --- drive the REAL workstation over a LIVE SOCKET ---
    port = 5177
    proc = subprocess.Popen([sys.executable, "run_local.py", "--port", str(port)], cwd=REPO,
                            env=dict(os.environ, MIND_WORKSTATION_HOME=home),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen("http://127.0.0.1:%d/" % port, timeout=0.5); break
            except Exception:
                time.sleep(0.2)
        pid = rec["project_id"]
        base = "http://127.0.0.1:%d/projects/%s" % (port, pid)
        scene_refs = [s["scene_ref"] for s in sorted(P.report("scenes")["scenes"], key=lambda s: s["screen_order"])]
        mid = scene_refs[len(scene_refs) // 2]

        routes = [
            ("project_home", base),
            ("screenplay_navigator", base + "/screenplay"),
            ("scene_desk_mid", base + "/scenes/%s" % mid),
            ("characters", base + "/characters"),
            ("story", base + "/story"),
            ("audience", base + "/audience"),
            ("setup_payoff", base + "/setup-payoff"),
            ("edit_room", base + "/edit"),
            ("sound_desk", base + "/sound"),
            ("threads", base + "/threads"),
            ("search", base + "/search?q=ALEX"),
            ("briefing", base + "/briefing"),
            ("who_knows_mid_scene", base + "/scenes/%s/who-knows" % mid),
            ("director_mid_scene", base + "/scenes/%s/director" % mid),
            ("what_if_lab", base + "/what-if"),
        ]
        print("\n-- workstation routes over a real socket --")
        for name, url in routes:
            try:
                (code, size), ms = _t(lambda u=url: (lambda r: (r.status, len(r.read())))(urllib.request.urlopen(u, timeout=120)))
                results["routes"][name] = {"ms": round(ms, 1), "status": code, "bytes": size}
                print("  %-22s %6.0f ms  (%s, %d bytes)" % (name, ms, code, size))
            except Exception as e:
                results["routes"][name] = {"error": "%s: %s" % (type(e).__name__, e)}
                print("  %-22s ERROR %s" % (name, e))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

    # --- drive the NL layer at scale ---
    print("\n-- natural-language layer at scale --")
    from mind_language.nl import ask
    from mind_language.provider import NullProvider
    questions = [("briefing", "Give me the briefing"),
                 ("character_knowledge", "What does ALEX know?"),
                 ("dramatic_irony", "Where does the audience know more than the characters?"),
                 ("who_knows", "Who knows what at scene %s?" % scene_refs[len(scene_refs)//2]),
                 ("story_threads", "What story threads can I follow?"),
                 ("unrecognized", "What's the weather in Paris?")]
    for label, q in questions:
        a, ms = _t(lambda q=q: ask(P, q, NullProvider()))
        results["nl"][label] = {"ms": round(ms, 1), "intent": a.intent, "understood": a.understood}
        print("  %-22s %6.0f ms  intent=%s understood=%s" % (label, ms, a.intent, a.understood))

    os.makedirs(os.path.join(REPO, "evidence"), exist_ok=True)
    out = os.path.join(REPO, "evidence", "MU-WORKSTATION-SCALE-MEASUREMENT.json")
    with open(out, "w") as fh:
        json.dump(results, fh, indent=1, sort_keys=True)
    print("\nmeasurement written: %s" % out)

    slow = {k: v["ms"] for k, v in results["routes"].items() if "ms" in v and v["ms"] > 1000}
    if slow:
        print("SLOW ROUTES (>1s) — reported, NOT optimized in this pass: %s" % slow)
    return results


if __name__ == "__main__":
    main()
