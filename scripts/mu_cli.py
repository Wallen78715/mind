#!/usr/bin/env python3
"""MU operator CLI — use the Mind without writing Python. Wraps existing engines only.

    mu_cli.py init      --root R --universe U [--project P]
    mu_cli.py source    --root R --universe U --id ID --kind KIND --version V --by WHO [--family] [--description D]
    mu_cli.py ingest    --root R --universe U --file screenplay.fountain [--name NAME]
    mu_cli.py anchor    --root R --universe U --scene S3 --time 12.5 --evidence ID --source-id SRC [--supersede] [--reason R]
    mu_cli.py report    --root R --universe U --kind scenes|characters|lines|sources|clock|audience-lead|knowledge-audit|evidence-audit|epistemic-audit [--character NAME] [--scene S]
    mu_cli.py resolve   --root R --universe U --evidence ID

Every command prints JSON with truth labels. Writes happen only through the engines'
own laws (provenance required, ambiguous names never resolved, anchors need evidence,
canon untouched). The CLI never reads or writes the CAPTAIN namespace.
"""
import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def _stack(root, uid):
    from captain_mind.audit import AuditLedger
    from mind_universe import character_mind as cm, cross_checks as xc, evidence as ev, film_mind as fm
    from mind_universe import ingest as ig, knowledge as kn, meta_mind as mm, runtime_root as rr, universe as uv
    rroot = rr.IsolatedRuntimeRoot(root)
    audit = AuditLedger(os.path.join(rroot.subdir("_audit"), "audit.jsonl"))
    u = uv.Universe(rroot.path, uid, audit)
    k = kn.KnowledgeEngine(rroot.path, u, audit)
    f = fm.FilmMind(rroot.path, u, k, audit)
    c = cm.CharacterMind(rroot.path, u, k, f, audit)
    e = ev.EvidenceRegistry(rroot.path, u, audit)
    m = mm.MetaMind(rroot.path, u, audit)
    ing = ig.FountainIngestor(u, f, c, audit, meta=m, evidence_registry=e)
    x = xc.CrossChecks(u, k, f, c)
    return {"root": rroot, "audit": audit, "u": u, "k": k, "f": f, "c": c, "e": e, "m": m, "ing": ing, "x": x}


def _prov(source_id, version, uid, derivation):
    from mind_universe.epistemic import make_provenance
    return make_provenance(source_id, "NOTES", uid, version, derivation)


def _resolve_character(S, name):
    r = S["u"].resolve_name(name)
    if r["resolution"] == "UNIQUE":
        return r["candidates"][0], None
    return None, {"error": "character %s is %s" % (name, r["resolution"]), "candidates": r["candidates"], "truth": "UNKNOWN"}


def cmd_init(a):
    S = _stack(a.root, a.universe)
    if a.project:
        S["u"].meta["project_id"] = a.project
        S["u"].store.write_json(S["u"].FILES["meta"], S["u"].meta)
    return {"root": S["root"].path, "universe": S["u"].summary(), "truth": "OBSERVATION"}


def cmd_source(a):
    S = _stack(a.root, a.universe)
    rec = S["e"].register_source(a.id, a.kind, a.version, a.by, description=a.description or "", family_prefix=a.family)
    return {"registered": rec, "truth": "OBSERVATION"}


def cmd_ingest(a):
    S = _stack(a.root, a.universe)
    with open(a.file, "r", encoding="utf-8") as fh:
        text = fh.read()
    rep = S["ing"].ingest(text, name=a.name or os.path.basename(a.file))
    rep["unparsed_count"] = len(rep.get("unparsed", []))
    rep["ambiguous_count"] = len(rep.get("ambiguous_names", []))
    return rep


def cmd_anchor(a):
    S = _stack(a.root, a.universe)
    res = S["e"].resolve(a.evidence)
    if res["status"] != "RESOLVED":
        return {"refused": "evidence id does not resolve; register its source first", "resolution": res, "truth": "UNKNOWN"}
    pv = _prov(a.source_id or res["source_id"], res["version"], a.universe, "story-time anchor")
    sc = S["f"].anchor_story_time(a.scene, float(a.time), a.evidence, pv, reason=a.reason or "", supersede=a.supersede)
    return {"scene_ref": sc["scene_ref"], "story_time": sc["story_time"], "history": sc.get("story_time_history", []),
            "truth": "OBSERVATION"}


def cmd_resolve(a):
    S = _stack(a.root, a.universe)
    return S["e"].resolve(a.evidence)


