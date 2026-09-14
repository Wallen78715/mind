"""META-MIND, PACKAGE 3 — §5.21-§5.30.

DERIVED (MIND/<uid>/meta_*.json). Intelligence about what the system may
claim, what it has proven, whether its architecture is drifting, and whether
new intelligence made it worse.

  5.21 Truth-Ceiling Compiler     strongest honest claim from evidence classes
  5.22 Claim-to-Proof Compiler    the evidence/tests a claim needs before promotion
  5.23 Proof Coverage Graph       permanent laws -> tests / mutants; unproven islands
  5.24 Architecture Drift         duplicate ownership, shadow databases, derived
                                  stores claiming authority, competing taxonomies,
                                  route collisions
  5.25 Cross-Project Contamination probes for leakage between universes/projects
  5.26 Human Override Semantics   who overrides, what changes, what is recorded,
                                  what becomes stale
  5.27 Learning Firewall          learning only through governed paths; never
                                  code, never canon
  5.28 Epistemic Debt Register    unresolved uncertainty / contradiction / stale /
                                  weak evidence
  5.29 Creative Debt Register     postponed creative questions — not defects
  5.30 Intelligence Regression    invariants before vs after a new feature
"""
import os
import re
import time
import uuid

from .epistemic import ALL_CLASSES, TRANSITIONS
from .ownership import GovernedStore, OWNER_DIR, census, validate_universe_id

CEILING_ORDER = ["UNKNOWN", "CREATIVE_JUDGMENT", "HYPOTHESIS", "PROPOSAL", "INFERENCE", "OBSERVATION", "FACT", "CANON"]
PERMANENT_LAWS = (
    "NO_TELEPATHY", "INFERENCE_NE_FACT", "PROPOSAL_NE_CANON", "UNKNOWN_PRESERVED", "COUNTERFACTUAL_NE_CANON",
    "TEMP_NE_CLEARED", "SIMULATION_NE_REALITY", "DERIVED_NEVER_WRITES_CANON", "FOUNDER_AUTHORITY_ONLY",
    "MAJORITY_NEVER_PROMOTES", "STALE_NEVER_PUBLISHED", "CAPTAIN_NAMESPACE_WRITE_FORBIDDEN", "HZ_NOT_CONNECTED",
    "PROVENANCE_REQUIRED", "NO_SILENT_REPAIR",
)
OVERRIDE_ROLES = ("FOUNDER", "REVIEW", "SYSTEM")
LEARNING_TARGETS = ("TASTE_MEMORY", "VISUAL_GRAMMAR", "HEURISTIC", "CALIBRATION")
DEBT_KINDS = ("UNRESOLVED_UNCERTAINTY", "CONTRADICTORY_SOURCES", "STALE_ANALYSIS", "WEAK_EVIDENCE")
CREATIVE_DEBT_KINDS = ("POSTPONED_QUESTION", "UNRESOLVED_SETUP", "PLACEHOLDER_ASSUMPTION", "TEMPORARY_DECISION")
INVARIANTS = ("unknown_preservation", "provenance_quality", "dissent_preservation", "isolation", "founder_authority")


