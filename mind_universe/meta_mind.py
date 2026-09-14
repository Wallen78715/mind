"""META-MIND, PACKAGE 1 — §5.1-§5.10: intelligence about Layer I.

DERIVED (MIND/<uid>/, sub-namespace files prefixed meta_). Reads every Layer I
store; writes none of them. Everything here is about the QUALITY, LIMITS,
CONFLICTS, STALENESS and FAILURE MODES of Layer I's records.

  5.1  Epistemic Auditor         sweeps records: forbidden classes on derived
                                 stores, missing provenance, unsupported
                                 confidence, sources whose version moved on
  5.2  Reasoning Lineage         typed steps (INPUT / RULE / TOOL / MODEL /
                                 CONCLUSION / CONFLICT / RESULT) with support
                                 edges; no hidden chain-of-thought is relied on
  5.3  Circular Reasoning        cycles in support edges; mutual support with no
                                 independent evidence
  5.4  Evidence Diversity        conclusions grouped by source family;
                                 corroboration from one repeated source flagged
  5.5  Contradiction Core        cross-store contradictions; TRUE vs VERSION /
                                 TIME / SCOPE difference
  5.6  Minority Report           dissent preserved after synthesis; majority never
                                 promotes truth
  5.7  Critic Council            rotating independent critics with fixed remits;
                                 findings never repair
  5.8  Self-Calibration          predictions vs later-known outcomes, per domain
  5.9  Error Memory              adjudicated failures with recurrence probes
  5.10 Staleness Engine          derived state invalidated when a source version
                                 advances; no stale publish
"""
import time
import uuid

from .epistemic import ALL_CLASSES
from .ownership import GovernedStore, validate_universe_id

DERIVED_FORBIDDEN = ("FACT", "CANON")           # a derived store may never hold these
STEP_KINDS = ("INPUT", "RULE", "TOOL", "MODEL", "CONCLUSION", "CONFLICT", "RESULT")
CRITICS = ("CONTINUITY", "CHARACTER_LOGIC", "AUDIENCE_CONFUSION", "PRODUCTION_REALITY", "RIGHTS", "SIMPLICITY",
           "ANTI_CLICHE", "ACCESSIBILITY", "COST", "SECURITY", "EPISTEMIC_INTEGRITY")
CONTRADICTION_VERDICTS = ("TRUE_CONTRADICTION", "VERSION_DIFFERENCE", "TIME_DIFFERENCE", "SCOPE_DIFFERENCE")
ERROR_KINDS = ("REASONING_FAILURE", "MISSED_CONTRADICTION", "FALSE_POSITIVE", "UNSUPPORTED_CERTAINTY", "KNOWLEDGE_LEAKAGE")
CALIBRATION_DOMAINS = ("WORLD", "CHARACTER", "AUDIENCE", "PRODUCTION", "EDITORIAL", "RIGHTS")


class MetaMindError(Exception):
    pass


def _id(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:12])


def _now():
    return time.time()


