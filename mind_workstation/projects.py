"""MU-WORKSTATION-01 project registry.

A "project" is bookkeeping only: an id, a display name, the source filename/format, and where its runtime
root lives on disk. It holds zero derived intelligence and duplicates no reasoning (§004, §069) — every real
answer about a project comes from opening its MindPlatform and asking the engines, never from this manifest.

Persistence is genuine, not ad hoc: MindPlatform's own IsolatedRuntimeRoot already durably persists every
engine's state as JSON under the runtime root (this has been true, and tested, throughout the whole Mind
programme). A project's runtime root IS that persistence; this module only remembers which root belongs to
which project so "recent projects" and "open project" are real, not runtime-only.
"""
import json
import os
import re
import time
import uuid

WORKSTATION_HOME_ENV = "MIND_WORKSTATION_HOME"
DEFAULT_HOME = os.path.expanduser("~/.mind_workstation")


class ProjectError(Exception):
    pass


def workstation_home():
    """Resolved fresh on every call so tests can isolate via the env var without import-time caching."""
    return os.environ.get(WORKSTATION_HOME_ENV) or DEFAULT_HOME


def _slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return s[:40] or "project"


class ProjectRegistry:
    """Reads/writes projects.json under the workstation home. Every method re-resolves the home directory
    (never caches it at construction) so a test overriding MIND_WORKSTATION_HOME mid-run is honored."""

    def _home(self):
        home = workstation_home()
        os.makedirs(home, exist_ok=True)
        os.makedirs(os.path.join(home, "projects"), exist_ok=True)
        return home

    def _manifest_path(self):
        return os.path.join(self._home(), "projects.json")

    def _load(self):
        p = self._manifest_path()
        if not os.path.exists(p):
            return {}
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def _save(self, data):
        p = self._manifest_path()
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
        os.replace(tmp, p)   # atomic on the same filesystem: never a partially-written manifest

    def list_projects(self):
        data = self._load()
        return sorted(data.values(), key=lambda p: p["created_at"], reverse=True)

    def get(self, project_id):
        data = self._load()
        if project_id not in data:
            raise ProjectError("no such project %r" % project_id)
        return dict(data[project_id])

    def record_draft_transition(self, project_id, transition):
        """Record the outcome of a draft supersession against the project (workstation bookkeeping, never
        canon). The carry-forward decision must be computed at import time — the 'before' snapshot cannot be
        recovered afterwards — so the result is stored here for the draft surface to display."""
        data = self._load()
        if project_id not in data:
            raise ProjectError("no such project: %r" % project_id)
        rec = data[project_id]
        rec.setdefault("draft_transitions", []).append(transition)
        self._save(data)
        return dict(rec)

    def record_ingest_observations(self, project_id, entry):
        """MIND-NEXT-01 slice 3: keep what the screenplay ingest observed but did NOT turn into canon — the
        all-caps blocks it declined to treat as speakers (with the parser's own reason) and the text it
        classified as signage — so the operator can see them after the transient report is gone. Workstation
        bookkeeping, OBSERVATION, never canon; replaced whole on every import so it always describes the
        current source version."""
        data = self._load()
        if project_id not in data:
            raise ProjectError("no such project: %r" % project_id)
        data[project_id]["ingest_observations"] = entry
        self._save(data)
        return dict(entry)

    def record_shotlist(self, project_id, entry):
        """Record a shot-list import against the project (workstation bookkeeping, never canon). The shots
        themselves live in the camera engine; this keeps what was imported, what was refused and which
        columns went unmapped, so the production desk can report it honestly."""
        data = self._load()
        if project_id not in data:
            raise ProjectError("no such project: %r" % project_id)
        rec = data[project_id]
        rec.setdefault("shotlists", []).append(entry)
        self._save(data)
        return dict(rec)

    def create(self, name, source_filename, fmt):
        project_id = "%s-%s" % (_slug(name), uuid.uuid4().hex[:8])
        runtime_root = os.path.join(self._home(), "projects", project_id)
        rec = {"project_id": project_id, "name": name or source_filename, "source_filename": source_filename,
              "format": fmt, "runtime_root": runtime_root, "created_at": time.time()}
        data = self._load()
        data[project_id] = rec
        self._save(data)
        return dict(rec)
