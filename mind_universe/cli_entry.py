"""Console entry point `mu` (installed by pyproject). Wraps scripts/mu_cli.py semantics plus platform commands."""
import argparse
import json
import sys


def main(argv=None):
    from .platform import MindPlatform, PLATFORM_API_VERSION
    ap = argparse.ArgumentParser(prog="mu", description="Cinematic Mind platform (builder candidate; every result carries a truth label)")
    ap.add_argument("--root", help="runtime root directory")
    ap.add_argument("--universe", help="universe id")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("version")
    sub.add_parser("surface")
    sub.add_parser("doctor")
    p = sub.add_parser("validate"); p.add_argument("--kind", required=True, choices=["bridge-request", "bridge-response", "hz-output"])
    p.add_argument("--file", required=True, help="path to a JSON file holding the message to check")
    p = sub.add_parser("ingest"); p.add_argument("--file", required=True); p.add_argument("--format", default="fountain"); p.add_argument("--name", default=None)
    p.add_argument("--map", action="append", default=[], metavar="FIELD=COLUMN",
                   help="declared column mapping for tabular formats (e.g. --map scene=Scene --map label=Shot); never guessed")
    p = sub.add_parser("source"); p.add_argument("--id", required=True); p.add_argument("--kind", required=True); p.add_argument("--version", required=True); p.add_argument("--by", required=True); p.add_argument("--family", action="store_true")
    p = sub.add_parser("anchor"); p.add_argument("--scene", required=True); p.add_argument("--time", required=True, type=float); p.add_argument("--evidence", required=True); p.add_argument("--supersede", action="store_true")
    p = sub.add_parser("report"); p.add_argument("--kind", required=True); p.add_argument("--character-id", default=None); p.add_argument("--scene", default=None)
    p = sub.add_parser("resolve"); p.add_argument("--evidence", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "version":
        print(json.dumps({"PLATFORM_API_VERSION": PLATFORM_API_VERSION, "truth": "OBSERVATION"})); return 0
    if a.cmd == "surface":
        print(json.dumps(MindPlatform.surface(), indent=1, sort_keys=True)); return 0
    if a.cmd == "validate":
        try:
            with open(a.file, "r", encoding="utf-8") as fh:
                obj = json.load(fh)
        except (OSError, json.JSONDecodeError) as e:
            print(json.dumps({"refused": type(e).__name__, "detail": str(e), "truth": "UNKNOWN"})); return 2
        fn = {"bridge-request": MindPlatform.validate_bridge_request, "bridge-response": MindPlatform.validate_bridge_response,
              "hz-output": MindPlatform.validate_hz_output}[a.kind]
        out = fn(obj)
        print(json.dumps(out, indent=1, sort_keys=True)); return 0 if out["valid"] else 1
    if not a.root or not a.universe:
        print(json.dumps({"error": "--root and --universe are required", "truth": "UNKNOWN"})); return 2
    try:
        P = MindPlatform(a.root, a.universe)
        if a.cmd == "doctor":
            out = P.doctor()
        elif a.cmd == "ingest":
            with open(a.file, "r", encoding="utf-8") as fh:
                options = {}
                if a.map:
                    mapping = {}
                    for item in a.map:
                        if "=" not in item:
                            print(json.dumps({"refused": "malformed --map %r; use FIELD=COLUMN" % item, "truth": "UNKNOWN"})); return 2
                        k, v = item.split("=", 1)
                        mapping[k.strip()] = v.strip()
                    options["mapping"] = mapping
                out = P.ingest(fh.read(), fmt=a.format, name=a.name, **options)
        elif a.cmd == "source":
            out = P.register_source(a.id, a.kind, a.version, a.by, family_prefix=a.family)
        elif a.cmd == "anchor":
            out = P.anchor(a.scene, a.time, a.evidence, supersede=a.supersede)
        elif a.cmd == "report":
            kw = {}
            if a.character_id: kw["character_id"] = a.character_id
            if a.scene: kw["scene_ref"] = a.scene
            out = P.report(a.kind, **kw)
        elif a.cmd == "resolve":
            out = P.resolve_evidence(a.evidence)
        rc = 0 if not out.get("error") and not out.get("refused") else 2
    except Exception as e:  # engine refusals are reported, never hidden
        out = {"refused": type(e).__name__, "detail": str(e), "truth": "UNKNOWN"}; rc = 3
    print(json.dumps(out, indent=1, sort_keys=True, default=str))
    return rc


if __name__ == "__main__":
    sys.exit(main())
