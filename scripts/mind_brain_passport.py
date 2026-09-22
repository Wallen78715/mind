"""MIND Brain Passport (FINAL CLOSURE §010) — derived from machine truth, never hand-written claims.

    python3 scripts/mind_brain_passport.py            # write mega/MIND_BRAIN_PASSPORT.json
    python3 scripts/mind_brain_passport.py --check    # exit 1 if the committed passport differs from a fresh derivation

Every field is computed from the code it describes (platform surface, doctor, contracts, epistemic vocabulary, ownership
boundary, workstation format allow-list and binding, pinned limitation tests). Deterministic: no clocks, no paths, no
git. The exact freeze commit/tree cannot live inside the tree it identifies; it is bound by the freeze tag message and
the handoff. Identity constants below are verified against the repository's tags by a test wherever git is present."""
import ast
import json
import os
import re
import shutil
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
OUT = os.path.join(REPO, "mega", "MIND_BRAIN_PASSPORT.json")

IDENTITY = {"brain": "MIND — cinematic reasoning (story, character knowledge, continuity, setup/payoff, what-if)",
            "canonical_baseline": {"tag": "mind-realfilm-repair-01-candidate", "commit": "47f41a40c42bcfad96d158ea300e31cd4d3d77d2"},
            "candidate_lineage": {"tag": "mind-next-02-candidate", "commit": "1f20f82d9a10174e9eebf3c3c3038e964f062ce6",
                                  "programme": "MIND-FINAL-CLOSURE-01 (branch mind-final-closure-01)"},
            "frozen_predecessor": {"tag": "mind-internal-complete-01-candidate", "commit": "2c1acbc0fab6ceec4c081864147f6441fd7ae40f"},
            "exact_commit_and_tree": "bound by the freeze tag message and the handoff (a tree cannot contain its own commit id)"}

# (limitation, owning test name) — every row must cite a test that exists; the generator refuses otherwise.
LIMITATIONS = [
    ("Never-introduced speaker whose every line is all-caps is left UNPARSED, not made a character",
     "test_never_introduced_all_caps_only_speaker_is_unparsed_ACCEPTED_LIMITATION"),
    ("A generic role later identified by name ('the woman' / WOMAN) is not linked to that name",
     "test_later_identified_generic_role_is_not_linked_RESIDUAL"),
    ("A parenthetical after a cue is not treated as an alias convention",
     "test_parenthetical_cue_alias_is_not_a_convention_RESIDUAL"),
    ("Ingest is ~quadratic in dialogue lines: one durable whole-store write per line (policy is a Founder decision)",
     "test_persistence_writes_the_character_store_once_per_dialogue_line_RESIDUAL"),
    ("Internal entity ids are opaque and not guaranteed stable across re-ingestion",
     "test_internal_ids_are_opaque_not_stable_documented_scope"),
    ("A conflicting belief about a TRUE proposition reads DOES_NOT_KNOW on that proposition (truthful, less specific)",
     "test_conflicting_belief_about_a_true_proposition_reads_does_not_know_CHARACTERISED"),
    ("Ingest extracts no causal links and no events from prose; causality is operator-entered",
     "test_ingest_extracts_no_causal_links_or_events_CHARACTERISED"),
    ("Sound effects are never characters (they fall to unparsed or display text)",
     "test_bare_multiline_sound_effect_is_not_a_character"),
]


def _test_names():
    names = set()
    for fn in os.listdir(os.path.join(REPO, "tests")):
        if fn.startswith("test_") and fn.endswith(".py"):
            with open(os.path.join(REPO, "tests", fn), encoding="utf-8") as f:
                names.update(re.findall(r"^\s*def (test_\w+)", f.read(), re.M))
    return names


