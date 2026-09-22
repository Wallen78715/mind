"""MU-WORKSTATION-01 — MIND Cinematic Workstation.

Local-first Flask application. Binds to 127.0.0.1 only (see run_local.py). Every fact shown is obtained by
calling the existing engines through MindPlatform; this module renders, it does not reason (§004). Screenplay
content is always rendered through Jinja2 autoescaping — never marked `| safe`, never templated as raw HTML.
"""
import io
import os
import time
import sys

from flask import Flask, abort, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mind_universe import ingest_shotlist
from mind_universe.platform import MindPlatform, PLATFORM_API_VERSION
from mind_universe.ownership import CorruptStore
from mind_universe.film_mind import FilmMindError
from mind_universe.universe import UnknownEntity
from mind_universe import draft_carry, draft_delta
from mind_language import explain, nl
from mind_language.provider import NullProvider
from mind_universe import connections
from mind_workstation.hardening import check_request
from mind_workstation.projects import ProjectError, ProjectRegistry

SUPPORTED_FORMATS = {".fountain": "fountain", ".txt": "fountain", ".fdx": "finaldraft"}
MAX_UPLOAD_BYTES = 16 * 1024 * 1024   # HTTP-layer guard; the canonical ingestors enforce their own limits too

# MU-HARDEN-02: the byte cap is the WRONG guard for these imports. Cost is driven by ROW/SCENE COUNT, not
# bytes, because each record is written with a durable whole-store write (open finding MU-F-INGEST-QUADRATIC:
# cost grows ~3.8x per doubling). Measured: 1,600 shot rows take 35s; a ~600KB, 100,000-row CSV — far inside
# the 16MB cap — would hang the workstation for hours. These bounds refuse loudly instead, and are set well
# above any real feature (a large shot list is a few thousand rows; a long screenplay a few hundred scenes).
MAX_SHOTLIST_ROWS = 5000
MAX_SCREENPLAY_SCENES = 2000



def _scene_count_guard(raw_bytes, is_fdx):
    """Return an error tuple if the screenplay has more scenes than MIND will accept in one import.

    Counting is deliberately cheap and approximate (headings for Fountain, Scene Heading paragraphs for FDX):
    it only has to decide whether the work is plausibly bounded, and it must not itself be expensive."""
    try:
        text = raw_bytes.decode("utf-8", errors="replace")
    except Exception:
        return None
    if is_fdx:
        n = text.count('Type="Scene Heading"')
    else:
        n = len([ln for ln in text.splitlines()
                 if ln[:5].upper() in ("INT. ", "EXT. ", "INT/", "EXT/") or ln[:8].upper().startswith("INT./EXT")])
    if n > MAX_SCREENPLAY_SCENES:
        return ("Screenplay too large",
                "This screenplay has about %d scenes; MIND accepts up to %d in one import. The limit is on "
                "SCENE COUNT, not file size: each scene is written durably, so a very long document takes "
                "disproportionately long and would appear to hang. Nothing was imported."
                % (n, MAX_SCREENPLAY_SCENES))
    return None


def _ingest_observations(report):
    """What ingest saw and deliberately did not make canon (MIND-NEXT-01 slice 3). Copied verbatim from the
    ingestor's own report — reasons are the parser's words, not the workstation's."""
    return {"source_version": (report.get("source") or {}).get("source_version"),
            "unparsed": sorted(({"line": u.get("line"), "text": u.get("text"), "reason": u.get("reason")} for u in report.get("unparsed", [])),
                               key=lambda x: (x["line"] is None, x["line"] or 0)),
            "display_text": sorted(({"line": d.get("line"), "text": d.get("text")} for d in report.get("display_text", [])),
                                   key=lambda x: (x["line"] is None, x["line"] or 0)),
            "truth": "OBSERVATION"}


def _operator_evidence(P, reason):
    """Evidence + provenance for something the OPERATOR records through the workstation.

    MU-FINAL-01 §007: several desks displayed state nobody could enter — frictions, formal requirements,
    clearance, character observations. Adding input paths means adding a source of truth for them, and MIND
    requires every record to carry evidence. Operator input is attributed to a registered operator source, so
    a later reader can always tell what came from the screenplay and what a person asserted."""
    from mind_universe.epistemic import make_provenance
    src = "operator:workstation"
    if not any(s["source_id"].startswith("operator:") for s in P.evidence.sources()["sources"]):
        P.register_source("operator:", "NOTES", "1", "workstation operator",
                          description="entered by a person through the MIND workstation", family_prefix=True)
    pv = make_provenance(src, "NOTES", P.universe_id, "1", reason, source_family="operator:")
    return src, pv