def cmd_report(a):
    S = _stack(a.root, a.universe)
    kind = a.kind
    if kind == "scenes":
        scenes = sorted(S["f"]._load("scenes").values(), key=lambda s: s["screen_order"])
        return {"scenes": [{"scene_ref": s["scene_ref"], "screen_order": s["screen_order"], "story_time": s["story_time"],
                            "heading": s.get("heading"), "characters": s["characters"], "status": s.get("status", "LIVE"),
                            "truth": s["truth"], "ownership": s["ownership"]} for s in scenes], "truth": "DERIVED_VIEW"}
    if kind == "characters":
        ents = [e for e in S["u"]._load("entities").values() if e["kind"] == "CHARACTER"]
        return {"characters": [{"entity_id": e["entity_id"], "display_name": e["display_name"], "aliases": e["aliases"],
                                "derivation": (e.get("provenance") or {}).get("derivation"),          # MIND-NEXT-01 slice 2
                                "alias_kinds": e.get("alias_kinds") or {}, "alias_evidence": e.get("alias_evidence") or {}}
                               for e in ents],
                "truth": "OBSERVATION"}
    if kind == "lines":
        lines = sorted(S["c"]._load("dialogue").values(), key=lambda l: (l["screen_order"], l["recorded_at"]))
        names = {e["entity_id"]: e["display_name"] for e in S["u"]._load("entities").values()}
        return {"lines": [{"scene_ref": l["scene_ref"], "character": names.get(l["character"], l["character"]), "text": l["text"],
                           "evidence": l["evidence_ids"], "truth": l["truth"]} for l in lines], "truth": "OBSERVATION"}
    if kind == "sources":
        return S["e"].sources()
    if kind == "clock":
        return S["x"].heading_clock_consistency()
    if kind == "audience-lead":
        if not a.character or not a.scene:
            return {"error": "--character and --scene required", "truth": "UNKNOWN"}
        cid, err = _resolve_character(S, a.character)
        return err or S["x"].audience_lead(cid, a.scene)
    if kind == "knowledge-audit":
        if not a.scene:
            return {"error": "--scene required", "truth": "UNKNOWN"}
        return S["x"].scene_knowledge_audit(a.scene)
    if kind == "evidence-audit":
        return S["e"].audit_records(S["m"]._iter_records())
    if kind == "epistemic-audit":
        return S["m"].epistemic_audit(evidence_registry=S["e"])
    return {"error": "unknown report kind %s" % kind, "truth": "UNKNOWN"}


def main(argv=None):
    ap = argparse.ArgumentParser(description="MU operator CLI (wraps existing engines; never bypasses their laws)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--root", required=True)
        p.add_argument("--universe", required=True)

    p = sub.add_parser("init"); common(p); p.add_argument("--project", default=None); p.set_defaults(fn=cmd_init)
    p = sub.add_parser("source"); common(p)
    p.add_argument("--id", required=True); p.add_argument("--kind", required=True); p.add_argument("--version", required=True)
    p.add_argument("--by", required=True); p.add_argument("--family", action="store_true"); p.add_argument("--description", default="")
    p.set_defaults(fn=cmd_source)
    p = sub.add_parser("ingest"); common(p); p.add_argument("--file", required=True); p.add_argument("--name", default=None); p.set_defaults(fn=cmd_ingest)
    p = sub.add_parser("anchor"); common(p)
    p.add_argument("--scene", required=True); p.add_argument("--time", required=True); p.add_argument("--evidence", required=True)
    p.add_argument("--source-id", default=None); p.add_argument("--supersede", action="store_true"); p.add_argument("--reason", default="")
    p.set_defaults(fn=cmd_anchor)
    p = sub.add_parser("report"); common(p); p.add_argument("--kind", required=True); p.add_argument("--character", default=None); p.add_argument("--scene", default=None); p.set_defaults(fn=cmd_report)
    p = sub.add_parser("resolve"); common(p); p.add_argument("--evidence", required=True); p.set_defaults(fn=cmd_resolve)
    a = ap.parse_args(argv)
    try:
        out = a.fn(a)
        rc = 0 if not out.get("error") and not out.get("refused") else 2
    except Exception as e:  # engine refusals are reported, never swallowed into a fake success
        out = {"refused": type(e).__name__, "detail": str(e), "truth": "UNKNOWN"}
        rc = 3
    print(json.dumps(out, indent=1, sort_keys=True, default=str))
    return rc


if __name__ == "__main__":
    sys.exit(main())
