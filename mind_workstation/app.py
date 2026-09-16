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
from mind_workstation.projects import ProjectError, ProjectRegistry

SUPPORTED_FORMATS = {".fountain": "fountain", ".txt": "fountain", ".fdx": "finaldraft"}
MAX_UPLOAD_BYTES = 16 * 1024 * 1024   # HTTP-layer guard; the canonical ingestors enforce their own limits too


def create_app(workstation_home=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
    if workstation_home is not None:
        os.environ["MIND_WORKSTATION_HOME"] = workstation_home
    registry = ProjectRegistry()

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

    return app