def create_app(workstation_home=None):
    app = Flask(__name__)

    @app.errorhandler(CorruptStore)
    def _corrupt_store(e):   # MIND-NEXT-02: the intended refusal, not a generic server error and not a quietly incomplete page
        return render_template("error.html", title="This project's store is unreadable",
                               detail="%s\nNothing on this page can be trusted until the store is restored from a known-good copy; "
                                      "MIND will not guess around it." % e), 500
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
        is_fdx = os.path.splitext(f.filename)[1].lower() == ".fdx"
        guard = _scene_count_guard(raw, is_fdx)
        if guard is not None:
            return render_template("error.html", title=guard[0], detail=guard[1]), 413
        try:
            if fmt == "finaldraft":
                report = P.ingest(raw, fmt="finaldraft", name=f.filename)
            else:
                report = P.ingest(raw.decode("utf-8", errors="strict"), name=f.filename)
        except UnicodeDecodeError as e:
            return render_template("error.html", title="Could not read this file as text",
                                   detail="%s: %s" % (type(e).__name__, e)), 400
        except Exception as e:   # the canonical ingestor's own refusal, shown truthfully — never "something went wrong"
            return render_template("error.html", title="Import refused", detail="%s: %s" % (type(e).__name__, e)), 422
        registry.record_ingest_observations(rec["project_id"], _ingest_observations(report))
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
                               observations=rec.get("ingest_observations"),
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
            chars = sorted(P.universe.entity(c)["display_name"] for c in s["characters"])   # FINAL CLOSURE: stored order is by random id; show names alphabetically, deterministically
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
        except (FilmMindError, UnknownEntity):   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason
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
        except (FilmMindError, UnknownEntity):   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason
            abort(404)
        profile = q.character_profile(P, character_id)
        timeline = q.knowledge_timeline(P, character_id)
        from mind_universe import character_mind as _cm
        return render_template("character_detail.html", project=rec, profile=profile, timeline=timeline,
                               why=q.why_character(P, character_id),
                               arc=q.character_arc_view(P, character_id),
                               enterable_dimensions=[d for d in _cm.ARC_DIMENSIONS if d != "KNOWLEDGE"])

    @app.post("/projects/<project_id>/draft")
    def import_draft(project_id):
        """Import a NEW DRAFT of the same screenplay into an existing project (MU-DRAFT-01 through the product).

        The carry-forward snapshot MUST be taken before ingestion — once the old draft is superseded its
        scene content is gone, and the 'before' state cannot be reconstructed. So the order here is fixed:
        snapshot -> ingest -> plan -> apply -> record."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        f = request.files.get("screenplay")
        if not f or not f.filename:
            return render_template("error.html", title="No file selected",
                                   detail="Choose the new draft of this screenplay to import."), 400
        ext = os.path.splitext(f.filename)[1].lower()
        fmt = SUPPORTED_FORMATS.get(ext)
        if fmt is None:
            return render_template("error.html", title="Unsupported file type",
                                   detail="MIND supports Fountain (.fountain, .txt) and Final Draft (.fdx) only."), 400
        raw = f.read()
        P = _platform(rec)
        before = draft_carry.snapshot(P)          # BEFORE ingest — cannot be recovered afterwards
        # Document IDENTITY comes from the declared name, and a new draft must keep the SAME identity or the
        # engine correctly reads it as a different document and refuses. A filmmaker's revision is almost never
        # the same filename ("script_v2.fountain", "HARBOUR_rev3.fdx"), so the document name is the PROJECT's
        # original source filename; the uploaded filename is recorded only as a label.
        doc_name = rec.get("source_filename") or f.filename
        if SUPPORTED_FORMATS.get(os.path.splitext(doc_name)[1].lower()) != fmt:
            return render_template("error.html", title="Different format from this project's screenplay",
                                   detail="This project's screenplay is %s. A draft must be the same format, "
                                          "because a universe holds one screenplay document." % doc_name), 409
        guard = _scene_count_guard(raw, fmt == "finaldraft")
        if guard is not None:
            return render_template("error.html", title=guard[0], detail=guard[1]), 413
        try:
            if fmt == "finaldraft":
                report = P.ingest(raw, fmt="finaldraft", name=doc_name)
            else:
                report = P.ingest(raw.decode("utf-8", errors="strict"), name=doc_name)
        except UnicodeDecodeError as e:
            return render_template("error.html", title="Could not read this file as text",
                                   detail="%s: %s" % (type(e).__name__, e)), 400
        except Exception as e:    # the ingestor's own refusal, shown truthfully
            return render_template("error.html", title="Draft import refused",
                                   detail="%s: %s" % (type(e).__name__, e)), 422
        if report.get("already_ingested"):
            return render_template("error.html", title="That is the same draft",
                                   detail="This file is byte-identical to the draft already loaded, so there is "
                                          "nothing to supersede and no analysis to carry forward."), 409
        registry.record_ingest_observations(project_id, _ingest_observations(report))
        plan = draft_carry.plan_carry_forward(P, before)
        evidence_id = _draft_evidence(P)
        result = draft_carry.apply_carry_forward(P, plan, evidence_id) if evidence_id else {
            "applied": [], "skipped": plan["decisions"], "carried": 0,
            "needs_review": sum(1 for d in plan["decisions"] if d["status"] == draft_carry.NEEDS_REVIEW),
            "mis_attached": sum(1 for d in plan["decisions"] if d["status"] == draft_carry.MIS_ATTACHED),
            "orphaned": sum(1 for d in plan["decisions"] if d["status"] == draft_carry.ORPHANED),
            "truth": "OBSERVATION", "note": "no ingestion evidence source available; nothing was re-anchored"}
        delta = draft_delta.delta_report(P, plan)
        registry.record_draft_transition(project_id, {
            "at": time.time(), "filename": f.filename,
            "supersession": bool(report.get("supersession")),
            "decisions": plan["decisions"], "result": {k: v for k, v in result.items() if k != "skipped"},
            "delta": delta})
        return redirect(url_for("drafts", project_id=project_id))

    def _draft_evidence(P):
        """An ingestion-family evidence id to attribute carried anchors to. Never invented: only used if the
        ingestor actually registered one."""
        for s in P.evidence.sources()["sources"]:
            if s["source_id"].startswith("ingest:"):
                return s["source_id"] if not s.get("family_prefix") else "ingest:draft-carry-forward"
        return None

    @app.get("/projects/<project_id>/drafts")
    def drafts(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        return render_template("drafts.html", project=rec,
                               transitions=list(reversed(rec.get("draft_transitions", []))))

    @app.get("/projects/<project_id>/scenes/<scene_ref>/dialogue")
    def dialogue_integrity(project_id, scene_ref):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        try:
            P.film.scene(scene_ref)
        except (FilmMindError, UnknownEntity):   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason
            abort(404)
        return render_template("dialogue.html", project=rec, scene_ref=scene_ref,
                               view=q.dialogue_integrity_view(P, scene_ref),
                               characters=q.character_catalogue(P))

    @app.post("/projects/<project_id>/scenes/<scene_ref>/dialogue")
    def record_line_claim(project_id, scene_ref):
        """Record what a line CLAIMS. This is the linkage ingestion cannot supply — a Fountain parser reads
        words, not claims — and without it MIND's dialogue-integrity analysis can never fire."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        line_id = (request.form.get("line_id") or "").strip()
        subject = (request.form.get("subject") or "").strip()
        predicate = (request.form.get("predicate") or "").strip().upper().replace(" ", "_")
        value = (request.form.get("value") or "").strip().upper().replace(" ", "_")
        if not (line_id and subject and predicate and value):
            return render_template("error.html", title="Incomplete claim",
                                   detail="A claim needs the line, a subject, a predicate and a value. MIND "
                                          "will not guess what a line asserts."), 400
        srcs = [s for s in P.evidence.sources()["sources"] if s["kind"] == "SCREENPLAY"]
        if not srcs:
            return render_template("error.html", title="No source to attribute this to",
                                   detail="This project has no registered screenplay source."), 422
        from mind_universe.epistemic import make_provenance
        pv = make_provenance(srcs[0]["source_id"], "SCREENPLAY", rec["project_id"], "1",
                             "claim recorded from the workstation")
        try:
            prop = P.knowledge.proposition(subject, predicate, value)
            P.character.record_claim(line_id, prop, srcs[0]["source_id"], pv)
        except Exception as e:
            return render_template("error.html", title="Claim refused",
                                   detail="%s: %s" % (type(e).__name__, e)), 422
        return redirect(url_for("dialogue_integrity", project_id=project_id, scene_ref=scene_ref))

    @app.get("/projects/<project_id>/scenes/<scene_ref>/who-knows")
    def who_knows(project_id, scene_ref):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        try:
            P.film.scene(scene_ref)
        except (FilmMindError, UnknownEntity):   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason
            abort(404)
        return render_template("who_knows.html", project=rec, scene_ref=scene_ref, result=q.who_knows_what(P, scene_ref))

    @app.post("/projects/<project_id>/production/friction")
    def record_friction(project_id):
        """§007/§022: record a real-world friction. An OBSERVATION, never a scheduling conclusion."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        intent = (request.form.get("intent") or "").strip()
        domain = (request.form.get("domain") or "").strip().upper()
        collision = (request.form.get("collision") or "").strip()
        scene_ref = (request.form.get("scene_ref") or "").strip() or None
        from mind_universe import production_mind as _pm
        if not (intent and collision) or domain not in _pm.FRICTION_DOMAINS:
            return render_template("error.html", title="Incomplete friction",
                                   detail="A friction needs what you intend, which domain it collides with "
                                          "(%s), and what the collision is. MIND records it as an observation "
                                          "and draws no scheduling conclusion."
                                          % ", ".join(_pm.FRICTION_DOMAINS)), 400
        ev, pv = _operator_evidence(P, "friction recorded by the operator")
        try:
            P.production.friction(intent, domain, collision, ev, pv, scene_ref=scene_ref)
        except Exception as e:
            return render_template("error.html", title="Friction refused",
                                   detail="%s: %s" % (type(e).__name__, e)), 422
        return redirect(url_for("production_desk", project_id=project_id))

    @app.post("/projects/<project_id>/production/requirement")
    def record_requirement(project_id):
        """§007: record a FORMAL requirement. Only formal domains are reasoned over — that separation is what
        lets impossible() prove a contradiction rather than guess at one."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        label = (request.form.get("label") or "").strip()
        domain = (request.form.get("domain") or "").strip().upper()
        subject = (request.form.get("subject") or "").strip()
        predicate = (request.form.get("predicate") or "").strip().upper().replace(" ", "_")
        value = (request.form.get("value") or "").strip().upper().replace(" ", "_")
        hard = request.form.get("hard") == "1"
        from mind_universe import production_mind as _pm
        if not (label and subject and predicate and value) or domain not in _pm.FORMAL_DOMAINS:
            return render_template("error.html", title="Incomplete requirement",
                                   detail="A formal requirement needs a label, a formal domain (%s), a "
                                          "subject, a predicate and a value. Real-world pressures that are "
                                          "not formally checkable belong in frictions instead — MIND keeps "
                                          "them apart on purpose." % ", ".join(_pm.FORMAL_DOMAINS)), 400
        ev, pv = _operator_evidence(P, "requirement recorded by the operator")
        try:
            P.production.require(label, domain, subject, predicate, value, ev, pv, hard=hard)
        except Exception as e:
            return render_template("error.html", title="Requirement refused",
                                   detail="%s: %s" % (type(e).__name__, e)), 422
        return redirect(url_for("production_desk", project_id=project_id))

    @app.post("/projects/<project_id>/sound/clearance")
    def set_cue_clearance(project_id):
        """§021: TEMP is not CLEARED. The state was displayed but unsettable, so it could never stop being
        whatever a developer had inserted."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        cue_id = (request.form.get("cue_id") or "").strip()
        clearance = (request.form.get("clearance") or "").strip().upper()
        from mind_universe import editorial_mind as _em
        if not cue_id or clearance not in _em.CLEARANCE:
            return render_template("error.html", title="Invalid clearance",
                                   detail="Clearance must be one of %s. Recording a cue as CLEARED is a "
                                          "statement about rights, not about the edit — MIND stores what you "
                                          "assert and never infers it." % ", ".join(_em.CLEARANCE)), 400
        ev, pv = _operator_evidence(P, "clearance recorded by the operator")
        try:
            P.editorial.set_clearance(cue_id, clearance, ev, pv)
        except Exception as e:
            return render_template("error.html", title="Clearance refused",
                                   detail="%s: %s" % (type(e).__name__, e)), 422
        return redirect(url_for("sound_desk", project_id=project_id))

    @app.post("/projects/<project_id>/characters/<character_id>/observe")
    def record_observation(project_id, character_id):
        """§011: the arc engine spans seven dimensions; only KNOWLEDGE is derivable from ingestion. The other
        six need a human to observe them, and there was no way to. MIND records the observation as given and
        derives change from consecutive observations — it never invents one."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        try:
            P.universe.entity(character_id)
        except (FilmMindError, UnknownEntity):   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason
            abort(404)
        scene_ref = (request.form.get("scene_ref") or "").strip()
        dimension = (request.form.get("dimension") or "").strip().upper()
        value = (request.form.get("value") or "").strip()
        note = (request.form.get("note") or "").strip()
        from mind_universe import character_mind as _cm
        enterable = tuple(d for d in _cm.ARC_DIMENSIONS if d != "KNOWLEDGE")
        if not (scene_ref and value) or dimension not in enterable:
            return render_template("error.html", title="Incomplete observation",
                                   detail="An observation needs a scene, one of %s, and what you observed. "
                                          "KNOWLEDGE is not entered here: MIND derives it from recorded "
                                          "acquisitions, and accepting a typed knowledge state would let an "
                                          "assertion overwrite evidence." % ", ".join(enterable)), 400
        ev, pv = _operator_evidence(P, "character observation recorded by the operator")
        try:
            P.character.observe(character_id, scene_ref, dimension, value, ev, pv, note=note)
        except Exception as e:
            return render_template("error.html", title="Observation refused",
                                   detail="%s: %s" % (type(e).__name__, e)), 422
        return redirect(url_for("character_detail", project_id=project_id, character_id=character_id))

    @app.get("/projects/<project_id>/secrets")
    def secrets(project_id):
        """MU-SECRET-01: the secrets subsystem was built and exercised only by the demo fixture — no surface
        ever showed it, so every demo project carried invisible secret data."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        return render_template("secrets.html", project=rec, view=q.secrets_view(_platform(rec)))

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
        except (FilmMindError, UnknownEntity):   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason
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
        return render_template("briefing.html", project=rec, brief=q.executive_briefing(P),
                               founder=q.founder_decision_brief(P))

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
        except (FilmMindError, UnknownEntity):   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason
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

    @app.post("/projects/<project_id>/shotlist")
    def import_shotlist(project_id):
        """Import a CSV shot list (MU-PRODUCTION-01 Step 2). The filmmaker DECLARES which column means what;
        MIND never guesses a header. Rows naming an unregistered scene are refused, not invented."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        f = request.files.get("shotlist")
        if not f or not f.filename:
            return render_template("error.html", title="No file selected",
                                   detail="Choose a CSV shot list to import."), 400
        if os.path.splitext(f.filename)[1].lower() != ".csv":
            return render_template("error.html", title="Unsupported file type",
                                   detail="Shot lists are imported as CSV (.csv) only."), 400
        mapping = {}
        for field in ("scene", "label", "size", "movement", "subjects"):
            col = (request.form.get("col_" + field) or "").strip()
            if col:
                mapping[field] = col
        missing = [k for k in ("scene", "label") if k not in mapping]
        if missing:
            return render_template("error.html", title="Column mapping required",
                                   detail="Tell MIND which columns hold %s. Columns are never guessed from "
                                          "their headers — a wrong guess would silently attach shots to the "
                                          "wrong scenes." % " and ".join(missing)), 400
        try:
            raw = f.read().decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            return render_template("error.html", title="Shot list is not valid UTF-8",
                                   detail="The file could not be decoded as UTF-8. Nothing was imported."), 400
        import csv as _csv
        try:
            headers = next(_csv.reader(io.StringIO(raw)), [])
        except _csv.Error as e:   # MIND-NEXT-02 census item 6: a file the CSV reader cannot parse is refused with THAT reason,
            return render_template("error.html", title="Shot list could not be read as CSV",   # not shown as 'columns: (none)'
                                   detail="%s. Nothing was imported." % e), 400
        row_count = max(0, raw.count("\n") - 1)
        if row_count > MAX_SHOTLIST_ROWS:
            return render_template("error.html", title="Shot list too large",
                                   detail="This file has about %d rows; MIND accepts up to %d in one import. "
                                          "The limit is on ROW COUNT, not file size: each shot is written "
                                          "durably, so a very long list takes disproportionately long and "
                                          "would appear to hang. Split it and import in parts — nothing was "
                                          "imported." % (row_count, MAX_SHOTLIST_ROWS)), 413
        missing_cols = [c for c in mapping.values() if c not in headers]
        if missing_cols:
            return render_template("error.html", title="Declared column not found",
                                   detail="You mapped %s, but the file's columns are: %s. Nothing was "
                                          "imported — a silent empty import would look like success."
                                          % (", ".join(repr(c) for c in missing_cols),
                                             ", ".join(repr(h) for h in headers) or "(none)")), 400
        P = _platform(rec)
        try:
            report = ingest_shotlist.ShotlistIngestor(P.universe, P.film, P.camera, P.audit,
                                                      evidence_registry=P.evidence).ingest(
                raw, name=f.filename, mapping=mapping)
        except ingest_shotlist.ShotlistIngestError as e:
            return render_template("error.html", title="Shot list refused", detail=str(e)), 400
        registry.record_shotlist(project_id, {"name": f.filename, "shots": report["shots"],
                                              "rows": report["rows"],
                                              "unparsed": len(report["unparsed"]),
                                              "unmapped_columns": report["unmapped_columns"],
                                              "report": report})
        return redirect(url_for("production_desk", project_id=project_id))

    @app.get("/connections")
    def connections_status():
        """MU-CONNECT-01: what is connected, what is not, and exactly what to supply for each. Shows no
        secrets and no adapter internals."""
        return render_template("connections.html", conn=connections.status(),
                               contracts=connections.CONTRACTS)

    @app.get("/projects/<project_id>/ask")
    def ask_form(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        return render_template("ask.html", project=rec, question=None, answer=None, why=None)

    @app.post("/projects/<project_id>/ask")
    def ask_question(project_id):
        """MU-ASK-01: the natural-language layer, reachable from the browser. It was CLI-only, so a filmmaker
        working in the workstation could not ask MIND anything.

        The workstation depends on mind_language; mind_language depends on the engine. The ENGINE still does
        not depend on either — separability is asserted by a test."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        question = (request.form.get("question") or "").strip()
        if not question:
            return render_template("ask.html", project=rec, question=None, answer=None, why=None)
        if len(question) > 2000:
            return render_template("error.html", title="Question too long",
                                   detail="Questions are limited to 2000 characters."), 400
        P = _platform(rec)
        # MU-CONNECT-01: use the Founder-configured provider if one is connected, else the NullProvider.
        # Either way the provider may ONLY route and select phrasing — it can never author a fact.
        provider, conn = connections.model_provider()
        answer = nl.ask(P, question, provider)
        why = explain.explain(P, answer) if request.form.get("why") else None
        return render_template("ask.html", project=rec, question=question, answer=answer, why=why)

    @app.get("/projects/<project_id>/self-knowledge")
    def self_knowledge(project_id):
        """MU-META-01: what MIND knows about its OWN records. The Meta-Mind (meta1/2/3) was entirely
        unreachable from the product until now."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        return render_template("self_knowledge.html", project=rec, me=q.self_knowledge_view(_platform(rec)))

    @app.get("/projects/<project_id>/production")
    def production_desk(project_id):
        """MU-PRODUCTION-01 Step 1. Read-only surface over engines that already work but were unreachable:
        continuity, frictions, formally-proven contradiction sets, decisions, and blast radius."""
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        node = request.args.get("blast")
        from mind_universe import production_mind as _pm
        subjects = q.character_catalogue(P) + q.object_catalogue(P)
        return render_template("production.html", project=rec, prod=q.production_view(P),
                               shotlist=q.shotlist_view(P, rec), coverage=q.coverage_view(P),
                               blast=q.blast_radius_view(P, node) if node else None, blast_node=node,
                               friction_domains=_pm.FRICTION_DOMAINS, formal_domains=_pm.FORMAL_DOMAINS,
                               subjects=subjects)

    @app.get("/projects/<project_id>/sound")
    def sound_desk(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        from mind_universe import editorial_mind as _em
        return render_template("sound.html", project=rec, sound=q.sound_view(P),
                               clearance_states=_em.CLEARANCE)

    # ---- Setup & Payoff Desk (§002/§003) ----
    @app.get("/projects/<project_id>/setup-payoff")
    def setup_payoff(project_id):
        try:
            rec = registry.get(project_id)
        except ProjectError:
            abort(404)
        P = _platform(rec)
        return render_template("setup_payoff.html", project=rec, sp=q.setup_payoff_view(P, rec))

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
        except (FilmMindError, UnknownEntity):   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason
            abort(404)
        return render_template("story_thread.html", project=rec, thread=q.story_thread_view(P, subject, predicate, value))

    return app