class MetaMind3Error(Exception):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class MetaMind3:
    FILES = {"claims": "meta_claims.json", "coverage": "meta_proof_coverage.json", "learning": "meta_learning_log.json",
             "epistemic_debt": "meta_epistemic_debt.json", "creative_debt": "meta_creative_debt.json",
             "regression": "meta_regression.json"}

    def __init__(self, runtime_root, universe, meta1, meta2, audit, hz_reader=None):
        self.runtime_root = runtime_root
        self.universe = universe
        self.meta1 = meta1
        self.meta2 = meta2
        self.hz_reader = hz_reader
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
        self.store = GovernedStore(runtime_root, "MIND", self.universe_id, audit)

    def _load(self, k):
        return self.store.read_json(self.FILES[k], {})

    def _save(self, k, d):
        self.store.write_json(self.FILES[k], d)

    # -- 5.21 truth-ceiling compiler --------------------------------------------------------
    def truth_ceiling(self, evidence_items, founder_statement_verified=False, adjudicated=False):
        """`evidence_items`: list of {truth, source_family, evidence_ids?}. The ceiling is
        the strongest class the transition table allows from the strongest supported
        input, given independent families and the authority actually present."""
        if not evidence_items:
            return {"ceiling": "UNKNOWN", "why": "no evidence", "truth": "DERIVED_VIEW"}
        classes = [e["truth"] for e in evidence_items if e.get("truth") in ALL_CLASSES]
        if not classes:
            return {"ceiling": "UNKNOWN", "why": "no classed evidence", "truth": "DERIVED_VIEW"}
        families = {e.get("source_family") for e in evidence_items if e.get("source_family")}
        best = max(classes, key=lambda c: CEILING_ORDER.index(c) if c in CEILING_ORDER else -1)
        if "CONFLICTED" in classes and not adjudicated:
            return {"ceiling": "CONFLICTED", "why": "conflicting evidence not adjudicated", "families": len(families), "truth": "DERIVED_VIEW"}
        ceiling, why = best, "strongest input class"
        if best == "OBSERVATION" and len(families) >= 2:
            ceiling, why = "FACT", "OBSERVATION corroborated by an independent family (EVIDENCE authority)"
        if founder_statement_verified and (best, "CANON") in TRANSITIONS or (ceiling == "FACT" and founder_statement_verified):
            ceiling, why = "CANON", "founder statement verified"
        if best in ("INFERENCE", "HYPOTHESIS", "CREATIVE_JUDGMENT") and not founder_statement_verified:
            ceiling, why = best, "derived classes never rise without new OBSERVATION evidence"
        return {"ceiling": ceiling, "why": why, "families": len(families), "inputs": sorted(set(classes)),
                "strongest_input": best, "truth": "DERIVED_VIEW",
                "note": "the strongest honest claim; stating anything stronger is a lie"}

    # -- 5.22 claim-to-proof compiler ---------------------------------------------------------
    def compile_proof(self, claim, target_class, current_class="UNKNOWN", has_families=0, founder_statement=False):
        """What must exist before `claim` may be stated at `target_class`."""
        if target_class not in ALL_CLASSES:
            raise MetaMind3Error("unknown target class %r" % (target_class,))
        req = []
        path = TRANSITIONS.get((current_class, target_class))
        if current_class == target_class:
            req.append("nothing: already at target class")
        elif path is None:
            direct = [f for (f, t), _a in TRANSITIONS.items() if t == target_class]
            req.append("FORBIDDEN direct transition %s -> %s; reachable only from %s" % (current_class, target_class, sorted(set(direct))))
        else:
            if path.value == "EVIDENCE":
                req.append("an independent evidence item (different source family) — currently %d families" % has_families)
            if path.value == "FOUNDER":
                req.append("a verified EBRAHIM statement id" + ("" if founder_statement else " — NOT PRESENT"))
            if path.value == "ADJUDICATION":
                req.append("a founder adjudication record")
        req += ["a test that fails if the claim is false (positive control)",
                "a mutant that removes the protection and is KILLED by the battery",
                "provenance envelope on every supporting item",
                "a lineage record with typed steps"]
        cs = self._load("claims")
        cid = _id("clm")
        cs[cid] = {"claim_id": cid, "claim": claim, "current_class": current_class, "target_class": target_class,
                   "requirements": req, "satisfied": [], "promotable": False, "truth": "PROPOSAL", "at": _now()}
        self._save("claims", cs)
        return dict(cs[cid])

    def satisfy(self, claim_id, requirement_index, evidence_id):
        cs = self._load("claims")
        c = cs.get(claim_id)
        if c is None:
            raise MetaMind3Error("unknown claim %s" % claim_id)
        if not evidence_id:
            raise MetaMind3Error("satisfying a requirement needs evidence")
        if requirement_index < 0 or requirement_index >= len(c["requirements"]):
            raise MetaMind3Error("no such requirement")
        if any(s["index"] == requirement_index for s in c["satisfied"]):
            return dict(c)
        c["satisfied"].append({"index": requirement_index, "evidence": evidence_id})
        blocked = any(r.startswith("FORBIDDEN") or r.endswith("NOT PRESENT") for r in c["requirements"])
        c["promotable"] = (not blocked) and len(c["satisfied"]) == len(c["requirements"]) and not c["requirements"][0].startswith("nothing")
        self._save("claims", cs)
        return dict(c)

    # -- 5.23 proof coverage graph -------------------------------------------------------------------
    @staticmethod
    def _declared_mutants(harness_path):
        """Load every *_MUTATIONS list declared by the harness (no campaign is run)."""
        if not os.path.exists(harness_path):
            return []
        import importlib.util
        spec = importlib.util.spec_from_file_location("mu_mutation_decl", harness_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        rows = []
        for attr in sorted(dir(mod)):
            val = getattr(mod, attr)
            if attr.endswith("_MUTATIONS") and isinstance(val, list):
                rows += [m for m in val if isinstance(m, tuple) and len(m) == 5]
        return rows

    def proof_coverage(self, repo_root):
        """Map permanent laws to tests and mutants by grepping the battery and the
        harness for law tokens; unproven islands are laws with neither."""
        tests_dir = os.path.join(repo_root, "tests")
        harness = os.path.join(repo_root, "scripts", "mu_mutation.py")
        tokens = {
            "NO_TELEPATHY": ("telepathy", "TELEPATHY"), "INFERENCE_NE_FACT": ("INFERENCE_TO_FACT", "inference_to_fact"),
            "PROPOSAL_NE_CANON": ("PROPOSAL_TO_CANON", "proposal_to_canon"), "UNKNOWN_PRESERVED": ("UNKNOWN_TO_KNOWN", "unknown_stays_unknown", "unknown_to_fact"),
            "COUNTERFACTUAL_NE_CANON": ("COUNTERFACTUAL_TO_CANON", "counterfactual_merge", "counterfactual_isolated"),
            "TEMP_NE_CLEARED": ("TEMP_EQUALS_CLEARED", "temp_is_not_cleared"), "SIMULATION_NE_REALITY": ("SIMULATION_AS_REALITY", "simulation"),
            "DERIVED_NEVER_WRITES_CANON": ("canon_untouched", "CANON_WRITE_BY_MIND", "never_written", "canon_never_written"),
            "FOUNDER_AUTHORITY_ONLY": ("AUTHORITY_ESCALATION", "founder_only", "real_founder_statement"),
            "MAJORITY_NEVER_PROMOTES": ("majority_never_promotes", "mm1_majority_promotes"), "STALE_NEVER_PUBLISHED": ("STALE_PUBLISH", "stale_publish"),
            "CAPTAIN_NAMESPACE_WRITE_FORBIDDEN": ("captain", "CAPTAIN"), "HZ_NOT_CONNECTED": ("NOT CONNECTED", "hz_adapter"),
            "PROVENANCE_REQUIRED": ("MISSING_PROVENANCE", "provenance_required"), "NO_SILENT_REPAIR": ("SILENT_REPAIR", "never_repaired", "repaired"),
        }
        test_text = ""
        for fn in sorted(os.listdir(tests_dir)) if os.path.isdir(tests_dir) else []:
            if fn.startswith("test_mu_") and fn.endswith(".py"):
                with open(os.path.join(tests_dir, fn), encoding="utf-8") as f:
                    test_text += "\n### %s\n" % fn + f.read()
        declared = self._declared_mutants(harness)
        rows = {}
        for law in PERMANENT_LAWS:
            toks = tokens.get(law, (law,))
            tests = sorted({m.group(1) for t in toks for m in re.finditer(r"def (test_[a-z0-9_]*" + re.escape(t.lower()) + r"[a-z0-9_]*)", test_text, re.I)})
            tests += sorted({fn for fn in re.findall(r"### (test_mu_[a-z0-9_]+\.py)", test_text)
                             if any(t.lower() in test_text.split("### " + fn, 1)[1].split("###", 1)[0].lower() for t in toks)}) if not tests else []
            # MU-D14: mutants are read from the harness's declared lists (name, file, old, new, family),
            # not regex-scraped: replacement text containing ')' hid real mutants and produced false PARTIALs
            mutants = sorted({name for name, _f, _o, _n, fam in declared
                              if any(t.lower() in fam.lower() or t.lower() in name.lower() for t in toks)})
            rows[law] = {"tests": tests, "mutants": mutants, "proven": bool(tests and mutants),
                         "island": not tests and not mutants, "partial": bool(tests) != bool(mutants)}
        cov = self._load("coverage")
        cid = _id("cov")
        cov[cid] = {"coverage_id": cid, "islands": [l for l, r in rows.items() if r["island"]],
                    "partial": [l for l, r in rows.items() if r["partial"]], "at": _now()}
        self._save("coverage", cov)
        return {"laws": rows, "islands": cov[cid]["islands"], "partial": cov[cid]["partial"], "truth": "DERIVED_VIEW",
                "note": "token-based mapping; an island means no test and no mutant names the law"}

    # -- 5.24 architecture drift detector ------------------------------------------------------------
    def architecture_drift(self):
        findings = []
        c = census(self.runtime_root)
        # derived stores claiming authority
        for fn, rid, rec in self.meta1._iter_records():
            if rec.get("truth") in ("FACT", "CANON"):
                findings.append({"kind": "DERIVED_LAYER_CLAIMS_AUTHORITY", "store": fn, "record": rid, "truth": "INFERENCE"})
        # shadow databases: canon-like files in the MIND namespace
        canon_names = set(self.universe.FILES.values())
        for uid, files in c["MIND"].items():
            for f in files:
                if os.path.basename(f) in canon_names:
                    findings.append({"kind": "SHADOW_DATABASE", "path": f, "truth": "INFERENCE"})
        # duplicate ownership: same universe file under two owner roots
        seen = {}
        for owner in ("UNIVERSE", "MIND"):
            for uid, files in c[owner].items():
                for f in files:
                    seen.setdefault((uid, os.path.basename(f)), set()).add(owner)
        for (uid, name), owners in seen.items():
            if len(owners) > 1 and name in canon_names:
                findings.append({"kind": "DUPLICATE_OWNERSHIP", "universe": uid, "file": name, "owners": sorted(owners), "truth": "INFERENCE"})
        # orphans are an ownership drift
        for o in c["ORPHAN"]:
            findings.append({"kind": "ORPHAN_FILE", "path": o, "truth": "OBSERVATION"})
        # competing taxonomies: truth labels outside the nine classes (+ derived markers)
        allowed = set(ALL_CLASSES) | {"DERIVED_VIEW", "PROPOSAL", "STALE", "COUNTERFACTUAL"}
        labels = set()
        for _fn, _rid, rec in self.meta1._iter_records():
            t = rec.get("truth")
            if isinstance(t, str) and t not in allowed:
                labels.add(t)
        for lab in sorted(labels):
            findings.append({"kind": "COMPETING_TAXONOMY", "label": lab, "truth": "INFERENCE"})
        return {"findings": findings, "count": len(findings), "truth": "DERIVED_VIEW",
                "note": "routes: NONE EXIST in this forge, so route collisions cannot be measured — stated, not scored"}

    # -- 5.25 cross-project contamination detector --------------------------------------------------
    def contamination_probe(self, other_universe_ids=()):
        """Probes: entity ids of other universes appearing in this universe's stores,
        and this universe's ids appearing in theirs."""
        findings = []
        mine = set(self.universe._load("entities"))
        my_text = ""
        for fn in self.store.list_names():
            my_text += str(self.store.read_json(fn, {}))
        for other in other_universe_ids:
            validate_universe_id(other)
            ostore = GovernedStore(self.runtime_root, "UNIVERSE", other, self.audit)
            theirs = set(ostore.read_json(self.universe.FILES["entities"], {}))
            for eid in sorted(theirs):
                if eid in my_text:
                    findings.append({"kind": "FOREIGN_ENTITY_IN_DERIVED_STORE", "from_universe": other, "entity": eid, "truth": "INFERENCE"})
            omind = GovernedStore(self.runtime_root, "MIND", other, self.audit)
            their_text = "".join(str(omind.read_json(fn, {})) for fn in omind.list_names())
            for eid in sorted(mine):
                if eid in their_text:
                    findings.append({"kind": "MY_ENTITY_IN_FOREIGN_STORE", "to_universe": other, "entity": eid, "truth": "INFERENCE"})
        hz = self.hz_reader.status() if self.hz_reader is not None else {"status": "NOT CONNECTED", "truth": "UNKNOWN"}
        return {"findings": findings, "count": len(findings), "hz": hz, "probed": list(other_universe_ids), "truth": "DERIVED_VIEW"}

    # -- 5.26 human override semantics -----------------------------------------------------------------
    def override_semantics(self, recommendation_ref, target_class="PROPOSAL", affected_store=None):
        """Every recommendation shows: who can override, what state changes, what
        provenance is recorded, and whether downstream derived state goes stale."""
        return {"recommendation": recommendation_ref, "current_class": target_class,
                "overridable_by": {"FOUNDER": "any state, via a verified EBRAHIM statement recorded in the Authority model",
                                   "REVIEW": "may reject or return for evidence; cannot promote to CANON",
                                   "SYSTEM": "may only demote (to UNKNOWN/CONFLICTED) with evidence"},
                "state_change_on_override": {"FOUNDER_APPROVE": "%s -> CANON through the transition engine (CanonVersion written)" % target_class,
                                             "FOUNDER_REJECT": "%s -> UNKNOWN or REJECTED record; nothing deleted" % target_class},
                "provenance_recorded": ["statement id", "actor", "timestamp", "before/after hash", "reason"],
                "downstream_stale": "every derived record whose provenance names the overridden item becomes STALE and fails publish_gate",
                "affected_store": affected_store, "truth": "OBSERVATION"}

    # -- 5.27 learning firewall ---------------------------------------------------------------------------
    def learn(self, target, payload, governed_by, evidence_id):
        """Learning updates derived heuristics only, only through a governed path:
        TASTE_MEMORY / VISUAL_GRAMMAR need a founder statement id; HEURISTIC /
        CALIBRATION need evidence. Code and canon are never targets."""
        if target not in LEARNING_TARGETS:
            self.audit.append({"event": "LEARNING_TARGET_REFUSED", "universe_id": self.universe_id, "target": target})
            raise MetaMind3Error("learning cannot target %r (no self-modifying code, no canon)" % (target,))
        if target in ("TASTE_MEMORY", "VISUAL_GRAMMAR") and not governed_by:
            self.audit.append({"event": "UNGOVERNED_LEARNING_REFUSED", "universe_id": self.universe_id, "target": target})
            raise MetaMind3Error("%s learns only through a founder-governed path" % target)
        if not evidence_id:
            raise MetaMind3Error("learning needs evidence")
        if isinstance(payload, str) and re.search(r"\b(def |import |exec\(|eval\(|open\()", payload):
            self.audit.append({"event": "CODE_LEARNING_REFUSED", "universe_id": self.universe_id, "target": target})
            raise MetaMind3Error("payload looks like code; production code is never learned")
        lg = self._load("learning")
        lid = _id("lrn")
        lg[lid] = {"learning_id": lid, "target": target, "payload": payload, "governed_by": governed_by, "evidence_ids": [evidence_id],
                   "truth": "INFERENCE", "at": _now()}
        self._save("learning", lg)
        return dict(lg[lid])

    # -- 5.28 / 5.29 debt registers --------------------------------------------------------------------------
    def epistemic_debt(self, kind, description, refs, provenance=None):
        if kind not in DEBT_KINDS:
            raise MetaMind3Error("unknown epistemic debt kind %r" % (kind,))
        d = self._load("epistemic_debt")
        did = _id("edt")
        d[did] = {"debt_id": did, "kind": kind, "description": description, "refs": list(refs), "provenance": provenance,
                  "paid": False, "truth": "OBSERVATION", "at": _now()}
        self._save("epistemic_debt", d)
        return dict(d[did])

    def creative_debt(self, kind, description, refs, provenance=None):
        if kind not in CREATIVE_DEBT_KINDS:
            raise MetaMind3Error("unknown creative debt kind %r" % (kind,))
        d = self._load("creative_debt")
        did = _id("cdt")
        d[did] = {"debt_id": did, "kind": kind, "description": description, "refs": list(refs), "provenance": provenance,
                  "paid": False, "defect": False, "truth": "CREATIVE_JUDGMENT", "at": _now()}
        self._save("creative_debt", d)
        return dict(d[did])

    def pay_debt(self, register, debt_id, evidence_id):
        key = "epistemic_debt" if register == "EPISTEMIC" else "creative_debt"
        d = self._load(key)
        if debt_id not in d:
            raise MetaMind3Error("unknown debt %s" % debt_id)
        if not evidence_id:
            raise MetaMind3Error("paying debt needs evidence")
        d[debt_id].update({"paid": True, "paid_evidence": evidence_id})
        self._save(key, d)
        return dict(d[debt_id])

    def debt_report(self):
        e = list(self._load("epistemic_debt").values()); c = list(self._load("creative_debt").values())
        auto = []
        for f in self.meta1.stale_records()["stale"]:
            auto.append({"kind": "STALE_ANALYSIS", "store": f["store"], "record": f["record"], "truth": "OBSERVATION"})
        return {"epistemic": {"open": [x for x in e if not x["paid"]], "paid": sum(1 for x in e if x["paid"]), "auto_detected": auto},
                "creative": {"open": [x for x in c if not x["paid"]], "paid": sum(1 for x in c if x["paid"]),
                             "note": "creative debt is not a defect list"},
                "truth": "DERIVED_VIEW"}

    # -- 5.30 intelligence regression suite -------------------------------------------------------------------
    def invariants(self, test_counts=None):
        sc = self.meta2.scorecard(test_counts=test_counts)["dimensions"]
        aud = self.meta1.epistemic_audit()
        return {"unknown_preservation": sc["unknown_preservation"]["unknown_promoted"],           # must not rise
                "provenance_quality": sum(1 for f in aud["findings"] if f["kind"] == "MISSING_PROVENANCE"),  # must not rise
                "dissent_preservation": sc["dissent_preservation"]["majority_promotions"],     # must stay 0
                "isolation": sum(1 for f in self.architecture_drift()["findings"]
                                 if f["kind"] in ("SHADOW_DATABASE", "DUPLICATE_OWNERSHIP", "DERIVED_LAYER_CLAIMS_AUTHORITY")),  # must not rise
                "founder_authority": sum(1 for e in self.audit.entries() if e["event"] in
                                         ("CANON_MUTATION_REFUSED", "EPISTEMIC_TRANSITION_REFUSED")),  # refusals may rise; never fall to allow
                "truth": "DERIVED_VIEW"}

    def regression(self, before, after, feature):
        """A new feature must not reduce UNKNOWN preservation, provenance quality,
        dissent, isolation or Founder authority."""
        worse = []
        for k in ("unknown_preservation", "provenance_quality", "dissent_preservation", "isolation"):
            if after[k] > before[k]:
                worse.append({"invariant": k, "before": before[k], "after": after[k]})
        if after["founder_authority"] < before["founder_authority"]:
            worse.append({"invariant": "founder_authority", "before": before["founder_authority"], "after": after["founder_authority"]})
        r = self._load("regression")
        rid = _id("rgr")
        r[rid] = {"regression_id": rid, "feature": feature, "before": before, "after": after, "regressed": worse,
                  "verdict": "PASS" if not worse else "REGRESSION", "truth": "OBSERVATION", "at": _now()}
        self._save("regression", r)
        return dict(r[rid])
