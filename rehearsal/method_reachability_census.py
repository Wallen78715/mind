#!/usr/bin/env python3
"""MU-REHEARSAL-02 — §035 method-level disconnected-machinery census.

mu_census.py answers "is this FILE imported anywhere" (module-level). This answers the sharper question:
"is this SPECIFIC PUBLIC METHOD ever called from the test suite at all" (method-level) — the exact blind spot
that let MU-D31 and MU-D32 sit unnoticed, since both engines had ordinary-looking test files, just none of
their tests happened to call the two affected methods in a way that exposed the staleness bug.

A method with zero call-sites is a CANDIDATE, not a confirmed defect or confirmed dead code — it may be
exercised indirectly (called by another product method that IS tested), or it may genuinely be untested. This
script only narrows where to look next; it does not conclude anything on its own.
"""
import ast
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE_FILES = [
    "mind_universe/universe.py", "mind_universe/knowledge.py", "mind_universe/film_mind.py",
    "mind_universe/character_mind.py", "mind_universe/causality.py", "mind_universe/staging_mind.py",
    "mind_universe/camera_mind.py", "mind_universe/editorial_mind.py", "mind_universe/production_mind.py",
    "mind_universe/cross_checks.py", "mind_universe/decision_mind.py", "mind_universe/meta_mind.py",
    "mind_universe/meta_mind2.py", "mind_universe/meta_mind3.py", "mind_universe/frontier_lab.py",
    "mind_universe/evidence.py", "mind_universe/ingest.py", "mind_universe/ingest_finaldraft.py",
    "mind_universe/ingest_shotlist.py", "mind_universe/platform.py",
]


def public_methods(path):
    tree = ast.parse(open(os.path.join(REPO, path), encoding="utf-8").read())
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and not item.name.startswith("_"):
                    out.append((node.name, item.name))
    return out


def all_test_source():
    chunks = []
    for root, _, files in os.walk(os.path.join(REPO, "tests")):
        for f in files:
            if f.endswith(".py"):
                chunks.append(open(os.path.join(root, f), encoding="utf-8").read())
    return "\n".join(chunks)


def main():
    test_src = all_test_source()
    rows = []
    for path in ENGINE_FILES:
        for cls, method in public_methods(path):
            needle = "." + method + "("
            called = needle in test_src
            rows.append({"file": path, "class": cls, "method": method, "called_directly_in_tests": called})
    never_called = [r for r in rows if not r["called_directly_in_tests"]]
    return rows, never_called


if __name__ == "__main__":
    rows, never_called = main()
    print("total public engine methods:", len(rows))
    print("candidates with ZERO direct test call-sites:", len(never_called))
    for r in never_called:
        print(" -", r["file"], r["class"] + "." + r["method"])
