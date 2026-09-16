#!/usr/bin/env python3
"""MU-MEGA Wave A — total system census by machine introspection (AST + imports + git).

    python3 scripts/mu_census.py [--json mega/MU-MEGA-SYSTEM-CENSUS.json]

Population sources are independent of any registry the product maintains:
  * the git-tracked file list (not a hand-written manifest)
  * Python AST of every tracked .py file (classes, functions, methods, imports)
  * store filenames discovered as FILES/FILE/DRAFTS_FILE class attributes and string
    literals ending in .json inside engine modules
  * unittest discovery counts (tests/), *_MUTATIONS lists in the harness
  * import graph: which modules are imported by tests / by other modules / by nothing
Documentation is inventoried but never used as the population.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def tracked_files():
    out = subprocess.check_output(["git", "-C", REPO, "ls-files"], text=True).split()
    return sorted(out)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def module_name(rel):
    return rel[:-3].replace("/", ".")


def analyse(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        src = f.read()
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return {"error": "syntax: %s" % e}
    classes, functions, imports, stores, enums = [], [], [], set(), {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            methods = [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
            public = [m for m in methods if not m.startswith("_")]
            classes.append({"name": node.name, "methods": len(methods), "public_methods": public})
            for n in node.body:
                if isinstance(n, ast.Assign):
                    for t in n.targets:
                        if isinstance(t, ast.Name) and t.id in ("FILES", "FILE", "DRAFTS_FILE"):
                            for s in ast.walk(n.value):
                                if isinstance(s, ast.Constant) and isinstance(s.value, str) and s.value.endswith(".json"):
                                    stores.add(s.value)
        elif isinstance(node, ast.FunctionDef):
            functions.append(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.Import):
                imports += [a.name for a in node.names]
            else:
                mod = node.module or ""
                base = (("." * node.level) + mod) if node.level else mod
                imports.append(base)
                imports += [base + "." + al.name for al in node.names]   # `from pkg import module` reaches pkg.module
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id.isupper() and isinstance(node.value, ast.Tuple):
                    vals = [e.value for e in node.value.elts if isinstance(e, ast.Constant)]
                    if vals and all(isinstance(v, str) for v in vals):
                        enums[t.id] = vals
    return {"classes": classes, "functions": functions, "imports": sorted(set(imports)), "stores": sorted(stores),
            "enums": enums, "lines": src.count("\n") + 1, "sha256": sha(os.path.join(REPO, rel))[:16]}


def test_counts():
    out = {}
    for rel in tracked_files():
        if rel.startswith("tests/") and rel.endswith(".py"):
            with open(os.path.join(REPO, rel), encoding="utf-8") as f:
                out[rel] = len(re.findall(r"^\s+def test_", f.read(), re.M))
    return out


def mutation_lists():
    import importlib.util
    spec = importlib.util.spec_from_file_location("mu_mutation_census", os.path.join(REPO, "scripts", "mu_mutation.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    lists = {}
    for a in sorted(dir(mod)):
        v = getattr(mod, a)
        if a.endswith("_MUTATIONS") and isinstance(v, list):
            lists[a] = {"count": len(v), "targets": sorted({m[1] for m in v if isinstance(m, tuple) and len(m) == 5}),
                        "families": sorted({m[4] for m in v if isinstance(m, tuple) and len(m) == 5})}
    inherited = mod.load_inherited() if hasattr(mod, "load_inherited") else []
    return lists, len(inherited)


def import_graph(modules):
    """who imports whom, resolved to tracked module names."""
    graph = {}
    for rel, info in modules.items():
        mn = module_name(rel)
        deps = set()
        for imp in info.get("imports", []):
            if imp.startswith("."):
                pkg = mn.rsplit(".", 1)[0]
                cand = pkg + "." + imp.lstrip(".")
                deps.add(cand)
            else:
                deps.add(imp)
        graph[mn] = sorted(d for d in deps if any(d == module_name(r) or d.startswith(module_name(r) + ".") for r in modules))
    return graph


def compute_reachability(product, tests, imported_by, repo):
    """For each product module: who imports it (by category), and whether its dotted module name is
    referenced as a quoted string literal in a test file — evidence of dynamic invocation (subprocess
    `-m <dotted.module>`, `importlib.util.spec_from_file_location`), neither of which produces an ast.Import
    node, so static analysis alone would miscount such a module as dead (MU-D20 was exactly this class of
    false negative in a sibling tool: the harness's reachability probe). Honest and hedged either way: the
    field stays named "candidate", and the evidence for NOT flagging one is recorded, not just assumed."""
    reach = {}
    for rel in product:
        mn = module_name(rel)
        by = imported_by.get(mn, set())
        needle = '"%s"' % mn
        dyn_in = []
        for t in tests:
            with open(os.path.join(repo, t), encoding="utf-8") as fh:
                if needle in fh.read():
                    dyn_in.append(t)
        dyn_in.sort()
        reach[rel] = {"imported_by_tests": sorted(b for b in by if b.startswith("tests.")),
                      "imported_by_product": sorted(b for b in by if not b.startswith("tests.") and not b.startswith("scripts.")),
                      "imported_by_scripts": sorted(b for b in by if b.startswith("scripts.")),
                      "dynamically_referenced_in": dyn_in,
                      "orphan_candidate": not by and not dyn_in and not rel.endswith("__init__.py")}
    return reach


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    files = tracked_files()
    py = [f for f in files if f.endswith(".py")]
    modules = {rel: analyse(rel) for rel in py}
    graph = import_graph(modules)
    imported_by = {}
    for src, deps in graph.items():
        for d in deps:
            imported_by.setdefault(d, set()).add(src)
    product = [r for r in py if r.startswith("mind_universe/") or r.startswith("captain_mind/")]
    tests = [r for r in py if r.startswith("tests/")]
    scripts = [r for r in py if r.startswith("scripts/")]
    reach = compute_reachability(product, tests, imported_by, REPO)
    # Layer III slots and firewall states discovered from the lab module's enum
    lab = modules.get("mind_universe/frontier_lab.py", {})
    stores = sorted({s for m in modules.values() for s in m.get("stores", [])})
    # evidence families as used by the system scenario (test-side declaration, inventoried not trusted)
    fam = []
    scen = os.path.join(REPO, "tests", "test_mu_system_scenario.py")
    if os.path.exists(scen):
        with open(scen, encoding="utf-8") as f:
            fam = re.findall(r'\("([a-z][a-z-]*:?)", "([A-Z_]+)", "([^"]*)", "([^"]*)"\)', f.read())
    mlists, inherited_n = mutation_lists()
    tc = test_counts()
    census = {
        "programme": "MU-MEGA-FINAL-01", "wave": "A", "head": subprocess.check_output(["git", "-C", REPO, "rev-parse", "HEAD"], text=True).strip(),
        "generated_at": time.time(), "population_source": "git ls-files + ast + import graph + unittest counts + harness lists",
        "files": {"tracked": len(files), "python": len(py), "product": len(product), "tests": len(tests), "scripts": len(scripts),
                  "docs": len([f for f in files if f.endswith(".md")]), "evidence": len([f for f in files if f.startswith("evidence/")])},
        "packages": sorted({r.split("/")[0] for r in product}),
        "modules": {rel: {"classes": [c["name"] for c in m["classes"]], "public_methods": sum(len(c["public_methods"]) for c in m["classes"]),
                          "functions": len(m["functions"]), "lines": m["lines"], "stores": m["stores"], "sha256": m["sha256"],
                          "enums": sorted(m["enums"].keys())} for rel, m in modules.items() if rel in product},
        "engines": {rel: [c["name"] for c in modules[rel]["classes"] if c["public_methods"]] for rel in product if modules[rel].get("classes")},
        "public_surface": {"%s.%s.%s" % (module_name(rel), c["name"], meth): True for rel in product for c in modules[rel].get("classes", []) for meth in c["public_methods"]},
        "state_stores": stores,
        "layer_iii": {"module": "mind_universe/frontier_lab.py", "enums": lab.get("enums", {})},
        "evidence_families_declared_by_scenario": [{"prefix": p, "kind": k, "version": v, "supplied_by": s} for p, k, v, s in fam],
        "tests": {"modules": len(tc), "test_functions": sum(tc.values()), "per_module": tc},
        "mutation": {"lists": mlists, "declared": sum(v["count"] for v in mlists.values()), "inherited_registry": inherited_n},
        "reachability": reach,
        "orphan_candidates": sorted(r for r, v in reach.items() if v["orphan_candidate"]),
        "cli_entry_points": sorted(r for r in scripts if os.access(os.path.join(REPO, r), os.X_OK) or "def main(" in _read(os.path.join(REPO, r))),
        "routes": "NONE (no HTTP/socket server code; verified by grep below)",
        "route_grep": [f for f in subprocess.run(["grep", "-rlE", "--exclude-dir=__pycache__", r"(http\.server|socketserver|flask|fastapi|listen\(|bind\(\()", os.path.join(REPO, "mind_universe"), os.path.join(REPO, "scripts")], capture_output=True, text=True).stdout.split() if not f.endswith("mu_census.py")],
        "documentation": sorted(f for f in files if f.endswith(".md")),
        "generated_artifacts": sorted(f for f in files if f.startswith("evidence/") or f.startswith("mega/")),
        "truth": "OBSERVATION",
    }
    if a.json:
        os.makedirs(os.path.dirname(a.json) or ".", exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(census, f, indent=1, sort_keys=True)
    print("CENSUS @ %s: %d tracked, %d product modules, %d engines, %d public methods, %d stores, %d tests, %d mutants (%d lists) + %d inherited, orphans=%s, routes=%s"
          % (census["head"][:12], census["files"]["tracked"], len(census["modules"]), sum(len(v) for v in census["engines"].values()),
             len(census["public_surface"]), len(stores), census["tests"]["test_functions"], census["mutation"]["declared"], len(mlists), inherited_n,
             census["orphan_candidates"], census["route_grep"] or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
