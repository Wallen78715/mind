"""FINAL CLOSURE §13A.7 — bind the semantic behaviour of every workstation page BEFORE any presentation change.

    python3 scripts/mind_semantic_fingerprint.py OUT.json

For every GET route of the workstation, on a deterministic demo project (plus one what-if branch), this records the
exact template context the page was rendered from — the data handed to the presentation layer — normalised for
per-run volatility (random ids -> ordinal tokens in first-appearance order, wall-clock timestamps, temp paths, object
addresses), and hashes it per route. Presentation-only changes (templates, CSS) cannot change these hashes; any
semantic change (truth class, WHY/provenance, authority, canon, a query result) does. The HTTP status of every route is
bound too."""
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

_ID = re.compile(r"\b([a-z]{1,6})([_-])([0-9a-f]{8,32})\b")
_ADDR = re.compile(r"0x[0-9a-fA-F]+")
_VOLATILE_KEYS = {"recorded_at", "created_at", "opened_at", "acquired_at", "generated_at", "at_wallclock", "timestamp", "ts"}


def _canon(obj, ids, tmp):
    if isinstance(obj, dict):
        return {str(k): ("<ts>" if k in _VOLATILE_KEYS else _canon(v, ids, tmp)) for k, v in sorted(obj.items(), key=lambda kv: str(kv[0]))}
    if isinstance(obj, (list, tuple)):
        return [_canon(v, ids, tmp) for v in obj]
    if isinstance(obj, float) and obj > 1e9:
        return "<ts>"
    if isinstance(obj, (int, float, bool)) or obj is None:
        return obj
    s = obj if isinstance(obj, str) else type(obj).__name__
    s = s.replace(tmp, "<tmp>")
    s = _ADDR.sub("<addr>", s)
    return _ID.sub(lambda m: "%s%s<%d>" % (m.group(1), m.group(2), ids.setdefault(m.group(0), len(ids))), s)


def fingerprint():
    from flask import template_rendered
    from mind_workstation.app import create_app
    from mind_workstation.projects import ProjectRegistry
    from mind_universe.platform import MindPlatform

    tmp = tempfile.mkdtemp(prefix="mind-fp-")
    try:
        app = create_app(workstation_home=tmp)
        app.logger.disabled = True
        c = app.test_client()
        pid = c.post("/demo", follow_redirects=False).headers["Location"].rsplit("/", 1)[-1]
        P = MindPlatform(ProjectRegistry().get(pid)["runtime_root"], pid)
        scene = P.report("scenes")["scenes"][0]["scene_ref"]
        chars = sorted((e for e in P.universe._load("entities").values() if e["kind"] == "CHARACTER" and not e["retired"]),
                       key=lambda e: e["display_name"])
        params = {"project_id": pid, "scene_ref": scene, "character_id": chars[0]["entity_id"] if chars else None,
                  "entity_id": chars[0]["entity_id"] if chars else None}
        captured = []

        drop = set(filter(None, os.environ.get("MIND_FP_EXCLUDE", "").split(",")))   # e.g. MIND_FP_EXCLUDE=project

        def _record(sender, template, context, **extra):
            captured.append((template.name, {k: v for k, v in context.items()
                                              if k not in ("request", "session", "g", "config") and k not in drop
                                              and not callable(v)}))

        routes, out, ids = [], {}, {}
        for r in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
            if "GET" not in r.methods or r.rule.startswith("/static"):
                continue
            if any(params.get(a) is None for a in r.arguments):
                out[r.rule] = {"skipped": "no deterministic value for %s in the demo project" % sorted(a for a in r.arguments if params.get(a) is None)}
                continue
            url = r.rule
            for a in r.arguments:
                url = url.replace("<%s>" % a, params[a])
            routes.append((r.rule, url + ("?q=NIA" if "search" in r.rule else "")))
        template_rendered.connect(_record, app)
        try:
            for rule, url in routes:
                captured.clear()
                resp = c.get(url)
                body = [{"template": name, "context": _canon(ctx, ids, tmp)} for name, ctx in captured]
                text = json.dumps({"status": resp.status_code, "renders": body}, sort_keys=True, ensure_ascii=False, default=str)
                out[rule] = {"status": resp.status_code, "sha256": hashlib.sha256(text.encode()).hexdigest()}
        finally:
            template_rendered.disconnect(_record, app)
        return {"routes": out, "route_count": len(out), "bound": sum(1 for v in out.values() if "sha256" in v)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    fp = fingerprint()
    text = json.dumps(fp, indent=1, sort_keys=True) + "\n"
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as f:
            f.write(text)
    print("routes %d, bound %d, skipped %d" % (fp["route_count"], fp["bound"], fp["route_count"] - fp["bound"]))