class MetaMind:
    FILES = {"lineage": "meta_lineage.json", "audits": "meta_audits.json", "dissent": "meta_dissent.json",
             "critics": "meta_critics.json", "predictions": "meta_predictions.json", "errors": "meta_errors.json",
             "sources": "meta_source_versions.json"}
    # Layer I stores whose records are DERIVED and must never carry FACT/CANON
    DERIVED_STORE_FILES = ("beliefs.json", "acquisitions.json", "audience.json", "system_inference.json", "secrets.json",
                           "scenes.json", "graph_nodes.json", "graph_deps.json", "scene_purposes.json",
                           "audience_questions.json", "setup_payoff.json", "audience_by_screen.json",
                           "arc_observations.json", "motivations.json", "agency.json", "relationship_dynamics.json",
                           "emotional_states.json", "dialogue_lines.json", "subtext.json", "zones.json",
                           "blocking_positions.json", "blocking_moves.json", "micro_beats.json", "distances.json",
                           "geography_findings.json", "shots.json", "camera_intents.json", "editorial_options.json",
                           "visual_grammar.json", "motifs.json", "contrasts.json", "assemblies.json", "transitions.json",
                           "sound_elements.json", "sound_links.json", "music_cues.json", "cue_approvals.json",
                           "continuity_attrs.json", "continuity_findings.json", "creative_frictions.json",
                           "hard_requirements.json", "decisions.json", "unknowns.json", "assumptions.json",
                           "taste_memory.json", "dream_room.json", "idea_genealogy.json", "explanations.json",
                           "contradictions.json", "counterfactuals.json",
                           # MU-D19: Layer III and source-path stores were outside the sweep
                           "lab_activation.json", "lab_outputs.json", "lab_promotions.json", "drafts.json")
    # labels that are not epistemic classes but are legitimate on derived records
    NON_CLASS_LABELS = ("DERIVED_VIEW", "PROPOSAL", "STALE", "COUNTERFACTUAL", "LAB_SIMULATION")

    def __init__(self, runtime_root, universe, audit):
        self.universe = universe
        self.universe_id = validate_universe_id(universe.universe_id)
        self.audit = audit
        self.mind = GovernedStore(runtime_root, "MIND", self.universe_id, audit)
        self.store = self.mind

    def _load(self, k):
        return self.store.read_json(self.FILES[k], {})

    def _save(self, k, d):
        self.store.write_json(self.FILES[k], d)

    # -- 5.1 epistemic auditor ------------------------------------------------------------
    def _iter_records(self):
        for fn in self.mind.list_names():
            # Layer I derived stores by declared list; Layer II's own meta_* stores are ALWAYS swept (Wave BB):
            # no hidden epistemic population, including the auditor's own records
            if not (fn.startswith("meta_") or fn in self.DERIVED_STORE_FILES):
                continue
            data = self.mind.read_json(fn, {})
            if not isinstance(data, dict):
                continue
            for rid, rec in data.items():
                if isinstance(rec, dict):
                    yield fn, rid, rec

    def epistemic_audit(self, current_source_versions=None, evidence_registry=None):
        """Findings, each with the record that produced it. Nothing is changed.
        With an evidence registry, every evidence id is resolved (DANGLING_EVIDENCE)."""
        findings = []
        current = current_source_versions or self._load("sources")
        if evidence_registry is not None:
            findings += evidence_registry.audit_records(self._iter_records())["findings"]
        for fn, rid, rec in self._iter_records():
            truth = rec.get("truth")
            if truth in DERIVED_FORBIDDEN:
                findings.append({"kind": "DERIVED_RECORD_CLAIMS_" + truth, "store": fn, "record": rid, "truth": "INFERENCE"})
            if truth is not None and truth not in ALL_CLASSES + self.NON_CLASS_LABELS:
                findings.append({"kind": "UNKNOWN_TRUTH_LABEL", "store": fn, "record": rid, "label": truth, "truth": "INFERENCE"})
            prov = rec.get("provenance")
            if "provenance" in rec and not prov:
                findings.append({"kind": "MISSING_PROVENANCE", "store": fn, "record": rid, "truth": "INFERENCE"})
            conf = rec.get("confidence")
            if isinstance(conf, dict) and conf.get("kind") == "ESTIMATED" and not rec.get("evidence_ids"):
                findings.append({"kind": "UNSUPPORTED_CONFIDENCE", "store": fn, "record": rid, "truth": "INFERENCE"})
            if isinstance(prov, dict) and current:
                src, ver = prov.get("source_id"), prov.get("source_version")
                cur = current.get(src)
                if cur is not None and ver is not None and cur != ver:
                    findings.append({"kind": "OUTLIVED_SOURCE", "store": fn, "record": rid, "source": src,
                                     "recorded_version": ver, "current_version": cur, "truth": "STALE"})
        audits = self._load("audits")
        aid = _id("aud")
        audits[aid] = {"audit_id": aid, "count": len(findings), "kinds": sorted({f["kind"] for f in findings}), "at": _now()}
        self._save("audits", audits)
        return {"audit_id": aid, "findings": findings, "count": len(findings), "truth": "DERIVED_VIEW",
                "note": "audit only; records are never modified"}

    # -- 5.2 reasoning lineage --------------------------------------------------------------------
    def lineage_start(self, question):
        ls = self._load("lineage")
        lid = _id("lin")
        ls[lid] = {"lineage_id": lid, "question": question, "steps": [], "edges": [], "result": None, "at": _now()}
        self._save("lineage", ls)
        return dict(ls[lid])

    def lineage_step(self, lineage_id, kind, label, truth="INFERENCE", supported_by=(), evidence_ids=(), ref=None):
        if kind not in STEP_KINDS:
            raise MetaMindError("unknown step kind %r" % (kind,))
        if truth in DERIVED_FORBIDDEN:
            raise MetaMindError("a lineage step cannot conclude %s; that is the transition engine's job" % truth)
        ls = self._load("lineage")
        L = ls.get(lineage_id)
        if L is None:
            raise MetaMindError("unknown lineage %s" % lineage_id)
        sid = "s%d" % (len(L["steps"]) + 1)
        ids = {s["step_id"] for s in L["steps"]}
        for sup in supported_by:
            if sup not in ids:
                raise MetaMindError("support %s must be an earlier step" % sup)
        L["steps"].append({"step_id": sid, "kind": kind, "label": label, "truth": truth, "evidence_ids": list(evidence_ids),
                           "ref": ref, "at": _now()})
        L["edges"] += [{"from": sup, "to": sid} for sup in supported_by]
        if kind == "RESULT":
            L["result"] = sid
        self._save("lineage", ls)
        return {"lineage_id": lineage_id, "step_id": sid, "kind": kind}

    def lineage(self, lineage_id):
        L = self._load("lineage").get(lineage_id)
        if L is None:
            raise MetaMindError("unknown lineage %s" % lineage_id)
        return dict(L)

    # -- 5.3 circular reasoning ---------------------------------------------------------------------
    def circularity(self, lineage_id=None, extra_edges=()):
        """Cycles among support edges (lineage edges and/or supplied claim edges),
        and mutual-support pairs with no independent evidence."""
        edges = list(extra_edges)
        evidence = {}
        if lineage_id is not None:
            L = self.lineage(lineage_id)
            edges += [(e["from"], e["to"]) for e in L["edges"]]
            evidence = {s["step_id"]: s["evidence_ids"] for s in L["steps"]}
        graph = {}
        for a, b in edges:
            graph.setdefault(a, set()).add(b)
        cycles = []
        for start in list(graph):
            stack, seen = [(start, [start])], set()
            while stack:
                node, path = stack.pop()
                for nxt in graph.get(node, ()):
                    if nxt == start:
                        cyc = sorted(path)
                        if cyc not in cycles:
                            cycles.append(cyc)
                    elif nxt not in path and (nxt, node) not in seen:
                        seen.add((nxt, node))
                        stack.append((nxt, path + [nxt]))
        mutual = []
        for cyc in cycles:
            if not any(evidence.get(n) for n in cyc):
                mutual.append({"claims": cyc, "independent_evidence": [], "truth": "INFERENCE",
                               "finding": "MUTUAL_SUPPORT_WITHOUT_INDEPENDENT_EVIDENCE"})
        return {"cycles": cycles, "unsupported_cycles": mutual, "circular": bool(cycles), "truth": "DERIVED_VIEW"}

    # -- 5.4 evidence diversity ----------------------------------------------------------------------
    def evidence_diversity(self, store_file=None):
        fams = {}
        for fn, rid, rec in self._iter_records():
            if store_file and fn != store_file:
                continue
            prov = rec.get("provenance")
            if isinstance(prov, dict):
                fams.setdefault(prov.get("source_family") or prov.get("source_id"), []).append("%s:%s" % (fn, rid))
        total = sum(len(v) for v in fams.values())
        dominant = max(fams.items(), key=lambda kv: len(kv[1]))[0] if fams else None
        warn = bool(fams and len(fams) == 1 and total > 1)
        return {"families": {k: len(v) for k, v in fams.items()}, "independent_families": len(fams), "records": total,
                "single_source_corroboration": warn, "dominant_family": dominant, "truth": "DERIVED_VIEW",
                "note": "five conclusions from one source are one evidence family"}

    # -- 5.5 contradiction core ------------------------------------------------------------------------
    def contradiction_core(self, claims):
        """`claims`: list of {id, subject, predicate, value, version?, at?, scope?, truth}.
        Pairs with the same (subject, predicate) and different values are classified."""
        out = []
        by = {}
        for c in claims:
            by.setdefault((c["subject"], c["predicate"]), []).append(c)
        for key, rows in by.items():
            for i in range(len(rows)):
                for j in range(i + 1, len(rows)):
                    a, b = rows[i], rows[j]
                    if a["value"] == b["value"]:
                        continue
                    if a.get("version") is not None and b.get("version") is not None and a["version"] != b["version"]:
                        verdict = "VERSION_DIFFERENCE"
                    elif a.get("at") is not None and b.get("at") is not None and a["at"] != b["at"]:
                        verdict = "TIME_DIFFERENCE"
                    elif a.get("scope") != b.get("scope"):
                        verdict = "SCOPE_DIFFERENCE"
                    else:
                        verdict = "TRUE_CONTRADICTION"
                    out.append({"subject": key[0], "predicate": key[1], "a": a["id"], "b": b["id"], "values": [a["value"], b["value"]],
                                "verdict": verdict, "truth": "INFERENCE"})
        return {"pairs": out, "true_contradictions": [p for p in out if p["verdict"] == "TRUE_CONTRADICTION"],
                "truth": "DERIVED_VIEW", "note": "true contradiction ≠ version/time/scope difference; nothing resolved"}

    # -- 5.6 minority report -----------------------------------------------------------------------------
    def synthesis(self, question, positions):
        """`positions`: list of {agent, position, evidence_ids}. The majority position
        is reported as a PROPOSAL; the strongest dissent is preserved verbatim."""
        if not positions:
            raise MetaMindError("a synthesis needs positions")
        counts = {}
        for p in positions:
            counts.setdefault(p["position"], []).append(p)
        majority_pos = max(counts.items(), key=lambda kv: (len(kv[1]), kv[0]))[0]
        dissent = [p for p in positions if p["position"] != majority_pos]
        strongest = max(dissent, key=lambda p: len(p.get("evidence_ids") or []), default=None)
        ds = self._load("dissent")
        did = _id("dis")
        ds[did] = {"dissent_id": did, "question": question, "majority": majority_pos, "majority_count": len(counts[majority_pos]),
                   "dissent": dissent, "strongest_dissent": strongest, "truth": "PROPOSAL", "promoted": False, "at": _now()}
        self._save("dissent", ds)
        return {"dissent_id": did, "majority": majority_pos, "truth": "PROPOSAL", "strongest_dissent": strongest,
                "dissent_count": len(dissent), "note": "majority vote never promotes truth; dissent preserved"}

    def promote_by_majority(self, dissent_id):
        raise MetaMindError("MAJORITY_PROMOTION_REFUSED: a vote is not evidence; use the transition engine with authority")

    # -- 5.7 critic council -------------------------------------------------------------------------------
    def critique(self, target_ref, critic, finding, evidence_ids, severity="NOTE"):
        if critic not in CRITICS:
            raise MetaMindError("unknown critic %r" % (critic,))
        if not evidence_ids:
            raise MetaMindError("a critic finding needs evidence")
        if severity not in ("NOTE", "CONCERN", "BLOCKER"):
            raise MetaMindError("severity must be NOTE/CONCERN/BLOCKER")
        cs = self._load("critics")
        cid = _id("crt")
        cs[cid] = {"critique_id": cid, "target": target_ref, "critic": critic, "finding": finding, "evidence_ids": list(evidence_ids),
                   "severity": severity, "repaired": False, "truth": "CREATIVE_JUDGMENT" if critic not in ("RIGHTS", "COST", "SECURITY", "EPISTEMIC_INTEGRITY") else "INFERENCE",
                   "at": _now()}
        self._save("critics", cs)
        return dict(cs[cid])

    def council(self, target_ref, rotation_seed=0):
        """Which critics have and have not reviewed a target; rotation order derived
        from the seed so that no critic is permanently first."""
        cs = [c for c in self._load("critics").values() if c["target"] == target_ref]
        reviewed = sorted({c["critic"] for c in cs})
        order = list(CRITICS[rotation_seed % len(CRITICS):]) + list(CRITICS[:rotation_seed % len(CRITICS)])
        return {"target": target_ref, "reviewed": reviewed, "pending": [c for c in order if c not in reviewed],
                "blockers": [c for c in cs if c["severity"] == "BLOCKER"], "findings": cs, "rotation": order,
                "truth": "DERIVED_VIEW", "note": "critics are independent; findings never repair"}

    # -- 5.8 self-calibration --------------------------------------------------------------------------------
    def predict(self, domain, statement, confidence_band, evidence_ids):
        if domain not in CALIBRATION_DOMAINS:
            raise MetaMindError("unknown calibration domain %r" % (domain,))
        if confidence_band not in ("LOW", "MEDIUM", "HIGH"):
            raise MetaMindError("confidence band must be LOW/MEDIUM/HIGH (no fake precision)")
        ps = self._load("predictions")
        pid = _id("prd")
        ps[pid] = {"prediction_id": pid, "domain": domain, "statement": statement, "band": confidence_band,
                   "evidence_ids": list(evidence_ids), "outcome": None, "outcome_evidence": [], "truth": "HYPOTHESIS", "at": _now()}
        self._save("predictions", ps)
        return dict(ps[pid])

    def record_outcome(self, prediction_id, came_true, evidence_id):
        ps = self._load("predictions")
        if prediction_id not in ps:
            raise MetaMindError("unknown prediction %s" % prediction_id)
        if not evidence_id:
            raise MetaMindError("an outcome needs evidence")
        ps[prediction_id].update({"outcome": bool(came_true), "outcome_evidence": [evidence_id], "truth": "OBSERVATION"})
        self._save("predictions", ps)
        return dict(ps[prediction_id])

    def calibration(self):
        rows = [p for p in self._load("predictions").values() if p["outcome"] is not None]
        out = {}
        for d in CALIBRATION_DOMAINS:
            for band in ("LOW", "MEDIUM", "HIGH"):
                rs = [p for p in rows if p["domain"] == d and p["band"] == band]
                if rs:
                    out.setdefault(d, {})[band] = {"n": len(rs), "hit_rate": round(sum(1 for p in rs if p["outcome"]) / len(rs), 2)}
        flags = []
        for d, bands in out.items():
            h, l = bands.get("HIGH"), bands.get("LOW")
            if h and h["hit_rate"] < 0.5:
                flags.append({"domain": d, "finding": "OVERCONFIDENT_HIGH_BAND", "truth": "INFERENCE"})
            if l and l["hit_rate"] > 0.8:
                flags.append({"domain": d, "finding": "UNDERCONFIDENT_LOW_BAND", "truth": "INFERENCE"})
        return {"by_domain": out, "flags": flags, "resolved_predictions": len(rows), "truth": "DERIVED_VIEW" if rows else "UNKNOWN"}

    # -- 5.9 error memory -------------------------------------------------------------------------------------
    def record_error(self, kind, description, adjudicated_by, evidence_ids, recurrence_probe):
        if kind not in ERROR_KINDS:
            raise MetaMindError("unknown error kind %r" % (kind,))
        if not evidence_ids or not adjudicated_by or not recurrence_probe:
            raise MetaMindError("an error record needs evidence, an adjudicator and a recurrence probe")
        es = self._load("errors")
        eid = _id("err")
        es[eid] = {"error_id": eid, "kind": kind, "description": description, "adjudicated_by": adjudicated_by,
                   "evidence_ids": list(evidence_ids), "recurrence_probe": recurrence_probe, "recurrences": [],
                   "truth": "OBSERVATION", "at": _now()}
        self._save("errors", es)
        return dict(es[eid])

    def recurrence(self, error_id, evidence_id):
        es = self._load("errors")
        if error_id not in es:
            raise MetaMindError("unknown error %s" % error_id)
        es[error_id]["recurrences"].append({"evidence": evidence_id, "at": _now()})
        self._save("errors", es)
        return dict(es[error_id])

    def error_memory(self):
        rows = sorted(self._load("errors").values(), key=lambda e: e["at"])
        return {"errors": rows, "probes": [e["recurrence_probe"] for e in rows],
                "recurring": [e["error_id"] for e in rows if e["recurrences"]], "truth": "DERIVED_VIEW" if rows else "UNKNOWN"}

    # -- 5.10 staleness / invalidation ---------------------------------------------------------------------------
    def advance_source(self, source_id, new_version, evidence_id):
        """Record that a source moved to a new version. Dependent derived records
        become STALE in the next audit; nothing is silently republished."""
        if not evidence_id:
            raise MetaMindError("a source version change needs evidence")
        srcs = self._load("sources")
        prev = srcs.get(source_id)
        srcs[source_id] = new_version
        self._save("sources", srcs)
        self.audit.append({"event": "SOURCE_VERSION_ADVANCED", "universe_id": self.universe_id, "source": source_id,
                           "from": prev, "to": new_version, "evidence": evidence_id})
        return {"source_id": source_id, "previous": prev, "current": new_version}

    def stale_records(self):
        cur = self._load("sources")
        rows = [f for f in self.epistemic_audit(cur)["findings"] if f["kind"] == "OUTLIVED_SOURCE"]
        return {"stale": rows, "count": len(rows), "publishable": [], "truth": "DERIVED_VIEW",
                "note": "stale derived state is never published; re-derive from the current source version"}

    def publish_gate(self, store_file, record_id):
        """May this derived record be published? Refuses if its source moved on."""
        cur = self._load("sources")
        rec = self.mind.read_json(store_file, {}).get(record_id)
        if rec is None:
            raise MetaMindError("unknown record %s/%s" % (store_file, record_id))
        prov = rec.get("provenance") if isinstance(rec.get("provenance"), dict) else {}
        src, ver = prov.get("source_id"), prov.get("source_version")
        if src in cur and cur[src] != ver:
            self.audit.append({"event": "STALE_PUBLISH_REFUSED", "universe_id": self.universe_id, "store": store_file,
                               "record": record_id, "recorded_version": ver, "current_version": cur[src]})
            return {"publishable": False, "reason": "source %s is at %s, record derived from %s" % (src, cur[src], ver), "truth": "STALE"}
        return {"publishable": True, "truth": rec.get("truth")}
