"""MU-WORKSTATION-01 — MIND Cinematic Workstation.

Local-first Flask application. Binds to 127.0.0.1 only (see run_local.py). Every fact shown is obtained by
calling the existing engines through MindPlatform; this module renders, it does not reason (§004). Screenplay
content is always rendered through Jinja2 autoescaping — never marked `| safe`, never templated as raw HTML.
"""
import os
import sys

from flask import Flask, abort, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe.platform import MindPlatform, PLATFORM_API_VERSION
from mind_workstation.hardening import check_request
from mind_workstation.projects import ProjectError, ProjectRegistry

SUPPORTED_FORMATS = {".fountain": "fountain", ".txt": "fountain", ".fdx": "finaldraft"}
MAX_UPLOAD_BYTES = 16 * 1024 * 1024   # HTTP-layer guard; the canonical ingestors enforce their own limits too


def create_app(workstation_home=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
    if workstation_home is not None:
        os.environ["MIND_WORKSTATION_HOME"] = workstation_home
    registry = ProjectRegistry()

    @app.before_request
    def _guard_browser_origin():
        """MU-WORKSTATION-HARDENING: block DNS-rebinding (Host) and cross-site state changes (Origin/Referer).
        Closes a demonstrated defect where a malicious website drove the anchor route and wrote canon."""
        verdict = check_request(request.method, request.headers.get("Host"),
                                request.headers.get("Origin"), request.headers.get("Referer"))
        if verdict is not None:
            status, title, detail = verdict
            return render_template("error.html", title=title, detail=detail), status

    def _platform(rec):
        return MindPlatform(rec["runtime_root"], rec["project_id"])

    @app.get("/")
    def index():
        return render_template("index.html", projects=registry.list_projects(), platform_version=PLATFORM_API_VERSION,
                               supported=sorted(set(SUPPORTED_FORMATS.values())))

    @app.post("/projects/new")
    def projects_new():
        f = request.files.get("screenplay")
        name = (request.form.get("name") or "").strip()
        if not f or not f.filename:
            return render_template("error.html", title="No file selected",
                                   detail="Choose a Fountain (.fountain/.txt) or Final Draft (.fdx) file to import."), 400
        ext = os.path.splitext(f.filename)[1].lower()
        fmt = SUPPORTED_FORMATS.get(ext)
        if fmt is None:
            return render_template("error.html", title="Unsupported file type",
                                   detail="MIND supports Fountain (.fountain, .txt) and Final Draft (.fdx) only. "
                                          "%r is not a format this workstation can honestly claim to analyse." % ext), 400
        raw = f.read()
        rec = registry.create(name, f.filename, fmt)
        P = _platform(rec)
        try:
            if fmt == "finaldraft":
                P.ingest(raw, fmt="finaldraft", name=f.filename)
            else:
                P.ingest(raw.decode("utf-8", errors="strict"), name=f.filename)
        except UnicodeDecodeError as e:
            return render_template("error.html", title="Could not read this file as text",
                                   detail="%s: %s" % (type(e).__name__, e)), 400
        except Exception as e:   # the canonical ingestor's own refusal, shown truthfully — never "something went wrong"
            return render_template("error.html", title="Import refused", detail="%s: %s" % (type(e).__name__, e)), 422
        return redirect(url_for("project_home", project_id=rec["project_id"]))

    @app.get("/projects/<project_id>")
    def project_home(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        d = P.doctor()
        scenes = P.report("scenes")["scenes"]
        screenplay_sources = [s for s in P.evidence.sources()["sources"] if s["kind"] == "SCREENPLAY"]
        fingerprint = screenplay_sources[0]["sha256"] if screenplay_sources else None
        return render_template("project_home.html", project=rec, doctor=d, scene_count=len(scenes),
                               fingerprint=fingerprint, platform_version=PLATFORM_API_VERSION)

    @app.get("/projects/<project_id>/screenplay")
    def screenplay_navigator(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        scenes = P.report("scenes")["scenes"]
        rows = []
        for s in scenes:
            chars = [P.universe.entity(c)["display_name"] for c in s["characters"]]
            rows.append({"scene_ref": s["scene_ref"], "screen_order": s["screen_order"], "heading": s["heading"],
                        "story_time": s["story_time"], "characters": chars})
        return render_template("screenplay.html", project=rec, scenes=rows)

    @app.get("/projects/<project_id>/scenes/<scene_ref>")
    def scene_desk(project_id, scene_ref):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        try:
            scene = P.film.scene(scene_ref)
        except Exception:
            abort(404)
        chars = [{"id": c, "name": P.universe.entity(c)["display_name"]} for c in scene["characters"]]
        lines = sorted((l for l in P.character._load("dialogue").values() if l["scene_ref"] == scene_ref),
                       key=lambda l: l["recorded_at"])
        for l in lines:
            l["character_name"] = P.universe.entity(l["character"])["display_name"]
        clock = P.report("clock")
        clock_row = next((r for r in clock["checked"] if r["to"] == scene_ref), None)
        return render_template("scene_desk.html", project=rec, scene=scene, characters=chars, lines=lines,
                               clock_row=clock_row)

    @app.post("/projects/<project_id>/scenes/<scene_ref>/anchor")
    def anchor_scene(project_id, scene_ref):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        try:
            story_time = float(request.form.get("story_time", ""))
        except ValueError:
            return render_template("error.html", title="Invalid story time",
                                   detail="Story time must be a number."), 400
        screenplay_sources = [s for s in P.evidence.sources()["sources"] if s["kind"] == "SCREENPLAY"]
        if not screenplay_sources:
            return render_template("error.html", title="No source to anchor against",
                                   detail="This project has no registered screenplay source."), 422
        evidence_id = screenplay_sources[0]["source_id"]   # already the full "<family>:<slug>@<version12>" id
        try:
            P.anchor(scene_ref, story_time, evidence_id, reason="anchored from the workstation")
        except Exception as e:
            return render_template("error.html", title="Could not anchor this scene",
                                   detail="%s: %s" % (type(e).__name__, e)), 422
        return redirect(url_for("scene_desk", project_id=project_id, scene_ref=scene_ref))

    @app.post("/demo")
    def load_demo():
        from mind_workstation.demo import build_demo_project
        rec = build_demo_project(registry)
        return redirect(url_for("project_home", project_id=rec["project_id"]))

    # ---- character / knowledge / audience surfaces (§017–§021, §026, §037) ----
    from mind_workstation import queries as q

    @app.get("/projects/<project_id>/characters")
    def characters(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("characters.html", project=rec, characters=q.character_catalogue(P))

    @app.get("/projects/<project_id>/characters/<character_id>")
    def character_detail(project_id, character_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        try:
            P.universe.entity(character_id)
        except Exception:
            abort(404)
        profile = q.character_profile(P, character_id)
        timeline = q.knowledge_timeline(P, character_id)
        return render_template("character_detail.html", project=rec, profile=profile, timeline=timeline)

    @app.get("/projects/<project_id>/scenes/<scene_ref>/who-knows")
    def who_knows(project_id, scene_ref):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        try:
            P.film.scene(scene_ref)
        except Exception:
            abort(404)
        return render_template("who_knows.html", project=rec, scene_ref=scene_ref, result=q.who_knows_what(P, scene_ref))

    @app.get("/projects/<project_id>/objects")
    def objects(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("objects.html", project=rec, objects=q.object_catalogue(P))

    @app.get("/projects/<project_id>/objects/<entity_id>")
    def object_trace(project_id, entity_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        try:
            P.universe.entity(entity_id)
        except Exception:
            abort(404)
        return render_template("object_trace.html", project=rec, trace=q.object_appearances(P, entity_id))

    # ---- story / causality / WHY (§15, §22, §24, §40) ----
    @app.get("/projects/<project_id>/story")
    def story(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("story.html", project=rec, story=q.story_overview(P))

    @app.get("/projects/<project_id>/why/knowledge/<character_id>/<predicate>/<value>")
    def why_knowledge(project_id, character_id, predicate, value):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        result = q.why_knowledge(P, character_id, predicate, value)
        return render_template("why_knowledge.html", project=rec, why=result)

    @app.get("/projects/<project_id>/why/link/<link_id>")
    def why_link(project_id, link_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        result = q.why_causal_link(P, link_id)
        if not result["found"]:
            abort(404)
        return render_template("why_link.html", project=rec, why=result)

    # ---- What-If Lab (§33/§34) — isolated counterfactuals, MAIN canon never mutated ----
    @app.get("/projects/<project_id>/what-if")
    def what_if(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("what_if.html", project=rec, events=q.removable_events(P),
                               counterfactuals=q.list_counterfactuals(P))

    @app.post("/projects/<project_id>/what-if")
    def what_if_create(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        event_id = request.form.get("event_id", "")
        # canon fingerprint BEFORE, so we can prove MAIN's facts/events/relations are untouched afterward
        from mind_universe import ownership as own
        import os as _os
        canon_files = [_os.path.join(P.universe.store.base, n) for n in ("facts.json", "events.json", "relations.json")]
        before = own.fingerprint(canon_files)
        try:
            cf = P.causality.counterfactual_remove_event(event_id, reason="explored from the workstation what-if lab")
        except Exception as e:
            return render_template("error.html", title="Could not run this what-if",
                                   detail="%s: %s" % (type(e).__name__, e)), 422
        after = own.fingerprint(canon_files)
        if before != after:
            # this must never happen; if it ever did, refuse to pretend canon was safe
            return render_template("error.html", title="Canon safety check failed",
                                   detail="A what-if unexpectedly changed MAIN canon. This has been refused; "
                                          "please report it. The counterfactual was not accepted as safe."), 500
        return redirect(url_for("counterfactual_detail", project_id=project_id, cf_id=cf["cf_id"]))

    @app.get("/projects/<project_id>/what-if/<cf_id>")
    def counterfactual_detail(project_id, cf_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        result = q.counterfactual_view(P, cf_id)
        if not result["found"]:
            abort(404)
        return render_template("counterfactual.html", project=rec, cf=result)

    # ---- Audience (§20/§21) and Executive Briefing (§35) ----
    @app.get("/projects/<project_id>/audience")
    def audience(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("audience.html", project=rec, audience=q.audience_view(P))

    @app.get("/projects/<project_id>/briefing")
    def briefing(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("briefing.html", project=rec, brief=q.executive_briefing(P))

    # ---- Search (§37) ----
    @app.get("/projects/<project_id>/search")
    def search(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        term = request.args.get("q", "")
        result = q.search(P, term)
        for r in result["results"]:
            if r["type"] == "character":
                r["url"] = url_for("character_detail", project_id=project_id, character_id=r["id"])
            elif r["type"] == "scene":
                r["url"] = url_for("scene_desk", project_id=project_id, scene_ref=r["id"])
            elif r["type"] == "entity":
                r["url"] = url_for("object_trace", project_id=project_id, entity_id=r["id"])
            else:
                r["url"] = None
        return render_template("search.html", project=rec, term=term, results=result["results"])

    # ---- Director Desk (§29/§30) — consequences, never "best shot" ----
    @app.get("/projects/<project_id>/scenes/<scene_ref>/director")
    def director_desk(project_id, scene_ref):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        try:
            P.film.scene(scene_ref)
        except Exception:
            abort(404)
        return render_template("director.html", project=rec, scene_ref=scene_ref, director=q.director_view(P, scene_ref))

    # ---- Edit Room (§31) and Sound Desk (§32) ----
    @app.get("/projects/<project_id>/edit")
    def edit_room(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("edit.html", project=rec, edit=q.edit_view(P))

    @app.get("/projects/<project_id>/sound")
    def sound_desk(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("sound.html", project=rec, sound=q.sound_view(P))

    # ---- Setup & Payoff Desk (§002/§003) ----
    @app.get("/projects/<project_id>/setup-payoff")
    def setup_payoff(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("setup_payoff.html", project=rec, sp=q.setup_payoff_view(P))

    # ---- Story Threads (§017/§018) — one fact across every system ----
    @app.get("/projects/<project_id>/threads")
    def threads(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("threads.html", project=rec, threads=q.traceable_threads(P))

    @app.get("/projects/<project_id>/thread")
    def story_thread(project_id):
        """Thread detail. Subject/predicate/value arrive as QUERY PARAMETERS, not path segments: a
        proposition value can legitimately contain '/' (e.g. LOCATION = KITCHEN/HALLWAY, or a date 12/05),
        and path segments silently broke those links (confirmed defect: the page emitted its own 404s)."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        subject = request.args.get("subject", "")
        predicate = request.args.get("predicate", "")
        value = request.args.get("value", "")
        if not subject or not predicate:
            abort(404)
        P = _platform(rec)
        try:
            P.universe.entity(subject)
        except Exception:
            abort(404)
        return render_template("story_thread.html", project=rec, thread=q.story_thread_view(P, subject, predicate, value))

    return app
