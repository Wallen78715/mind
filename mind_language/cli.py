"""MU-MODEL-01 Step 2 — CLI surface for the governed natural-language layer.

A real way a human can use MIND's NL layer today, with no model configured:

    python3 -m mind_language.cli --demo "what does Alex know?"
    python3 -m mind_language.cli --demo "what does Alex know?" --why
    python3 -m mind_language.cli --project <project_id> "who knows what at scene S1?"

stdlib only (argparse); no new framework, no network, no model. Facts are the deterministic engine's.
"""
import argparse
import os
import sys
import tempfile

from mind_language.nl import ask
from mind_language import explain as EX
from mind_language.provider import NullProvider


def _load_platform(args):
    from mind_universe.platform import MindPlatform
    if args.demo:
        os.environ.setdefault("MIND_WORKSTATION_HOME", tempfile.mkdtemp(prefix="mind-cli-demo-"))
        from mind_workstation.projects import ProjectRegistry
        from mind_workstation.demo import build_demo_project
        rec = build_demo_project(ProjectRegistry())
        return MindPlatform(rec["runtime_root"], rec["project_id"])
    if args.project:
        from mind_workstation.projects import ProjectRegistry, ProjectError
        try:
            rec = ProjectRegistry().get(args.project)
        except ProjectError:
            print("No such project: %s" % args.project, file=sys.stderr)
            sys.exit(2)
        return MindPlatform(rec["runtime_root"], rec["project_id"])
    print("Specify --demo or --project <id>.", file=sys.stderr)
    sys.exit(2)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mind-ask", description="Ask MIND a question in natural language (no model required).")
    ap.add_argument("question", help="the natural-language question, in quotes")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--demo", action="store_true", help="use the built-in synthetic demo project")
    g.add_argument("--project", help="an existing project id under the workstation home")
    ap.add_argument("--why", action="store_true", help="also print how MIND reached the answer (the evidence)")
    ap.add_argument("--provenance", action="store_true", help="print the provenance record")
    a = ap.parse_args(argv)

    P = _load_platform(a)
    answer = ask(P, a.question, NullProvider())
    print(answer.prose)
    if a.why:
        print()
        print(EX.explain(P, answer))
    if a.provenance:
        print()
        print("provenance:", answer.provenance)
    # exit code communicates honest understanding without being a crash
    sys.exit(0 if answer.understood else 1)


if __name__ == "__main__":
    main()