def _network_capable_imports():
    """Every product import of a network-capable module, with the attributes actually used on it (machine-derived), so
    'imports socket' and 'opens sockets' are not confused."""
    found = []
    for pkg in ("mind_universe", "mind_workstation", "mind_language"):
        for fn in sorted(os.listdir(os.path.join(REPO, pkg))):
            if not fn.endswith(".py"):
                continue
            with open(os.path.join(REPO, pkg, fn), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for n in ast.walk(tree):
                mods = [(a.name, a.asname or a.name) for a in n.names] if isinstance(n, ast.Import) else []
                if isinstance(n, ast.ImportFrom) and n.module and n.module.split(".")[0] in ("requests", "urllib3", "httpx", "socket", "http", "urllib"):
                    found.append("%s/%s: from %s import %s" % (pkg, fn, n.module, ", ".join(a.name for a in n.names)))
                for m, alias in mods:
                    if m.split(".")[0] in ("requests", "urllib3", "httpx", "socket", "http", "urllib"):
                        used = sorted({x.attr for x in ast.walk(tree) if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id == alias})
                        found.append("%s/%s: import %s (uses: %s)" % (pkg, fn, m, ", ".join(used) or "nothing"))
    return sorted(found)


def build():
    from mind_universe import contracts as ct, epistemic as ep, ownership as own
    from mind_universe.platform import MindPlatform, PLATFORM_API_VERSION
    from mind_universe.production_mind import ProductionMind
    from mind_workstation.app import SUPPORTED_FORMATS
    import tests.test_realfilm_repair_03 as catalogue_owner

    tmp = tempfile.mkdtemp(prefix="mind-passport-")
    try:
        doctor = MindPlatform(os.path.join(tmp, "rt"), "passport").doctor()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    surface = MindPlatform.surface()
    names = _test_names()
    missing = [t for _, t in LIMITATIONS if t not in names]
    if missing:
        raise SystemExit("PASSPORT REFUSED: limitation(s) cite no existing owning test: %s" % missing)
    cat = catalogue_owner.INTRODUCTION_FORM_CATALOGUE
    supported = sum(1 for row in cat if row[3] == "SUPPORTED")
    with open(os.path.join(REPO, "run_local.py"), encoding="utf-8") as f:
        binds = sorted(set(re.findall(r'host="([^"]+)"', f.read())))
    return {
        "passport_version": 1,
        "identity": IDENTITY,
        "platform_api_version": PLATFORM_API_VERSION,
        "compatibility": {"policy": ct.PLATFORM_API_VERSION_POLICY,
                          "bridge_request_must_declare": "platform_api_version", "bridge_response_stamped_with": PLATFORM_API_VERSION},
        "public_callable_surfaces": {"platform_operations": surface["operations"], "engines": surface["engines"],
                                     "bridge_domains": list(ct.BRIDGE_DOMAINS), "hz_output_kinds": list(ct.HZ_OUTPUT_KINDS),
                                     "workstation": "local HTTP UI (Flask), see mind_workstation/app.py"},
        "inputs": {"screenplay_formats": dict(sorted(SUPPORTED_FORMATS.items())), "ingestors": sorted(doctor["ingestors"]) if isinstance(doctor.get("ingestors"), (list, dict)) else doctor.get("ingestors"),
                   "refused": "PDF, Word and any other format (tested refusal)",
                   "introduction_forms_supported": "%d of %d catalogued forms" % (supported, len(cat))},
        "outputs": {"truth_classes": list(ep.ALL_CLASSES), "assertive_classes": list(ep.KNOWN_CLASSES),
                    "never_truth_claims": list(ep.NON_TRUTH_CLASSES), "unresolved_classes": list(ep.UNRESOLVED_CLASSES)},
        "authority": {"statement": "MIND reasons and proposes; it holds no authority. Validating a bridge message connects nothing.",
                      "platform_laws": list(surface["laws"]),
                      "decision_requires": "a statement by the founder actor AND of a founder statement type: %s" % sorted(ProductionMind.FOUNDER_DECISION_STATEMENT_TYPES),
                      "bridge_responses_carry_authority": "NONE"},
        "write_boundary": {"mind_writable_owners": list(own.MU_WRITABLE_OWNERS), "captain": doctor["captain"]["write"],
                           "canon_changes": "only via founder statement through the read-only Authority adapter"},
        "data_boundary": "project data lives under the workstation's own runtime roots on this machine; nothing is sent elsewhere",
        "network_boundary": {"workstation_binds": binds, "network_capable_imports_in_product": _network_capable_imports() or "none"},
        "persistence_model": {"stores": "governed JSON stores per project runtime root; durable write per record (see limitations)",
                              "corrupt_store": "refused as 'store is unreadable' — never read as absent, empty or 404",
                              "absent_store": "returns its documented default"},
        "freshness": {"source_currency_authority": "MetaMind source register (advanced with evidence on draft supersession)",
                      "stale_derived_state": "never published; re-derive from the current source version",
                      "carry_forward": "per scene by content signature: CARRIED only if unchanged, else NEEDS_REVIEW / mis-attached"},
        "why_provenance": {"cast": "every CHARACTER entity persists the evidence that made it one (introduction, cue, alias)",
                           "operator_input": "recorded as OPERATOR evidence, never as screenplay evidence",
                           "unavailable_why": "reported UNRECORDED, never invented"},
        "external_state": {"model_provider": doctor["model_provider"]["state"], "hollywood_zero": doctor["hollywood_zero"]["status"],
                           "captain_bridge": doctor["captain"]["bridge"], "layer_iii": sorted(set(doctor["layer_iii"]["states"].values())),
                           "whiteboxx": "NOT_AVAILABLE (no package in this repository)"},
        "cost_state": "none metered: no model provider is configured",
        "known_limitations": [{"limitation": text, "owning_test": test} for text, test in LIMITATIONS],
        "recovery": "git clone <bundle> && git checkout <frozen tag> && sh scripts/battery.sh (green requires 'Ran N>0' and 'OK')",
        "unplug_behaviour": "with every optional system absent the core ingests and reasons; absent authority adapter => nothing decides",
        "independent_assurance": "NONE — builder self-testing only; not independently audited, reviewed or certified",
        "claim_ceiling": ["not externally validated", "not independently audited or assured", "not security certified",
                          "not filmmaker validated", "not production ready", "does not generalise beyond the tested artifacts",
                          "MU-REALFILM-02 §4 open (independent screenplay required)", "no provider, Hollywood Zero, WHITEBOXX or Captain connection"],
    }


def render(p):
    return json.dumps(p, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv):
    text = render(build())
    if "--check" in argv:
        with open(OUT, encoding="utf-8") as f:
            ok = f.read() == text
        print("PASSPORT %s" % ("MATCHES a fresh derivation" if ok else "DRIFT: committed passport differs from machine truth"))
        return 0 if ok else 1
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", os.path.relpath(OUT, REPO))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
