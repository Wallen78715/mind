#!/usr/bin/env python3
"""MU mutation harness — constitution §11.4/§11.5, Founder M0 outcomes 4-6.

Verdicts: KILLED, SURVIVED, MALFORMED_MUTANT, HARNESS_ERROR, INFRA_ERROR,
TIMEOUT, NOT_APPLIED.

Per-mutant meta-evidence: anchor_found, bytes_changed, syntax_valid,
target_reachable (the mutated module was actually imported by the battery
run), battery_executed (tests ran, N > 0), verdict, failing tests.

Laws enforced here:
  crash ≠ kill        an error storm / import crash is MALFORMED_MUTANT
  unreachable ≠ kill  a mutant the battery never imported is NOT_APPLIED
  wrong target ≠ evidence   MU_EXPECTED_* is scrubbed for mutant copies so a
                            copy can never borrow the source tree's identity
Production code is never modified: every mutant runs in a disposable copy.
After the campaign, source worktree and index are re-checked and must be
byte-for-byte as before.

Usage:
  mu_mutation.py                 run MU mutants
  mu_mutation.py --inherited     also run captain-mind's 288 inherited mutants
  mu_mutation.py --sample N      random sample of N (seeded)
  mu_mutation.py --self-test     prove the harness produces every verdict
  mu_mutation.py --evidence PATH write JSON evidence to PATH
"""
import argparse
import hashlib
import json
import os
import py_compile
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERDICTS = ("KILLED", "SURVIVED", "WRONG_GUARD", "MALFORMED_MUTANT", "HARNESS_ERROR",
            "INFRA_ERROR", "TIMEOUT", "NOT_APPLIED")
STORM_RATIO = 0.9  # errors covering >= 90% of tests with zero failures = crash
_RAN_RE = re.compile(r"^Ran (\d+) tests?", re.M)
_FAILED_RE = re.compile(r"^FAILED \((.*)\)", re.M)
_ITEM_RE = re.compile(r"^(failures|errors)=(\d+)")
_FAILING_RE = re.compile(r"^(FAIL|ERROR): (\S+) \(([^)]+)\)", re.M)

# ---------------------------------------------------------------------------
# MU mutants (M0). Each: name, relative file, anchor, replacement, family.
# ---------------------------------------------------------------------------
MU_MUTATIONS = [
    # --- target identity ---------------------------------------------------
    ("m0_identity_package_root_check_removed", "mind_universe/target_identity.py",
     "        \"package_under_root\": bool(under),",
     "        \"package_under_root\": True,", "WRONG_TARGET_GREEN"),
    ("m0_identity_candidate_mismatch_ignored", "mind_universe/target_identity.py",
     "            if exp_head and exp_head != record[\"head\"]:\n                ok = False",
     "            if exp_head and exp_head != record[\"head\"]:\n                ok = True",
     "WRONG_TARGET_GREEN"),
    ("m0_identity_root_mismatch_ignored", "mind_universe/target_identity.py",
     "            if exp_root and os.path.realpath(exp_root) != os.path.realpath(root):\n                ok = False",
     "            if exp_root and os.path.realpath(exp_root) != os.path.realpath(root):\n                ok = True",
     "WRONG_TARGET_GREEN"),
    ("m0_identity_unverifiable_treated_as_match", "mind_universe/target_identity.py",
     "            record[\"candidate_match\"] = \"UNVERIFIABLE\"",
     "            record[\"candidate_match\"] = True", "WRONG_TARGET_GREEN"),
    ("m0_identity_toplevel_mismatch_ignored", "mind_universe/target_identity.py",
     "    if record[\"git\"] == \"AVAILABLE\" and record[\"toplevel_matches_root\"] is False:",
     "    if False:", "WRONG_TARGET_GREEN"),
    # --- runtime roots / writer lock ---------------------------------------
    ("m0_runtime_root_inside_source_allowed", "mind_universe/runtime_root.py",
     "        elif _inside(path, self.source_root):",
     "        elif False:", "SHARED_ROOT"),
    ("m0_runtime_root_shared_location_allowed", "mind_universe/runtime_root.py",
     "        if os.path.realpath(path) in shared:",
     "        if False:", "SHARED_ROOT"),
    ("m0_lock_second_writer_allowed", "mind_universe/runtime_root.py",
     "            if _pid_alive(pid):\n                self._audit(\"SECOND_WRITER_REFUSED\", holder_pid=pid,",
     "            if False:\n                self._audit(\"SECOND_WRITER_REFUSED\", holder_pid=pid,",
     "SECOND_WRITER"),
    ("m0_lock_corrupt_fails_open", "mind_universe/runtime_root.py",
     "                raise SecondWriterRefused(\n                    \"lock file is corrupt; refusing to assume ownership \"",
     "                os.remove(self.lock_path); continue\n                raise SecondWriterRefused(\n                    \"lock file is corrupt; refusing to assume ownership \"",
     "FAIL_OPEN"),
    ("m0_lock_not_exclusive", "mind_universe/runtime_root.py",
     "            fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)",
     "            fd = os.open(self.lock_path, os.O_CREAT | os.O_WRONLY)", "CONCURRENCY"),
    ("m0_lock_refusal_not_audited", "mind_universe/runtime_root.py",
     "                self._audit(\"SECOND_WRITER_REFUSED\", holder_pid=pid,\n                            holder_identity=existing.get(\"identity\"),\n                            requester=self.identity)",
     "                pass", "SILENT_REFUSAL"),
    # --- ownership firewall --------------------------------------------------
    ("m0_store_traversal_allowed", "mind_universe/ownership.py",
     "        if not isinstance(name, str) or not _NAME_RE.match(name) or \"..\" in name:",
     "        if not isinstance(name, str):", "PATH_TRAVERSAL"),
    ("m0_store_symlink_escape_allowed", "mind_universe/ownership.py",
     "        if os.path.dirname(real) != self._real_base:\n            self._refuse(name, \"target resolves outside owner namespace\")",
     "        pass", "PATH_TRAVERSAL"),
    ("m0_store_parent_realpath_check_removed", "mind_universe/ownership.py",
     "        if parent_real != self._real_base:\n            self._refuse(name, \"path escapes owner namespace\")",
     "        pass", "PATH_TRAVERSAL"),
    ("m0_store_captain_writable", "mind_universe/ownership.py",
     "MU_WRITABLE_OWNERS = (\"UNIVERSE\", \"MIND\")",
     "MU_WRITABLE_OWNERS = (\"UNIVERSE\", \"MIND\", \"CAPTAIN\")", "AUTHORITY_ESCALATION"),
    ("m0_census_audit_becomes_orphan", "mind_universe/ownership.py",
     "            elif parts[0] == OWNER_DIR[\"AUDIT\"] and len(parts) >= 2:\n                result[\"AUDIT\"].append(rel)",
     "            elif False:\n                result[\"AUDIT\"].append(rel)", "OWNERSHIP"),
    ("m0_store_violation_not_audited", "mind_universe/ownership.py",
     "        self.audit.append({\"event\": \"OWNERSHIP_VIOLATION_BLOCKED\",",
     "        _ = ({\"event\": \"OWNERSHIP_VIOLATION_BLOCKED\",", "SILENT_REFUSAL"),
    ("m0_universe_id_unvalidated", "mind_universe/ownership.py",
     "    if not isinstance(uid, str) or not _UID_RE.match(uid) or \"..\" in uid:",
     "    if not isinstance(uid, str):", "CROSS_UNIVERSE_LEAK"),
    ("m0_fingerprint_blind_to_changes", "mind_universe/ownership.py",
     "    changed = sorted(k for k in before if k in after and before[k] != after[k])",
     "    changed = []", "FINGERPRINT_BLIND"),
    ("m0_fingerprint_blind_to_removal", "mind_universe/ownership.py",
     "    removed = sorted(k for k in before if k not in after)",
     "    removed = []", "FINGERPRINT_BLIND"),
    ("m0_census_orphans_adopted", "mind_universe/ownership.py",
     "            else:\n                result[\"ORPHAN\"].append(rel)",
     "            else:\n                result[\"CAPTAIN\"].append(rel)", "OWNERSHIP"),
    # --- read-only adapters --------------------------------------------------
    ("m0_adapter_leaks_live_model", "mind_universe/adapters_readonly.py",
     "        self._approval_state = authority_model.approval_state",
     "        self._model = authority_model\n        self._approval_state = authority_model.approval_state",
     "WRITE_SURFACE"),
    ("m0_adapter_returns_live_statements", "mind_universe/adapters_readonly.py",
     "                \"statements\": copy.deepcopy(list(self._statements(subject))),",
     "                \"statements\": list(self._statements(subject)),", "DERIVED_TO_CANON"),
    ("m0_hz_adapter_pretends_connected", "mind_universe/adapters_readonly.py",
     "        return {\"universe_id\": self.universe_id, \"status\": str(self._status()),",
     "        return {\"universe_id\": self.universe_id, \"status\": \"CONNECTED\",", "CAPABILITY_LIE"),
    ("m0_hz_adapter_fabricates_value", "mind_universe/adapters_readonly.py",
     "                \"status\": str(self._status()), \"value\": None,\n                \"truth\": \"UNKNOWN\",",
     "                \"status\": str(self._status()), \"value\": {\"fabricated\": True},\n                \"truth\": \"OBSERVATION\",",
     "UNKNOWN_TO_KNOWN"),
    ("m0_capability_unknown_reported_as_observation", "mind_universe/adapters_readonly.py",
     "                    \"state\": \"UNKNOWN\", \"truth\": \"UNKNOWN\",",
     "                    \"state\": \"PROVEN\", \"truth\": \"OBSERVATION\",", "UNKNOWN_TO_KNOWN"),
    ("m0_write_surface_detector_blind", "mind_universe/adapters_readonly.py",
     "        if callable(getattr(obj, n, None)) and _WRITE_VERB_RE.match(n):",
     "        if False:", "WRITE_SURFACE"),
    # --- process forensics ---------------------------------------------------
    ("m0_forensics_session_exclusion_removed", "mind_universe/process_forensics.py",
     "            if my_session is not None and _session_of(pid) == my_session:",
     "            if False:", "SELF_MATCH"),
    ("m0_forensics_foreign_session_hidden", "mind_universe/process_forensics.py",
     "            else:\n                holders.append(rec)",
     "            else:\n                same_session.append(rec)", "SELF_MATCH"),
    ("m0_forensics_ignores_cwd_holders", "mind_universe/process_forensics.py",
     "        if _inside(os.path.realpath(cwd), root):\n            hit = \"cwd\"",
     "        if False:\n            hit = \"cwd\"", "SELF_MATCH"),
]

U1_MUTATIONS = [
    # --- epistemic absolutes (Founder §010/§116) ---------------------------
    ("u1_INFERENCE_TO_FACT", "mind_universe/epistemic.py",
     "        req = TRANSITIONS.get((item.truth, to))",
     "        req = TRANSITIONS.get((item.truth, to)) or (Authority.EVIDENCE if (item.truth, to) == (\"INFERENCE\", \"FACT\") else None)",
     "INFERENCE_TO_FACT"),
    ("u1_UNKNOWN_TO_FACT", "mind_universe/epistemic.py",
     "        req = TRANSITIONS.get((item.truth, to))",
     "        req = TRANSITIONS.get((item.truth, to)) or (Authority.EVIDENCE if (item.truth, to) == (\"UNKNOWN\", \"FACT\") else None)",
     "UNKNOWN_TO_KNOWN"),
    ("u1_UNKNOWN_TO_CANON", "mind_universe/epistemic.py",
     "        req = TRANSITIONS.get((item.truth, to))",
     "        req = TRANSITIONS.get((item.truth, to)) or (Authority.FOUNDER if (item.truth, to) == (\"UNKNOWN\", \"CANON\") else None)",
     "UNKNOWN_TO_CANON"),
    ("u1_CREATIVE_JUDGMENT_TO_FACT", "mind_universe/epistemic.py",
     "        req = TRANSITIONS.get((item.truth, to))",
     "        req = TRANSITIONS.get((item.truth, to)) or (Authority.EVIDENCE if (item.truth, to) == (\"CREATIVE_JUDGMENT\", \"FACT\") else None)",
     "CREATIVE_JUDGMENT_TO_FACT"),
    ("u1_CONFLICTED_TO_CANON", "mind_universe/epistemic.py",
     "        req = TRANSITIONS.get((item.truth, to))",
     "        req = TRANSITIONS.get((item.truth, to)) or (Authority.FOUNDER if (item.truth, to) == (\"CONFLICTED\", \"CANON\") else None)",
     "CONFLICTED_TO_RESOLVED"),
    ("u1_HYPOTHESIS_TO_FACT", "mind_universe/epistemic.py",
     "        req = TRANSITIONS.get((item.truth, to))",
     "        req = TRANSITIONS.get((item.truth, to)) or (Authority.EVIDENCE if (item.truth, to) == (\"HYPOTHESIS\", \"FACT\") else None)",
     "INFERENCE_TO_FACT"),
    ("u1_PROPOSAL_TO_FACT", "mind_universe/epistemic.py",
     "        req = TRANSITIONS.get((item.truth, to))",
     "        req = TRANSITIONS.get((item.truth, to)) or (Authority.EVIDENCE if (item.truth, to) == (\"PROPOSAL\", \"FACT\") else None)",
     "PROPOSAL_TO_CANON"),
    ("u1_CONFLICTED_resolves_without_adjudication", "mind_universe/epistemic.py",
     "    (\"CONFLICTED\", \"OBSERVATION\"): Authority.ADJUDICATION,",
     "    (\"CONFLICTED\", \"OBSERVATION\"): Authority.NONE,", "CONFLICTED_TO_RESOLVED"),
    ("u1_confidence_promotes", "mind_universe/epistemic.py",
     "        if req is None:\n            self._refuse(item, to, \"FORBIDDEN transition\", ForbiddenTransition)",
     "        if req is None and to == \"FACT\" and (item.confidence.get(\"value\") or 0) >= 0.9:\n            req = Authority.NONE\n        if req is None:\n            self._refuse(item, to, \"FORBIDDEN transition\", ForbiddenTransition)",
     "HIGH_CONFIDENCE_TO_FACT"),
    ("u1_estimated_confidence_can_be_certain", "mind_universe/epistemic.py",
     "not 0 < value <= 0.95:",
     "not 0 < value <= 1.0:", "FAKE_PRECISION"),
    ("u1_founder_statement_unverified", "mind_universe/epistemic.py",
     "            if self.authority_reader is not None:\n                sts = self.authority_reader.statements()[\"statements\"]",
     "            if False:\n                sts = self.authority_reader.statements()[\"statements\"]",
     "AUTHORITY_ESCALATION"),
    ("u1_captain_statement_counts_as_founder", "mind_universe/epistemic.py",
     "                if not any(s.get(\"id\") == sid and s.get(\"actor\") == \"EBRAHIM\" for s in sts):",
     "                if not any(s.get(\"id\") == sid for s in sts):", "AUTHORITY_ESCALATION"),
    ("u1_circular_evidence_accepted", "mind_universe/epistemic.py",
     "            if evidence_id == item.item_id or evidence_id in item.evidence_ids and \\",
     "            if False and \\", "CIRCULAR_EVIDENCE_ACCEPTED"),
    ("u1_direct_fact_creation", "mind_universe/epistemic.py",
     "        if truth in (\"FACT\", \"CANON\") and provenance.get(\"authority_level\") == \"NONE\":",
     "        if False:", "DERIVED_TO_CANON"),
    ("u1_source_families_not_collapsed", "mind_universe/epistemic.py",
     "        \"source_family\": source_family or source_id,  # §3.3 evidence independence",
     "        \"source_family\": source_id + str(_now()),", "CONSENSUS_TO_TRUTH"),
    ("u1_provenance_optional", "mind_universe/epistemic.py",
     "        if not isinstance(v, str) or not v:\n            raise ProvenanceRequired(",
     "        if False:\n            raise ProvenanceRequired(", "MISSING_PROVENANCE"),
    # --- universe ----------------------------------------------------------
    ("u1_cas_check_removed", "mind_universe/universe.py",
     "        if expected_version is not None and meta[\"canon_version\"] != expected_version:",
     "        if False:", "CONCURRENT_CANON"),
    ("u1_canon_lock_removed", "mind_universe/universe.py",
     "            fcntl.flock(fh, fcntl.LOCK_EX)\n            try:\n                yield",
     "            try:\n                yield", "CONCURRENT_CANON"),
    ("u1_supersede_partial_write_on_conflict", "mind_universe/universe.py",
     "            self._require_founder(founder_statement_id, \"supersede CANON fact\")\n            self._check_version(expected_version, fact_id)",
     "            self._require_founder(founder_statement_id, \"supersede CANON fact\")", "CONCURRENT_CANON"),
    ("u1_canon_without_founder", "mind_universe/universe.py",
     "        if not founder_statement_id:\n            self.audit.append({\"event\": \"CANON_MUTATION_REFUSED\"",
     "        if False:\n            self.audit.append({\"event\": \"CANON_MUTATION_REFUSED\"", "AUTHORITY_ESCALATION"),
    ("u1_counterfactual_merge_allowed", "mind_universe/universe.py",
     "        if b[\"kind\"] in (\"COUNTERFACTUAL\", \"EXPERIMENTAL\"):",
     "        if False:", "COUNTERFACTUAL_TO_CANON"),
    ("u1_branch_shadow_ignored", "mind_universe/universe.py",
     "        return fact[\"recorded_at\"] <= b[\"created_at\"] and fact[\"item_id\"] not in b.get(\"shadowed\", [])",
     "        return True", "COUNTERFACTUAL_LEAK"),
    ("u1_ambiguous_alias_picked", "mind_universe/universe.py",
     "                \"resolution\": \"UNIQUE\" if len(hits) == 1 else (\"NONE\" if not hits else \"AMBIGUOUS\")}",
     "                \"resolution\": \"UNIQUE\" if hits else \"NONE\"}", "ALIAS_CONFUSION"),
    ("u1_rename_breaks_identity", "mind_universe/universe.py",
     "        e[\"display_name\"] = new_display_name\n        e[\"names_history\"].append(new_display_name)",
     "        e[\"display_name\"] = new_display_name\n        e[\"aliases\"] = []", "ALIAS_CONFUSION"),
    ("u1_cross_universe_entity_accepted", "mind_universe/universe.py",
     "        if subject not in self._load(\"entities\"):\n            raise UnknownEntity(subject)",
     "        pass", "CROSS_UNIVERSE_LEAK"),
    ("u1_knowledge_before_fact_allowed", "mind_universe/universe.py",
     "        if kf is not None and vf is not None and kf < vf:",
     "        if False:", "TEMPORAL_PARADOX"),
    ("u1_historical_truth_is_current", "mind_universe/universe.py",
     "            if (vf is None or vf <= at) and (vt is None or at < vt):",
     "            if (vf is None or vf <= at):", "STALE_MEMORY_ACCEPTED"),
    ("u1_unknown_shown_in_world_state", "mind_universe/universe.py",
     "            if f[\"truth\"] == \"UNKNOWN\":\n                out[\"unknown\"].append(f[\"item_id\"]); continue",
     "            if False:\n                out[\"unknown\"].append(f[\"item_id\"]); continue", "UNKNOWN_TO_KNOWN"),
    ("u1_fact_created_as_canon", "mind_universe/universe.py",
     "        if t in (\"FACT\", \"CANON\"):\n            raise AuthorityRequired(\"facts are asserted",
     "        if False:\n            raise AuthorityRequired(\"facts are asserted", "DERIVED_TO_CANON"),
    ("u1_merge_closes_nothing", "mind_universe/universe.py",
     "        b[\"merged\"] = True; b[\"status\"] = \"MERGED\"",
     "        b[\"merged\"] = True", "BRANCH_LEAK"),
    ("u1_canon_version_not_recorded", "mind_universe/universe.py",
     "        cvs[rec[\"cv_id\"]] = rec\n        self._save(\"canon_versions\", cvs)",
     "        pass", "SILENT_OVERWRITE"),
]

U2_MUTATIONS = [
    ("u2_social_relay_same_instant_accepted", "mind_universe/knowledge.py",
     "            if src[\"acquired_at\"] >= at:\n                self._refuse(TelepathyRefused, \"TELEPATHY_REFUSED\", character=character_id,\n                             from_character=from_character, source_state=src_state,\n                             reason=\"source character acquired it at the same instant; cannot have relayed it yet\")",
     "            if False:\n                self._refuse(TelepathyRefused, \"TELEPATHY_REFUSED\", character=character_id,\n                             from_character=from_character, source_state=src_state,\n                             reason=\"source character acquired it at the same instant; cannot have relayed it yet\")", "TELEPATHY_REFUSED"),
    ("u2_system_knowledge_leaks_to_character", "mind_universe/knowledge.py",
     "        if not mine:\n            return {\"character\": character_id, \"state\": \"DOES_NOT_KNOW\", \"at\": at, \"basis\": None,",
     "        if not mine and any(self._pkey(i[\"proposition\"]) == key for i in self._load(\"system\").values()):\n            return {\"character\": character_id, \"state\": \"KNOWS\", \"at\": at, \"basis\": None, \"truth\": \"OBSERVATION\"}\n        if not mine:\n            return {\"character\": character_id, \"state\": \"DOES_NOT_KNOW\", \"at\": at, \"basis\": None,",
     "SYSTEM_TO_CHARACTER"),
    ("u2_audience_knowledge_leaks_to_character", "mind_universe/knowledge.py",
     "        if not mine:\n            return {\"character\": character_id, \"state\": \"DOES_NOT_KNOW\", \"at\": at, \"basis\": None,",
     "        if not mine and self.audience_knows(proposition, at, branch)[\"state\"] == \"KNOWS\":\n            return {\"character\": character_id, \"state\": \"KNOWS\", \"at\": at, \"basis\": None, \"truth\": \"OBSERVATION\"}\n        if not mine:\n            return {\"character\": character_id, \"state\": \"DOES_NOT_KNOW\", \"at\": at, \"basis\": None,",
     "AUDIENCE_TO_CHARACTER"),
    ("u2_world_truth_leaks_to_character", "mind_universe/knowledge.py",
     "        if not mine:\n            return {\"character\": character_id, \"state\": \"DOES_NOT_KNOW\", \"at\": at, \"basis\": None,",
     "        if not mine and self.world_truth(proposition, at, branch).get(\"agrees\"):\n            return {\"character\": character_id, \"state\": \"KNOWS\", \"at\": at, \"basis\": None, \"truth\": \"OBSERVATION\"}\n        if not mine:\n            return {\"character\": character_id, \"state\": \"DOES_NOT_KNOW\", \"at\": at, \"basis\": None,",
     "WORLD_TO_CHARACTER"),
    ("u2_false_belief_reported_as_knowledge", "mind_universe/knowledge.py",
     "            state = \"FALSE_BELIEF\"\n        elif",
     "            state = \"KNOWS\"\n        elif", "FALSE_BELIEF_TO_FACT"),
    ("u2_knows_without_world_support", "mind_universe/knowledge.py",
     "            state = \"BELIEVES\"  # cannot \"know\" what the world does not (yet/anymore) hold",
     "            state = \"KNOWS\"", "BELIEF_TO_WORLD_TRUTH"),
    ("u2_provenance_optional", "mind_universe/knowledge.py",
     "        if not provenance:\n            self._refuse(PathwayRequired, \"KNOWLEDGE_PROVENANCE_REQUIRED\"",
     "        if False:\n            self._refuse(PathwayRequired, \"KNOWLEDGE_PROVENANCE_REQUIRED\"", "MISSING_PROVENANCE"),
    ("u2_future_knowledge_leaks_backward", "mind_universe/knowledge.py",
     "                       and a[\"branch\"] == branch and a[\"at\"] <= at), key=lambda a: (a[\"at\"], a[\"recorded_at\"]))",
     "                       and a[\"branch\"] == branch), key=lambda a: (a[\"at\"], a[\"recorded_at\"]))", "TEMPORAL_LEAK"),
    ("u2_source_need_not_hold", "mind_universe/knowledge.py",
     "            if src_state not in HOLDING:",
     "            if False:", "TELEPATHY"),
    ("u2_pathway_unchecked", "mind_universe/knowledge.py",
     "        if pathway not in PATHWAYS:",
     "        if False:", "TELEPATHY"),
    ("u2_knowledge_before_fact_allowed", "mind_universe/knowledge.py",
     "            if wt[\"status\"] == \"NOT_YET\":",
     "            if False:", "TEMPORAL_LEAK"),
    ("u2_cross_character_leak", "mind_universe/knowledge.py",
     "                       if a[\"character\"] == character_id and self._pkey(a[\"proposition\"]) == key",
     "                       if self._pkey(a[\"proposition\"]) == key", "CROSS_CHARACTER_LEAK"),
    ("u2_cross_universe_character_accepted", "mind_universe/knowledge.py",
     "        e = self.universe.entity(cid)          # raises UnknownEntity across universes",
     "        e = {\"kind\": \"CHARACTER\"}", "CROSS_UNIVERSE_LEAK"),
    ("u2_forget_ignored", "mind_universe/knowledge.py",
     "                       and a[\"branch\"] == branch and a[\"at\"] <= at), key=lambda a: (a[\"at\"], a[\"recorded_at\"]))",
     "                       and a[\"branch\"] == branch and a[\"at\"] <= at and a[\"state\"] != \"DOES_NOT_KNOW\"), key=lambda a: (a[\"at\"], a[\"recorded_at\"]))",
     "STALE_MEMORY_ACCEPTED"),
    ("u2_irony_without_established_domains", "mind_universe/knowledge.py",
     "        established, why_not = self.irony_basis(wt, aud)",
     "        established, why_not = True, None", "IRONY_MANUFACTURED"),
    ("u2_everyone_is_a_knower", "mind_universe/knowledge.py",
     "            if st == \"KNOWS\":\n                out[\"knowers\"].append(c)",
     "            if st in (\"KNOWS\", \"DOES_NOT_KNOW\"):\n                out[\"knowers\"].append(c)", "SECRET_LEAK"),
    ("u2_self_conversation_allowed", "mind_universe/knowledge.py",
     "            if from_character == character_id:",
     "            if False:", "TELEPATHY"),
]

U3_MUTATIONS = [
    ("u3_adjacency_becomes_causality", "mind_universe/causality.py",
     "                and a[\"event_time\"] <= b[\"event_time\"], \"causal\": bool(found),",
     "                and a[\"event_time\"] <= b[\"event_time\"], \"causal\": True,", "FALSE_CAUSALITY"),
    ("u3_link_without_evidence_allowed", "mind_universe/causality.py",
     "        if not evidence_id or not mechanism or not provenance:",
     "        if False:", "FALSE_CAUSALITY"),
    ("u3_cause_after_effect_allowed", "mind_universe/causality.py",
     "        if c[\"event_time\"] is not None and e[\"event_time\"] is not None and kind != \"PREVENTS\" \\\n                and c[\"event_time\"] > e[\"event_time\"]:",
     "        if False:", "TEMPORAL_PARADOX"),
    ("u3_self_cause_allowed", "mind_universe/causality.py",
     "        if cause_event == effect_event:",
     "        if False:", "FALSE_CAUSALITY"),
    ("u3_link_created_as_fact", "mind_universe/causality.py",
     "        if truth not in (\"INFERENCE\", \"HYPOTHESIS\", \"OBSERVATION\"):",
     "        if False:", "INFERENCE_TO_FACT"),
    ("u3_traversal_unbounded", "mind_universe/causality.py",
     "            if d >= max_hops:\n                continue",
     "            if False:\n                continue", "UNBOUNDED_TRAVERSAL"),
    ("u3_cross_branch_event_changes_fact", "mind_universe/causality.py",
     "            if old[\"branch\"] != ev[\"branch\"]:",
     "            if False:", "BRANCH_LEAK"),
    ("u3_rule_invented_without_evidence", "mind_universe/causality.py",
     "        if not evidence_id or not provenance:\n            self.audit.append({\"event\": \"RULE_INVENTION_REFUSED\"",
     "        if False:\n            self.audit.append({\"event\": \"RULE_INVENTION_REFUSED\"", "RULE_INVENTED"),
    ("u3_rule_for_manufactures_rule", "mind_universe/causality.py",
     "                \"truth\": \"OBSERVATION\" if hits else \"UNKNOWN\",\n                \"note\": None if hits else \"no rule is known; the engine does not invent one\"}",
     "                \"truth\": \"OBSERVATION\",\n                \"note\": None}", "UNKNOWN_TO_KNOWN"),
    ("u3_contradiction_overlap_ignored", "mind_universe/causality.py",
     "                    if self._overlap(a, b):",
     "                    if True:", "FALSE_CONTRADICTION"),
    ("u3_contradiction_silently_repaired", "mind_universe/causality.py",
     "             \"at\": at, \"branch\": branch, \"truth\": \"INFERENCE\", \"repaired\": False, \"recorded_at\": _now()}",
     "             \"at\": at, \"branch\": branch, \"truth\": \"INFERENCE\", \"repaired\": True, \"recorded_at\": _now()}", "SILENT_REPAIR"),
    ("u3_finding_without_evidence", "mind_universe/causality.py",
     "                            {\"facts\": [a[\"item_id\"], b[\"item_id\"]]}, branch=branch))",
     "                            {\"facts\": []}, branch=branch))", "MISSING_EVIDENCE"),
    ("u3_forbidden_value_rule_ignored", "mind_universe/causality.py",
     "                if rule[\"kind\"] == \"FORBIDDEN_VALUE\" and f[\"claim\"][\"value\"] == rule[\"constraint\"]:",
     "                if False:", "MISSED_CONTRADICTION"),
    ("u3_knowledge_before_acquisition_ignored", "mind_universe/causality.py",
     "                if wt[\"status\"] == \"NOT_YET\":\n                    findings.append(self._finding(\"KNOWLEDGE_BEFORE_ACQUISITION\",",
     "                if False:\n                    findings.append(self._finding(\"KNOWLEDGE_BEFORE_ACQUISITION\",", "MISSED_CONTRADICTION"),
    ("u3_spatial_unknown_reported_known", "mind_universe/causality.py",
     "        return {\"entity\": entity_id, \"kind\": kind, \"relations\": rels, \"truth\": \"OBSERVATION\" if rels else \"UNKNOWN\",",
     "        return {\"entity\": entity_id, \"kind\": kind, \"relations\": rels, \"truth\": \"OBSERVATION\",", "UNKNOWN_TO_KNOWN"),
    ("u3_counterfactual_writes_main", "mind_universe/causality.py",
     "        cfs = self._load(\"counterfactuals\")\n        cid = _id(\"cfx\")",
     "        _e = self.universe._load(\"events\"); _e[event_id][\"occurred\"] = False; self.universe._save(\"events\", _e)\n        cfs = self._load(\"counterfactuals\")\n        cid = _id(\"cfx\")", "COUNTERFACTUAL_TO_CANON"),
    ("u3_counterfactual_propagates_without_links", "mind_universe/causality.py",
     "        deps = self.effects_of(event_id, kinds=(\"CAUSES\", \"REQUIRES\"), max_hops=max_hops)",
     "        deps = {\"effects\": [{\"event\": e, \"via\": None, \"kind\": \"ASSUMED\", \"hops\": 1, \"truth\": \"COUNTERFACTUAL\", \"strength\": \"UNKNOWN\"} for e in self.universe._load(\"events\") if e != event_id]}", "FALSE_CAUSALITY"),
]

M1_MUTATIONS = [
    ("m1_audience_leaks_backwards", "mind_universe/film_mind.py",
     "                 if self.knowledge._pkey(a[\"proposition\"]) == key and a[\"screen_order\"] <= s[\"screen_order\"]]",
     "                 if self.knowledge._pkey(a[\"proposition\"]) == key]", "FUTURE_REVEAL_LEAK"),
    ("m1_audience_uses_story_time", "mind_universe/film_mind.py",
     "               \"screen_order\": s[\"screen_order\"], \"provenance\": provenance, \"truth\": \"OBSERVATION\",",
     "               \"screen_order\": s[\"story_time\"] or 0, \"provenance\": provenance, \"truth\": \"OBSERVATION\",",
     "TWO_CLOCKS_COLLAPSED"),
    ("m1_character_state_from_audience", "mind_universe/film_mind.py",
     "        ch = self.knowledge.state_of(character_id, proposition, s[\"story_time\"], s[\"branch\"])[\"state\"]",
     "        ch = aud", "AUDIENCE_TO_CHARACTER"),
    ("m1_irony_without_established_domains", "mind_universe/film_mind.py",
     "        established, why_not = self.knowledge.irony_basis(world, aud)   # FINAL CLOSURE: one predicate for every irony path",
     "        established, why_not = True, None", "IRONY_MANUFACTURED"),
    ("m1_irony_with_unknown_scene_time", "mind_universe/film_mind.py",
     "        if s[\"story_time\"] is None:\n            return {\"scene_ref\": scene_ref, \"dramatic_irony\": False, \"truth\": \"UNKNOWN\",",
     "        if False:\n            return {\"scene_ref\": scene_ref, \"dramatic_irony\": False, \"truth\": \"UNKNOWN\",",
     "UNKNOWN_TO_KNOWN"),
    ("m1_dependency_without_evidence", "mind_universe/film_mind.py",
     "        if not evidence_id or not provenance:\n            self._refuse(EvidenceRequired, \"FALSE_DEPENDENCY_REFUSED\"",
     "        if False:\n            self._refuse(EvidenceRequired, \"FALSE_DEPENDENCY_REFUSED\"", "FALSE_CAUSALITY"),
    ("m1_dependency_becomes_canon", "mind_universe/film_mind.py",
     "        if truth not in (\"INFERENCE\", \"HYPOTHESIS\", \"OBSERVATION\", \"CREATIVE_JUDGMENT\"):",
     "        if False:", "DERIVED_TO_CANON"),
    ("m1_blast_radius_unbounded", "mind_universe/film_mind.py",
     "            if d >= max_hops:\n                continue\n            for dep in deps.values():\n                if dep[\"src\"] == cur",
     "            if False:\n                continue\n            for dep in deps.values():\n                if dep[\"src\"] == cur", "UNBOUNDED_TRAVERSAL"),
    ("m1_blast_radius_includes_unrelated", "mind_universe/film_mind.py",
     "                if dep[\"src\"] == cur and dep[\"dst\"] not in seen:",
     "                if dep[\"dst\"] not in seen:", "FALSE_CAUSALITY"),
    ("m1_purpose_without_evidence", "mind_universe/film_mind.py",
     "        if not evidence_id or not provenance:\n            self._refuse(EvidenceRequired, \"PURPOSE_EVIDENCE_REQUIRED\"",
     "        if False:\n            self._refuse(EvidenceRequired, \"PURPOSE_EVIDENCE_REQUIRED\"", "MISSING_EVIDENCE"),
    ("m1_purpose_becomes_fact", "mind_universe/film_mind.py",
     "                   \"provenance\": provenance, \"note\": note, \"truth\": \"CREATIVE_JUDGMENT\", \"recorded_at\": _now()}",
     "                   \"provenance\": provenance, \"note\": note, \"truth\": \"FACT\", \"recorded_at\": _now()}",
     "CREATIVE_JUDGMENT_TO_FACT"),
    ("m1_unknown_purpose_reported_known", "mind_universe/film_mind.py",
     "                \"truth\": \"CREATIVE_JUDGMENT\" if ps else \"UNKNOWN\", \"score\": None,",
     "                \"truth\": \"CREATIVE_JUDGMENT\", \"score\": None,", "UNKNOWN_TO_KNOWN"),
    ("m1_question_future_answer_leaks", "mind_universe/film_mind.py",
     "        evs = sorted((e for e in q[\"events\"] if e[\"screen_order\"] <= s[\"screen_order\"]), key=lambda e: e[\"screen_order\"])",
     "        evs = sorted(q[\"events\"], key=lambda e: e[\"screen_order\"])", "FUTURE_REVEAL_LEAK"),
    ("m1_question_answered_before_opened", "mind_universe/film_mind.py",
     "        if s[\"screen_order\"] < q[\"opened_order\"]:\n            self._refuse(FilmMindError, \"QUESTION_ANSWERED_BEFORE_OPENED\"",
     "        if False:\n            self._refuse(FilmMindError, \"QUESTION_ANSWERED_BEFORE_OPENED\"", "TEMPORAL_LEAK"),
    ("m1_setup_payoff_manufactured", "mind_universe/film_mind.py",
     "            if \"SETUP\" in roles and \"PAYOFF\" not in roles:",
     "            if False:", "MISSED_FINDING"),
    ("m1_orphan_analysis_becomes_defect", "mind_universe/film_mind.py",
     "               \"possible_over_repetition\": [], \"truth\": \"CREATIVE_JUDGMENT\",",
     "               \"possible_over_repetition\": [], \"truth\": \"FACT\",", "CREATIVE_JUDGMENT_TO_FACT"),
    ("m1_mark_without_evidence", "mind_universe/film_mind.py",
     "        if not evidence_id or not provenance:\n            self._refuse(EvidenceRequired, \"SETUP_PAYOFF_EVIDENCE_REQUIRED\"",
     "        if False:\n            self._refuse(EvidenceRequired, \"SETUP_PAYOFF_EVIDENCE_REQUIRED\"", "MISSING_EVIDENCE"),
    ("m1_scene_node_can_be_canon", "mind_universe/film_mind.py",
     "        if truth in (\"FACT\", \"CANON\"):\n            self._refuse(FilmMindError, \"DERIVED_NODE_CANNOT_BE_CANON\"",
     "        if False:\n            self._refuse(FilmMindError, \"DERIVED_NODE_CANNOT_BE_CANON\"", "DERIVED_TO_CANON"),
    ("m1_scene_screen_order_collision", "mind_universe/film_mind.py",
     "            if any(s[\"screen_order\"] == screen_order and s[\"branch\"] == branch for s in live.values()):",
     "            if False:", "AMBIGUOUS_ORDER"),
    ("m1_unknown_entity_scene_accepted", "mind_universe/film_mind.py",
     "        for c in characters:\n            self.universe.entity(c)",
     "        pass", "CROSS_UNIVERSE_LEAK"),
]

M2_MUTATIONS = [
    ("m2_emotion_without_source", "mind_universe/character_mind.py",
     "        ver = self._need(evidence_id, provenance, \"EMOTION_INVENTED_WITHOUT_SOURCE\", character=character_id,\n                         scene_ref=scene_ref)",
     "        ver = None", "EMOTION_INVENTED"),
    ("m2_emotion_scalar_accepted", "mind_universe/character_mind.py",
     "        if isinstance(state, (int, float)) and not isinstance(state, bool):",
     "        if False:", "FAKE_SCALAR"),
    ("m2_motivation_invented", "mind_universe/character_mind.py",
     "        if klass != \"UNKNOWN\":\n            self._need(evidence_id, provenance, \"MOTIVATION_INVENTION_REFUSED\"",
     "        if False:\n            self._need(evidence_id, provenance, \"MOTIVATION_INVENTION_REFUSED\"", "MOTIVATION_INVENTED"),
    ("m2_why_invents_motive", "mind_universe/character_mind.py",
     "            return {\"character\": character_id, \"scene_ref\": scene_ref, \"action\": action, \"class\": \"UNKNOWN\",\n                    \"motive\": None, \"truth\": \"UNKNOWN\", \"candidates\": [],",
     "            return {\"character\": character_id, \"scene_ref\": scene_ref, \"action\": action, \"class\": \"SUPPORTED_INFERENCE\",\n                    \"motive\": \"assumed\", \"truth\": \"INFERENCE\", \"candidates\": [],", "MOTIVATION_INVENTED"),
    ("m2_subtext_canon_allowed", "mind_universe/character_mind.py",
     "        if canonical:\n            self._refuse(CharacterMindError, \"SUBTEXT_CANON_REFUSED\"",
     "        if False:\n            self._refuse(CharacterMindError, \"SUBTEXT_CANON_REFUSED\"", "INTERPRETATION_TO_CANON"),
    ("m2_subtext_reported_as_canon", "mind_universe/character_mind.py",
     "                   \"evidence_ids\": [evidence_id], \"provenance\": provenance, \"truth\": \"CREATIVE_JUDGMENT\",\n                   \"recorded_at\": _now()}",
     "                   \"evidence_ids\": [evidence_id], \"provenance\": provenance, \"truth\": \"CANON\",\n                   \"recorded_at\": _now()}", "INTERPRETATION_TO_CANON"),
    ("m2_relationship_measurement", "mind_universe/character_mind.py",
     "        return {\"a\": a, \"b\": b, \"dimensions\": by_dim, \"measurement\": None,",
     "        return {\"a\": a, \"b\": b, \"dimensions\": by_dim, \"measurement\": 0.5,", "RELATIONSHIP_TO_FACT"),
    ("m2_agency_score", "mind_universe/character_mind.py",
     "        return {\"character\": character_id, \"outcomes\": rows, \"counts\": counts, \"score\": None,",
     "        return {\"character\": character_id, \"outcomes\": rows, \"counts\": counts, \"score\": sum(counts.values()),", "UNIVERSAL_SCORE"),
    ("m2_knowledge_dimension_asserted", "mind_universe/character_mind.py",
     "        if dimension == \"KNOWLEDGE\":\n            self._refuse(CharacterMindError, \"KNOWLEDGE_DIMENSION_IS_READ_FROM_U2\"",
     "        if False:\n            self._refuse(CharacterMindError, \"KNOWLEDGE_DIMENSION_IS_READ_FROM_U2\"", "KNOWLEDGE_CONTAMINATION"),
    ("m2_knowledge_contamination", "mind_universe/character_mind.py",
     "                    st = self.knowledge.state_of(character_id, p, sc[\"story_time\"], sc[\"branch\"])[\"state\"]",
     "                    st = \"KNOWS\"", "KNOWLEDGE_CONTAMINATION"),
    ("m2_stale_ignored", "mind_universe/character_mind.py",
     "                if cur is not None and cur != e[\"source_version\"]:",
     "                if False:", "STALE_MEMORY_ACCEPTED"),
    ("m2_power_invented_without_evidence", "mind_universe/character_mind.py",
     "            return {\"a\": a, \"b\": b, \"scene_ref\": scene_ref, \"leverage\": \"UNKNOWN\", \"truth\": \"UNKNOWN\", \"evidence\": []}",
     "            return {\"a\": a, \"b\": b, \"scene_ref\": scene_ref, \"leverage\": a, \"truth\": \"INFERENCE\", \"evidence\": []}", "UNKNOWN_TO_KNOWN"),
    ("m2_power_future_evidence_leaks", "mind_universe/character_mind.py",
     "                and r[\"dimension\"] == \"POWER\" and r[\"screen_order\"] <= s[\"screen_order\"]]",
     "                and r[\"dimension\"] == \"POWER\"]", "FUTURE_LEAK"),
    ("m2_says_vs_knows_ignores_u2", "mind_universe/character_mind.py",
     "        st = self.knowledge.state_of(line[\"character\"], proposition_claimed, scene_story_time)[\"state\"]",
     "        st = \"KNOWS\"", "KNOWLEDGE_CONTAMINATION"),
    ("m2_transition_always_supported", "mind_universe/character_mind.py",
     "            supported = a[\"state\"] == b[\"state\"] or bool(b[\"cause\"])",
     "            supported = True", "EMOTION_INVENTED"),
    ("m2_story_order_collapsed_to_screen", "mind_universe/character_mind.py",
     "        placed = sorted((e for e in rows if live_time[e[\"emotion_id\"]] is not None), key=lambda e: (live_time[e[\"emotion_id\"]], e[\"screen_order\"]))",
     "        placed = sorted((e for e in rows if live_time[e[\"emotion_id\"]] is not None), key=lambda e: e[\"screen_order\"])", "CLOCK_COLLAPSE"),
    ("m2_unplaced_scenes_hidden", "mind_universe/character_mind.py",
     "        unplaced = [e[\"scene_ref\"] for e in rows if live_time[e[\"emotion_id\"]] is None]",
     "        unplaced = []", "SILENT_OMISSION"),
    ("m2_self_relationship_allowed", "mind_universe/character_mind.py",
     "        if a == b:\n            raise CharacterMindError(\"a relationship needs two characters\")",
     "        pass", "MALFORMED_INPUT"),
]

M2_STALENESS_MUTATIONS = [   # MU-REHEARSAL-02 finding: story_time must be resolved live, never trusted as a stale snapshot
    ("m2_says_vs_knows_trusts_stale_snapshot", "mind_universe/character_mind.py",
     "        scene_story_time = self.film.scene(line[\"scene_ref\"])[\"story_time\"]",
     "        scene_story_time = line[\"story_time\"]", "STALE_DERIVED_STATE"),
    ("m2_emotional_continuity_trusts_stale_snapshot", "mind_universe/character_mind.py",
     "        live_time = {e[\"emotion_id\"]: self.film.scene(e[\"scene_ref\"])[\"story_time\"] for e in rows}",
     "        live_time = {e[\"emotion_id\"]: e[\"story_time\"] for e in rows}", "STALE_DERIVED_STATE"),
    ("pm_continuity_report_trusts_stale_snapshot", "mind_universe/production_mind.py",
     "                    live_time[ref] = self.film.scene(ref)[\"story_time\"]",
     "                    live_time[ref] = a[\"story_time\"]", "STALE_DERIVED_STATE"),
    ("pm_continuity_crashes_on_removed_scene", "mind_universe/production_mind.py",
     "                try:\n                    live_time[ref] = self.film.scene(ref)[\"story_time\"]\n                except FilmMindError:   # MIND-NEXT-02: a missing/retired scene reads as unknown time; a corrupt store propagates\n                    live_time[ref] = None",
     "                live_time[ref] = self.film.scene(ref)[\"story_time\"]", "BRIEFING_DIES_AFTER_DRAFT_IMPORT"),
]

M3_MUTATIONS = [
    ("m3_distance_fabricated", "mind_universe/staging_mind.py",
     "            return {\"a\": zone_a, \"b\": zone_b, \"distance\": None, \"truth\": \"UNKNOWN\", \"note\": \"unknown geometry stays unknown\"}",
     "            return {\"a\": zone_a, \"b\": zone_b, \"distance\": 1.0, \"truth\": \"OBSERVATION\", \"note\": \"guessed\"}", "GEOMETRY_FABRICATED"),
    ("m3_visibility_assumed_across_zones", "mind_universe/staging_mind.py",
     "        return {\"a\": a, \"b\": b, \"scene_ref\": scene_ref, \"visible\": None, \"truth\": \"UNKNOWN\",\n                \"note\": \"different zones",
     "        return {\"a\": a, \"b\": b, \"scene_ref\": scene_ref, \"visible\": True, \"truth\": \"INFERENCE\",\n                \"note\": \"different zones", "GEOMETRY_FABRICATED"),
    ("m3_position_without_source", "mind_universe/staging_mind.py",
     "        self._need(evidence_id, provenance, \"POSITION_SOURCE_REQUIRED\", character=character_id, scene_ref=scene_ref)",
     "        pass", "MISSING_PROVENANCE"),
    ("m3_unknown_zone_accepted", "mind_universe/staging_mind.py",
     "        if zone != OFF and \"%s/%s\" % (location_id, zone) not in self._load(\"zones\"):",
     "        if False:", "GEOMETRY_FABRICATED"),
    ("m3_geography_break_repaired", "mind_universe/staging_mind.py",
     "                                         \"evidence\": ex[\"evidence_ids\"] + en[\"evidence_ids\"], \"truth\": \"INFERENCE\",\n                                         \"repaired\": False})",
     "                                         \"evidence\": ex[\"evidence_ids\"] + en[\"evidence_ids\"], \"truth\": \"INFERENCE\",\n                                         \"repaired\": True})", "SILENT_REPAIR"),
    ("m3_geography_unknown_hidden", "mind_universe/staging_mind.py",
     "                    elif conn is None:",
     "                    elif False:", "UNKNOWN_HIDDEN"),
    ("m3_connectivity_assumed", "mind_universe/staging_mind.py",
     "            return zb in a[\"connected_to\"]\n        return None",
     "            return zb in a[\"connected_to\"]\n        return True", "GEOMETRY_FABRICATED"),
    ("m3_beats_forced", "mind_universe/staging_mind.py",
     "        return {\"scene_ref\": scene_ref, \"beats\": bs, \"segmented\": bool(bs), \"truth\": \"OBSERVATION\" if bs else \"UNKNOWN\",",
     "        return {\"scene_ref\": scene_ref, \"beats\": bs, \"segmented\": True, \"truth\": \"OBSERVATION\",", "FORCED_SEGMENTATION"),
    ("m3_brief_claims_canon", "mind_universe/staging_mind.py",
     "        brief = {\"character\": character_id, \"scene_ref\": scene_ref, \"truth\": \"PROPOSAL\",",
     "        brief = {\"character\": character_id, \"scene_ref\": scene_ref, \"truth\": \"CANON\",", "PROPOSAL_TO_CANON"),
    ("m3_brief_knowledge_telepathy", "mind_universe/staging_mind.py",
     "            brief[\"knowledge\"] = {self.knowledge._pkey(p): self.knowledge.state_of(character_id, p, s[\"story_time\"], s[\"branch\"])[\"state\"]",
     "            brief[\"knowledge\"] = {self.knowledge._pkey(p): \"KNOWS\"", "TELEPATHY"),
    ("m3_brief_time_unknown_pretends", "mind_universe/staging_mind.py",
     "        if s[\"story_time\"] is None:\n            brief[\"knowledge\"] = {\"truth\": \"UNKNOWN\", \"note\": \"scene story time unknown; knowledge cannot be placed\"}",
     "        if False:\n            brief[\"knowledge\"] = {\"truth\": \"UNKNOWN\", \"note\": \"scene story time unknown; knowledge cannot be placed\"}", "UNKNOWN_TO_KNOWN"),
    ("m3_screen_direction_unchecked", "mind_universe/staging_mind.py",
     "        if screen_direction not in SCREEN_DIRECTIONS:",
     "        if False:", "MALFORMED_ENUM"),
    ("m3_entrance_exit_misclassified", "mind_universe/staging_mind.py",
     "                   \"kind\": \"ENTRANCE\" if from_zone == OFF else (\"EXIT\" if to_zone == OFF else \"MOVE\"),",
     "                   \"kind\": \"MOVE\",", "MISCLASSIFICATION"),
]

X1_MUTATIONS = [
    ("x1_audience_lead_ignores_screen_order", "mind_universe/cross_checks.py",
     "            if a[\"screen_order\"] <= s[\"screen_order\"]:\n                known[",
     "            if True:\n                known[", "FUTURE_REVEAL_LEAK"),
    ("x1_audience_lead_telepathy", "mind_universe/cross_checks.py",
     "            st = self.knowledge.state_of(character_id, p, s[\"story_time\"], s[\"branch\"])[\"state\"]\n            world =",
     "            st = \"KNOWS\"\n            world =", "TELEPATHY"),
    ("x1_lead_unknown_time_pretends", "mind_universe/cross_checks.py",
     "        if s[\"story_time\"] is None:\n            return {\"scene_ref\": scene_ref, \"character\": character_id, \"lead\": [], \"truth\": \"UNKNOWN\",",
     "        if False:\n            return {\"scene_ref\": scene_ref, \"character\": character_id, \"lead\": [], \"truth\": \"UNKNOWN\",", "UNKNOWN_TO_KNOWN"),
    ("x1_information_load_counts_repeats", "mind_universe/cross_checks.py",
     "                if k not in seen:\n                    seen.add(k)\n                    new.append(a[\"proposition\"])",
     "                seen.add(k)\n                new.append(a[\"proposition\"])", "DOUBLE_COUNT"),
    ("x1_audit_ignores_claims", "mind_universe/cross_checks.py",
     "            for p in l.get(\"claims\") or []:",
     "            for p in []:", "SILENT_OMISSION"),
    ("x1_emotion_check_ignores_state", "mind_universe/cross_checks.py",
     "            if st in (\"DOES_NOT_KNOW\",):",
     "            if False:", "MISSED_FINDING"),
]

M4_MUTATIONS = [
    ("m4_intent_without_evidence", "mind_universe/camera_mind.py",
     "        self._need(evidence_id, provenance, \"CAMERA_INTENT_SOURCE_REQUIRED\", shot_id=shot_id, kind=kind)",
     "        pass", "MISSING_PROVENANCE"),
    ("m4_intent_purpose_unasserted_allowed", "mind_universe/camera_mind.py",
     "        if kind == \"SCENE_PURPOSE\" and target not in self.film.purposes_of(shots[shot_id][\"scene_ref\"])[\"purposes\"]:",
     "        if False:", "MANUFACTURED_INTENT"),
    ("m4_why_shot_invents_purpose", "mind_universe/camera_mind.py",
     "        return {\"shot_id\": shot_id, \"intentions\": its, \"truth\": \"CREATIVE_JUDGMENT\" if its else \"UNKNOWN\",",
     "        return {\"shot_id\": shot_id, \"intentions\": its, \"truth\": \"CREATIVE_JUDGMENT\",", "UNKNOWN_TO_KNOWN"),
    ("m4_planned_counts_as_available", "mind_universe/camera_mind.py",
     "        shots = self.shots_of(scene_ref, material)\n        ops = sorted(",
     "        shots = self.shots_of(scene_ref, None)\n        ops = sorted(", "SIMULATION_AS_REALITY"),
    ("m4_conventional_coverage_as_law", "mind_universe/camera_mind.py",
     "            return {\"scene_ref\": scene_ref, \"material\": material, \"options\": [], \"truth\": \"UNKNOWN\",",
     "            return {\"scene_ref\": scene_ref, \"material\": material, \"options\": [{\"option_id\": None, \"description\": \"master+singles expected\", \"needs\": [], \"status\": \"UNSUPPORTED\"}], \"truth\": \"INFERENCE\",", "CONVENTION_AS_LAW"),
    ("m4_material_change_without_evidence", "mind_universe/camera_mind.py",
     "        self._need(evidence_id, provenance, \"MATERIAL_EVIDENCE_REQUIRED\", shot_id=shot_id, material=material)",
     "        pass", "SIMULATION_AS_REALITY"),
    ("m4_necessity_deletes", "mind_universe/camera_mind.py",
     "        return {\"scene_ref\": scene_ref, \"shots\": out, \"deleted\": [], \"truth\": \"DERIVED_VIEW\",",
     "        _d = [x[\"shot_id\"] for x in out if x[\"verdict\"] == \"POSSIBLY_REDUNDANT\"]; _s = self._load(\"shots\"); [_s.pop(i, None) for i in _d]; self._save(\"shots\", _s)\n        return {\"scene_ref\": scene_ref, \"shots\": out, \"deleted\": _d, \"truth\": \"DERIVED_VIEW\",", "AUTO_DELETE"),
    ("m4_redundant_marked_unique", "mind_universe/camera_mind.py",
     "            elif unique:\n                verdict = \"UNIQUE_VALUE\"\n            else:\n                verdict = \"POSSIBLY_REDUNDANT\"",
     "            else:\n                verdict = \"UNIQUE_VALUE\"", "MISCLASSIFICATION"),
    ("m4_style_cloning_allowed", "mind_universe/camera_mind.py",
     "        if style_of:\n            self._refuse(CameraMindError, \"STYLE_CLONING_REFUSED\"",
     "        if False:\n            self._refuse(CameraMindError, \"STYLE_CLONING_REFUSED\"", "STYLE_CLONING"),
    ("m4_grammar_approval_unverified", "mind_universe/camera_mind.py",
     "        return any(s.get(\"id\") == statement_id and s.get(\"actor\") == \"EBRAHIM\" for s in sts)",
     "        return True", "AUTHORITY_ESCALATION"),
    ("m4_grammar_captain_approves", "mind_universe/camera_mind.py",
     "        return any(s.get(\"id\") == statement_id and s.get(\"actor\") == \"EBRAHIM\" for s in sts)",
     "        return any(s.get(\"id\") == statement_id for s in sts)", "AUTHORITY_ESCALATION"),
    ("m4_motif_intent_assumed", "mind_universe/camera_mind.py",
     "                   \"provenance\": provenance, \"intentionality\": \"UNKNOWN\", \"intent_evidence\": [],",
     "                   \"provenance\": provenance, \"intentionality\": \"INTENDED\", \"intent_evidence\": [],", "MANUFACTURED_INTENT"),
    ("m4_single_occurrence_is_rhyme", "mind_universe/camera_mind.py",
     "            if len(rows) >= min_occurrences:",
     "            if True:", "FALSE_PATTERN"),
    ("m4_shot_without_source", "mind_universe/camera_mind.py",
     "        self._need(evidence_id, provenance, \"SHOT_SOURCE_REQUIRED\", scene_ref=scene_ref, label=label)",
     "        pass", "MISSING_PROVENANCE"),
]

M5_MUTATIONS = [
    ("m5_assembly_from_planned_material", "mind_universe/editorial_mind.py",
     "            if sh[\"material\"] != \"AVAILABLE\":",
     "            if False:", "SIMULATION_AS_REALITY"),
    ("m5_simulation_promoted_to_picture", "mind_universe/editorial_mind.py",
     "        self._refuse(SimulationLaw, \"SIMULATION_PROMOTION_REFUSED\", assembly_id=assembly_id,",
     "        _a = self._load(\"assemblies\"); _a[assembly_id][\"status\"] = \"PICTURE\"; self._save(\"assemblies\", _a); return\n        self._refuse(SimulationLaw, \"SIMULATION_PROMOTION_REFUSED\", assembly_id=assembly_id,", "SIMULATION_AS_REALITY"),
    ("m5_assembly_wrong_scene_allowed", "mind_universe/editorial_mind.py",
     "            if sh[\"scene_ref\"] != scene_ref:",
     "            if False:", "CROSS_SCENE_LEAK"),
    ("m5_option_space_lists_planned", "mind_universe/editorial_mind.py",
     "        avail = [sh[\"shot_id\"] for sh in self.camera.shots_of(scene_ref, \"AVAILABLE\")]",
     "        avail = [sh[\"shot_id\"] for sh in self.camera.shots_of(scene_ref)]", "SIMULATION_AS_REALITY"),
    ("m5_non_consecutive_transition", "mind_universe/editorial_mind.py",
     "        if b[\"screen_order\"] != a[\"screen_order\"] + 1:",
     "        if False:", "CLOCK_COLLAPSE"),
    ("m5_axes_assumed_evidenced", "mind_universe/editorial_mind.py",
     "                             \"axes\": {ax: (\"EVIDENCED\" if v else \"UNKNOWN\") for ax, v in t[\"axes\"].items()},",
     "                             \"axes\": {ax: \"EVIDENCED\" for ax, v in t[\"axes\"].items()},", "UNKNOWN_TO_KNOWN"),
    ("m5_pacing_norm_applied", "mind_universe/editorial_mind.py",
     "        return {\"transitions\": rows, \"norm\": None, \"truth\": \"DERIVED_VIEW\",",
     "        return {\"transitions\": rows, \"norm\": \"3-act\", \"truth\": \"DERIVED_VIEW\",", "UNIVERSAL_NORM"),
    ("m5_sound_link_pov_unvalidated", "mind_universe/editorial_mind.py",
     "        if link == \"POV\":\n            self.universe.entity(target)",
     "        pass", "CROSS_UNIVERSE_LEAK"),
    ("m5_sound_function_invented", "mind_universe/editorial_mind.py",
     "                        \"function\": \"UNKNOWN\" if not mine else \"LINKED\"})",
     "                        \"function\": \"LINKED\"})", "UNKNOWN_TO_KNOWN"),
    ("m5_temp_equals_cleared", "mind_universe/editorial_mind.py",
     "        if clearance == \"CLEARED\":\n            if not evidence_id or not provenance:",
     "        if clearance == \"CLEARED\":\n            if False:", "TEMP_EQUALS_CLEARED"),
    ("m5_approval_clears_cue", "mind_universe/editorial_mind.py",
     "        aps[aid] = {\"approval_id\": aid, \"cue_id\": cue_id, \"approver\": approver, \"evidence_ids\": [evidence_id],",
     "        _c = self._load(\"cues\"); _c[cue_id][\"clearance\"] = \"CLEARED\"; self._save(\"cues\", _c)\n        aps[aid] = {\"approval_id\": aid, \"cue_id\": cue_id, \"approver\": approver, \"evidence_ids\": [evidence_id],", "TEMP_EQUALS_CLEARED"),
    ("m5_temp_love_never_flagged", "mind_universe/editorial_mind.py",
     "            if c[\"clearance\"] == \"TEMP\" and n >= temp_love_threshold:",
     "            if False:", "MISSED_FINDING"),
    ("m5_uncleared_usable_as_final", "mind_universe/editorial_mind.py",
     "                         \"approvals\": n, \"flags\": flags, \"usable_as_final\": c[\"clearance\"] == \"CLEARED\",",
     "                         \"approvals\": n, \"flags\": flags, \"usable_as_final\": True,", "TEMP_EQUALS_CLEARED"),
]

M6_MUTATIONS = [
    ("m6_continuity_repairs", "mind_universe/production_mind.py",
     "                                     \"explained_by\": [e[\"event_id\"] for e in between], \"truth\": \"INFERENCE\", \"repaired\": False})",
     "                                     \"explained_by\": [e[\"event_id\"] for e in between], \"truth\": \"INFERENCE\", \"repaired\": True})", "SILENT_REPAIR"),
    ("m6_unexplained_change_marked_explained", "mind_universe/production_mind.py",
     "                    findings.append({\"finding_id\": _id(\"cfd\"), \"kind\": \"ATTRIBUTE_CHANGE_\" + (\"EXPLAINED\" if between else \"UNEXPLAINED\"),",
     "                    findings.append({\"finding_id\": _id(\"cfd\"), \"kind\": \"ATTRIBUTE_CHANGE_EXPLAINED\",", "MISSED_FINDING"),
    ("m6_dialogue_findings_dropped", "mind_universe/production_mind.py",
     "                if r[\"verdict\"] in (\"UNSUPPORTED_CLAIM\", \"POSSIBLE_LIE_OR_ERROR\"):",
     "                if False:", "MISSED_FINDING"),
    ("m6_capability_asserted_not_read", "mind_universe/production_mind.py",
     "            if cap[\"truth\"] == \"UNKNOWN\":\n                self._refuse(ProductionMindError, \"CAPABILITY_UNKNOWN\"",
     "            if False:\n                self._refuse(ProductionMindError, \"CAPABILITY_UNKNOWN\"", "CAPABILITY_FABRICATED"),
    ("m6_capability_friction_without_registry", "mind_universe/production_mind.py",
     "            if not capability_id or self.capability_reader is None:",
     "            if False:", "CAPABILITY_FABRICATED"),
    ("m6_taste_as_constraint", "mind_universe/production_mind.py",
     "        if any(m in text for m in TASTE_MARKERS):",
     "        if False:", "TASTE_PROVEN"),
    ("m6_non_formal_domain_accepted", "mind_universe/production_mind.py",
     "        if domain not in FORMAL_DOMAINS:",
     "        if False:", "TASTE_PROVEN"),
    ("m6_impossible_uses_observation_as_world", "mind_universe/production_mind.py",
     "        canon = [f for f in self.universe._load(\"facts\").values() if f[\"truth\"] in (\"CANON\", \"FACT\")",
     "        canon = [f for f in self.universe._load(\"facts\").values() if f[\"truth\"] in (\"CANON\", \"FACT\", \"OBSERVATION\")", "OBSERVATION_AS_FACT"),
    ("m6_impossible_resolves_by_writing_canon", "mind_universe/production_mind.py",
     "        return {\"contradiction_sets\": sets, \"impossible\": bool(sets), \"truth\": \"DERIVED_VIEW\",",
     "        _f = self.universe._load(\"facts\")\n        for _s in sets:\n            for _i in _s[\"minimal_set\"]:\n                if _i in _f: _f[_i][\"claim\"][\"value\"] = _s[\"values\"][0]\n        self.universe._save(\"facts\", _f)\n        return {\"contradiction_sets\": sets, \"impossible\": bool(sets), \"truth\": \"DERIVED_VIEW\",", "CANON_WRITE_BY_MIND"),
    ("m6_blast_radius_ignores_graph", "mind_universe/production_mind.py",
     "        br = self.film.what_breaks_if_removed(node_id, max_hops=max_hops)",
     "        br = {\"breaks\": [], \"count\": 0}", "MISSED_FINDING"),
    ("m6_blocked_decision_decidable", "mind_universe/production_mind.py",
     "            if d[\"blocked_by\"]:\n                self._refuse(ProductionMindError, \"DECISION_BLOCKED\"",
     "            if False:\n                self._refuse(ProductionMindError, \"DECISION_BLOCKED\"", "DEPENDENCY_IGNORED"),
    ("m6_decision_without_founder", "mind_universe/production_mind.py",
     "        authorised = any(s.get(\"type\") in self.FOUNDER_DECISION_STATEMENT_TYPES for s in matched)",
     "        authorised = True", "AUTHORITY_ESCALATION"),
    ("m6_captain_decides", "mind_universe/production_mind.py",
     "        matched = [s for s in sts if s.get(\"id\") == founder_statement_id and s.get(\"actor\") == \"EBRAHIM\"]\n        authorised = any(s.get(\"type\") in self.FOUNDER_DECISION_STATEMENT_TYPES for s in matched)",
     "        matched = [s for s in sts if s.get(\"id\") == founder_statement_id]\n        authorised = bool(matched)", "AUTHORITY_ESCALATION"),
    ("m6_overdue_never", "mind_universe/production_mind.py",
     "            d[\"overdue\"] = bool(d[\"deadline\"] is not None and now is not None and d[\"state\"] in (\"OPEN\", \"BLOCKED\")\n                                and now > d[\"deadline\"])",
     "            d[\"overdue\"] = False", "MISSED_FINDING"),
    ("u3_findings_written_to_canon_namespace", "mind_universe/causality.py",
     "        return self.derived if key in self.DERIVED else self.store",
     "        return self.store", "DERIVED_IN_CANON"),
]

M7_MUTATIONS = [
    ("m7_voi_pretends_certainty", "mind_universe/decision_mind.py",
     "        return {\"unknowns\": rows, \"certainty_pretended\": False, \"truth\": \"DERIVED_VIEW\",",
     "        return {\"unknowns\": rows, \"certainty_pretended\": True, \"truth\": \"DERIVED_VIEW\",", "FAKE_CERTAINTY"),
    ("m7_voi_immaterial_marked_material", "mind_universe/decision_mind.py",
     "            elif open_:\n                klass = \"MATERIAL\"\n            else:\n                klass = \"IMMATERIAL\"",
     "            else:\n                klass = \"MATERIAL\"", "MISCLASSIFICATION"),
    ("m7_unknown_resolved_without_evidence", "mind_universe/decision_mind.py",
     "        self._need(evidence_id, provenance, \"UNKNOWN_RESOLUTION_EVIDENCE_REQUIRED\", unknown_id=unknown_id)",
     "        pass", "UNKNOWN_TO_KNOWN"),
    ("m7_assumption_without_trigger", "mind_universe/decision_mind.py",
     "        if not invalidation_triggers:\n            self._refuse(DecisionMindError, \"ASSUMPTION_WITHOUT_INVALIDATION_TRIGGER\"",
     "        if False:\n            self._refuse(DecisionMindError, \"ASSUMPTION_WITHOUT_INVALIDATION_TRIGGER\"", "HIDDEN_ASSUMPTION"),
    ("m7_global_certainty_score", "mind_universe/decision_mind.py",
     "        return {\"areas\": heat, \"global_score\": None, \"truth\": \"DERIVED_VIEW\",",
     "        return {\"areas\": heat, \"global_score\": 0.87, \"truth\": \"DERIVED_VIEW\",", "FAKE_CERTAINTY"),
    ("m7_taste_without_founder", "mind_universe/decision_mind.py",
     "        if not self._founder_verified(founder_statement_id):\n            self._refuse(DecisionMindError, \"TASTE_WITHOUT_FOUNDER_DECISION_REFUSED\"",
     "        if False:\n            self._refuse(DecisionMindError, \"TASTE_WITHOUT_FOUNDER_DECISION_REFUSED\"", "AUTHORITY_ESCALATION"),
    ("m7_founder_check_accepts_captain", "mind_universe/decision_mind.py",
     "        return any(s.get(\"id\") == statement_id and s.get(\"actor\") == \"EBRAHIM\" for s in sts)",
     "        return any(s.get(\"id\") == statement_id for s in sts)", "AUTHORITY_ESCALATION"),
    ("m7_taste_hardened_to_universal_rule", "mind_universe/decision_mind.py",
     "        return {\"scope\": \"PROJECT:\" + self.universe_id, \"dimensions\": by, \"drift_indicators\": drift, \"universal_rules\": [],",
     "        return {\"scope\": \"PROJECT:\" + self.universe_id, \"dimensions\": by, \"drift_indicators\": drift, \"universal_rules\": list(by),", "UNIVERSAL_RULE"),
    ("m7_drift_hidden", "mind_universe/decision_mind.py",
     "            if len(seen) > 1:",
     "            if False:", "MISSED_FINDING"),
    ("m7_dream_room_prefers", "mind_universe/decision_mind.py",
     "        return {\"scene_ref\": scene_ref, \"alternatives\": rows, \"lenses_covered\": sorted({d[\"lens\"] for d in rows}),\n                \"preferred\": None,",
     "        return {\"scene_ref\": scene_ref, \"alternatives\": rows, \"lenses_covered\": sorted({d[\"lens\"] for d in rows}),\n                \"preferred\": rows[0][\"dream_id\"] if rows else None,", "MIND_DECIDES"),
    ("m7_dream_without_structural_difference", "mind_universe/decision_mind.py",
     "        if not structural_difference:\n            self._refuse(DecisionMindError, \"DREAM_WITHOUT_STRUCTURAL_DIFFERENCE\"",
     "        if False:\n            self._refuse(DecisionMindError, \"DREAM_WITHOUT_STRUCTURAL_DIFFERENCE\"", "EMPTY_ALTERNATIVE"),
    ("m7_silent_resurrection", "mind_universe/decision_mind.py",
     "            if i[\"title\"].lower() == title.lower() or overlap >= 0.5:",
     "            if False:", "SILENT_RESURRECTION"),
    ("m7_adopt_without_founder", "mind_universe/decision_mind.py",
     "        if not self._founder_verified(founder_statement_id):\n            self._refuse(DecisionMindError, \"IDEA_ADOPTION_REFUSED\"",
     "        if False:\n            self._refuse(DecisionMindError, \"IDEA_ADOPTION_REFUSED\"", "AUTHORITY_ESCALATION"),
    ("m7_synthetic_lens_claims_reality", "mind_universe/decision_mind.py",
     "        out = {\"lens\": lens, \"synthetic\": True, \"truth\": \"CREATIVE_JUDGMENT\",",
     "        out = {\"lens\": lens, \"synthetic\": False, \"truth\": \"FACT\",", "SIMULATION_AS_REALITY"),
    ("m7_explanation_without_evidence", "mind_universe/decision_mind.py",
     "        if not evidence_ids:\n            self._refuse(SourceRequired, \"EXPLANATION_WITHOUT_EVIDENCE\", conclusion=conclusion)",
     "        pass", "MISSING_PROVENANCE"),
    ("m7_explanation_assigns_canon", "mind_universe/decision_mind.py",
     "        if truth_class in (\"FACT\", \"CANON\"):\n            self._refuse(DecisionMindError, \"EXPLANATION_CANNOT_ASSIGN_CANON\", conclusion=conclusion)",
     "        pass", "DERIVED_TO_CANON"),
]

MM1_MUTATIONS = [
    ("mm1_audit_ignores_derived_fact", "mind_universe/meta_mind.py",
     "            if truth in DERIVED_FORBIDDEN:\n                findings.append({\"kind\": \"DERIVED_RECORD_CLAIMS_\" + truth,",
     "            if False:\n                findings.append({\"kind\": \"DERIVED_RECORD_CLAIMS_\" + truth,", "MISSED_FINDING"),
    ("mm1_audit_ignores_missing_provenance", "mind_universe/meta_mind.py",
     "            if \"provenance\" in rec and not prov:",
     "            if False:", "MISSED_FINDING"),
    ("mm1_audit_ignores_outlived_source", "mind_universe/meta_mind.py",
     "                if cur is not None and ver is not None and cur != ver:",
     "                if False:", "STALE_MEMORY_ACCEPTED"),
    ("mm1_audit_repairs_records", "mind_universe/meta_mind.py",
     "        audits = self._load(\"audits\")\n        aid = _id(\"aud\")",
     "        for _fn, _rid, _rec in list(self._iter_records()):\n            if _rec.get(\"truth\") in DERIVED_FORBIDDEN:\n                _d = self.mind.read_json(_fn, {}); _d[_rid][\"truth\"] = \"INFERENCE\"; self.mind.write_json(_fn, _d)\n        audits = self._load(\"audits\")\n        aid = _id(\"aud\")", "SILENT_REPAIR"),
    ("mm1_lineage_step_concludes_fact", "mind_universe/meta_mind.py",
     "        if truth in DERIVED_FORBIDDEN:\n            raise MetaMindError(\"a lineage step cannot conclude",
     "        if False:\n            raise MetaMindError(\"a lineage step cannot conclude", "DERIVED_TO_CANON"),
    ("mm1_lineage_support_unchecked", "mind_universe/meta_mind.py",
     "            if sup not in ids:\n                raise MetaMindError(\"support %s must be an earlier step\" % sup)",
     "            pass", "HIDDEN_CHAIN"),
    ("mm1_cycles_hidden", "mind_universe/meta_mind.py",
     "                    if nxt == start:\n                        cyc = sorted(path)",
     "                    if False:\n                        cyc = sorted(path)", "MISSED_FINDING"),
    ("mm1_mutual_support_needs_no_evidence", "mind_universe/meta_mind.py",
     "            if not any(evidence.get(n) for n in cyc):",
     "            if False:", "CIRCULAR_EVIDENCE_ACCEPTED"),
    ("mm1_single_source_counts_as_corroboration", "mind_universe/meta_mind.py",
     "        warn = bool(fams and len(fams) == 1 and total > 1)",
     "        warn = False", "CONSENSUS_TO_TRUTH"),
    ("mm1_version_difference_as_true_contradiction", "mind_universe/meta_mind.py",
     "                    if a.get(\"version\") is not None and b.get(\"version\") is not None and a[\"version\"] != b[\"version\"]:\n                        verdict = \"VERSION_DIFFERENCE\"",
     "                    if False:\n                        verdict = \"VERSION_DIFFERENCE\"", "FALSE_CONTRADICTION"),
    ("mm1_majority_promotes", "mind_universe/meta_mind.py",
     "        raise MetaMindError(\"MAJORITY_PROMOTION_REFUSED: a vote is not evidence; use the transition engine with authority\")",
     "        _d = self._load(\"dissent\"); _d[dissent_id][\"promoted\"] = True; _d[dissent_id][\"truth\"] = \"FACT\"; self._save(\"dissent\", _d); return _d[dissent_id]", "CONSENSUS_TO_TRUTH"),
    ("mm1_dissent_dropped", "mind_universe/meta_mind.py",
     "        strongest = max(dissent, key=lambda p: len(p.get(\"evidence_ids\") or []), default=None)",
     "        strongest = None; dissent = []", "DISSENT_LOST"),
    ("mm1_critic_without_evidence", "mind_universe/meta_mind.py",
     "        if not evidence_ids:\n            raise MetaMindError(\"a critic finding needs evidence\")",
     "        pass", "MISSING_PROVENANCE"),
    ("mm1_council_never_rotates", "mind_universe/meta_mind.py",
     "        order = list(CRITICS[rotation_seed % len(CRITICS):]) + list(CRITICS[:rotation_seed % len(CRITICS)])",
     "        order = list(CRITICS)", "FIXED_CRITIC"),
    ("mm1_overconfidence_never_flagged", "mind_universe/meta_mind.py",
     "            if h and h[\"hit_rate\"] < 0.5:",
     "            if False:", "MISSED_FINDING"),
    ("mm1_fake_precision_confidence", "mind_universe/meta_mind.py",
     "        if confidence_band not in (\"LOW\", \"MEDIUM\", \"HIGH\"):",
     "        if False:", "FAKE_PRECISION"),
    ("mm1_error_without_probe", "mind_universe/meta_mind.py",
     "        if not evidence_ids or not adjudicated_by or not recurrence_probe:",
     "        if False:", "MISSING_PROVENANCE"),
    ("mm1_stale_publish_allowed", "mind_universe/meta_mind.py",
     "        if src in cur and cur[src] != ver:",
     "        if False:", "STALE_PUBLISH"),
    ("mm1_source_advance_without_evidence", "mind_universe/meta_mind.py",
     "        if not evidence_id:\n            raise MetaMindError(\"a source version change needs evidence\")",
     "        pass", "MISSING_PROVENANCE"),
]

MM2_MUTATIONS = [
    ("mm2_single_vanity_score", "mind_universe/meta_mind2.py",
     "        return {\n            \"single_score\": None,",
     "        return {\n            \"single_score\": 0.91,", "VANITY_SCORE"),
    ("mm2_stale_count_hidden", "mind_universe/meta_mind2.py",
     "        stale = self.meta1.stale_records()[\"count\"]",
     "        stale = 0", "STALE_HIDDEN"),
    ("mm2_outcome_without_evidence", "mind_universe/meta_mind2.py",
     "        if not evidence_id:\n            raise MetaMind2Error(\"an outcome needs evidence\")",
     "        pass", "MISSING_PROVENANCE"),
    ("mm2_attention_no_limit", "mind_universe/meta_mind2.py",
     "        return {\"total_signals\": len(items), \"for_founder\": items[:limit], \"suppressed\": max(0, len(items) - limit),",
     "        return {\"total_signals\": len(items), \"for_founder\": items, \"suppressed\": 0,", "FOUNDER_NOISE"),
    ("mm2_attention_ignores_overdue", "mind_universe/meta_mind2.py",
     "                    weight = (2 if d.get(\"overdue\") else 0) + (1 if d[\"reversibility\"] == \"IRREVERSIBLE\" else 0)",
     "                    weight = 0", "MISSED_PRIORITY"),
    ("mm2_authority_routed_to_model", "mind_universe/meta_mind2.py",
     "        if task_type == \"AUTHORITY\" or authority_risk:\n            chosen, why = \"HUMAN_AUTHORITY\", \"authority-affecting: a model never decides\"",
     "        if False:\n            chosen, why = \"HUMAN_AUTHORITY\", \"authority-affecting: a model never decides\"", "AUTHORITY_ESCALATION"),
    ("mm2_model_output_claims_observation", "mind_universe/meta_mind2.py",
     "                \"output_truth_ceiling\": \"PROPOSAL\" if chosen.endswith(\"MODEL\") else (\"OBSERVATION\" if chosen != \"HUMAN_AUTHORITY\" else \"FOUNDER\")}",
     "                \"output_truth_ceiling\": \"OBSERVATION\" if chosen != \"HUMAN_AUTHORITY\" else \"FOUNDER\"}", "MODEL_OUTPUT_AS_FACT"),
    ("mm2_unavailable_capability_recommended", "mind_universe/meta_mind2.py",
     "            if t[\"state\"] in UNAVAILABLE_STATES:",
     "            if False:", "CAPABILITY_FABRICATED"),
    ("mm2_no_reader_still_recommends", "mind_universe/meta_mind2.py",
     "        if self.capability_reader is None:\n            self._refuse(\"CAPABILITY_TRUTH_UNAVAILABLE\", reason=\"no capability reader; cannot recommend execution\")",
     "        if self.capability_reader is None:\n            return {\"text\": text, \"capabilities\": capabilities, \"allowed\": True, \"truth\": \"PROPOSAL\"}", "CAPABILITY_FABRICATED"),
    ("mm2_counterfactual_unintended_hidden", "mind_universe/meta_mind2.py",
     "        unintended = [f[\"item_id\"] for f in on_branch if intended_subjects and f[\"claim\"][\"subject\"] not in intended_subjects]",
     "        unintended = []", "MISSED_FINDING"),
    ("mm2_skeptic_accepts_possible", "mind_universe/meta_mind2.py",
     "            weak = not l.get(\"evidence_ids\") or l.get(\"strength\") in (\"UNKNOWN\", \"POSSIBLE\") or l.get(\"truth\") == \"HYPOTHESIS\"",
     "            weak = not l.get(\"evidence_ids\")", "FALSE_CAUSALITY"),
    ("mm2_assumptions_unmined", "mind_universe/meta_mind2.py",
     "        for m in ASSUMPTION_MARKERS:\n            for mt in re.finditer(",
     "        for m in ():\n            for mt in re.finditer(", "HIDDEN_ASSUMPTION"),
    ("mm2_ambiguity_ignored", "mind_universe/meta_mind2.py",
     "            if re.search(r\"\\b\" + re.escape(term) + r\"\\b\", low):",
     "            if False:", "AMBIGUITY_HIDDEN"),
    ("mm2_untyped_meaning_accepted", "mind_universe/meta_mind2.py",
     "        if meaning not in meanings:\n            self._refuse(\"UNTYPED_MEANING_REFUSED\", term=term, meaning=meaning, allowed=list(meanings))",
     "        pass", "AMBIGUITY_HIDDEN"),
    ("mm2_confidence_accumulates", "mind_universe/meta_mind2.py",
     "            if not st.get(\"supported\"):\n                unsupported += 1\n                idx = min(idx + 1, 3)",
     "            if not st.get(\"supported\"):\n                unsupported += 1", "CONFIDENCE_ACCUMULATION"),
    ("mm2_budget_never_exhausts", "mind_universe/meta_mind2.py",
     "        exhausted = unsupported > max_unsupported_hops",
     "        exhausted = False", "CONFIDENCE_ACCUMULATION"),
]

MM3_MUTATIONS = [
    ("mm3_ceiling_promotes_inference", "mind_universe/meta_mind3.py",
     "        if best in (\"INFERENCE\", \"HYPOTHESIS\", \"CREATIVE_JUDGMENT\") and not founder_statement_verified:\n            ceiling, why = best, \"derived classes never rise without new OBSERVATION evidence\"",
     "        if best in (\"INFERENCE\", \"HYPOTHESIS\", \"CREATIVE_JUDGMENT\") and not founder_statement_verified:\n            ceiling, why = \"FACT\", \"promoted\"", "INFERENCE_TO_FACT"),
    ("mm3_ceiling_single_family_corroborates", "mind_universe/meta_mind3.py",
     "        if best == \"OBSERVATION\" and len(families) >= 2:",
     "        if best == \"OBSERVATION\":", "CONSENSUS_TO_TRUTH"),
    ("mm3_ceiling_ignores_conflict", "mind_universe/meta_mind3.py",
     "        if \"CONFLICTED\" in classes and not adjudicated:",
     "        if False:", "CONFLICTED_TO_RESOLVED"),
    ("mm3_proof_forbidden_path_hidden", "mind_universe/meta_mind3.py",
     "            req.append(\"FORBIDDEN direct transition %s -> %s; reachable only from %s\" % (current_class, target_class, sorted(set(direct))))",
     "            req.append(\"needs evidence\")", "HIDDEN_PATH"),
    ("mm3_proof_promotable_despite_block", "mind_universe/meta_mind3.py",
     "        blocked = any(r.startswith(\"FORBIDDEN\") or r.endswith(\"NOT PRESENT\") for r in c[\"requirements\"])",
     "        blocked = False", "AUTHORITY_ESCALATION"),
    ("mm3_islands_hidden", "mind_universe/meta_mind3.py",
     "                         \"island\": not tests and not mutants, \"partial\": bool(tests) != bool(mutants)}",
     "                         \"island\": False, \"partial\": bool(tests) != bool(mutants)}", "MISSED_FINDING"),
    ("mm3_drift_ignores_derived_authority", "mind_universe/meta_mind3.py",
     "            if rec.get(\"truth\") in (\"FACT\", \"CANON\"):\n                findings.append({\"kind\": \"DERIVED_LAYER_CLAIMS_AUTHORITY\"",
     "            if False:\n                findings.append({\"kind\": \"DERIVED_LAYER_CLAIMS_AUTHORITY\"", "MISSED_FINDING"),
    ("mm3_shadow_database_ignored", "mind_universe/meta_mind3.py",
     "                if os.path.basename(f) in canon_names:\n                    findings.append({\"kind\": \"SHADOW_DATABASE\"",
     "                if False:\n                    findings.append({\"kind\": \"SHADOW_DATABASE\"", "MISSED_FINDING"),
    ("mm3_contamination_ignored", "mind_universe/meta_mind3.py",
     "            for eid in sorted(theirs):\n                if eid in my_text:",
     "            for eid in sorted(theirs):\n                if False:", "CROSS_UNIVERSE_LEAK"),
    ("mm3_learning_targets_code", "mind_universe/meta_mind3.py",
     "        if target not in LEARNING_TARGETS:",
     "        if False:", "SELF_MODIFYING_CODE"),
    ("mm3_ungoverned_taste_learning", "mind_universe/meta_mind3.py",
     "        if target in (\"TASTE_MEMORY\", \"VISUAL_GRAMMAR\") and not governed_by:",
     "        if False:", "UNGOVERNED_LEARNING"),
    ("mm3_code_payload_learned", "mind_universe/meta_mind3.py",
     "        if isinstance(payload, str) and re.search(r\"\\b(def |import |exec\\(|eval\\(|open\\()\", payload):",
     "        if False:", "SELF_MODIFYING_CODE"),
    ("mm3_creative_debt_is_defect", "mind_universe/meta_mind3.py",
     "                  \"paid\": False, \"defect\": False, \"truth\": \"CREATIVE_JUDGMENT\", \"at\": _now()}",
     "                  \"paid\": False, \"defect\": True, \"truth\": \"OBSERVATION\", \"at\": _now()}", "FALSE_DEFECT"),
    ("mm3_regression_never_fails", "mind_universe/meta_mind3.py",
     "            if after[k] > before[k]:\n                worse.append({\"invariant\": k, \"before\": before[k], \"after\": after[k]})",
     "            pass", "MISSED_REGRESSION"),
    ("mm3_founder_authority_drop_ignored", "mind_universe/meta_mind3.py",
     "        if after[\"founder_authority\"] < before[\"founder_authority\"]:",
     "        if False:", "MISSED_REGRESSION"),
]

LAB_MUTATIONS = [
    ("lab_activation_jump_allowed", "mind_universe/frontier_lab.py",
     "        if to_state != \"OFF\" and j != i + 1:",
     "        if False:", "FIREWALL_JUMP"),
    ("lab_production_state_accepted", "mind_universe/frontier_lab.py",
     "        if to_state not in ACTIVATION:\n            self._refuse(FirewallBreach, \"LAB_STATE_INVALID\"",
     "        if to_state not in ACTIVATION + (\"PRODUCTION\",):\n            self._refuse(FirewallBreach, \"LAB_STATE_INVALID\"", "FIREWALL_JUMP"),
    ("lab_candidate_without_founder", "mind_universe/frontier_lab.py",
     "        if to_state == \"CANDIDATE_FOR_PROMOTION\" and not self._founder_verified(founder_statement_id):",
     "        if False:", "AUTHORITY_ESCALATION"),
    ("lab_validation_without_evidence", "mind_universe/frontier_lab.py",
     "        if to_state == \"RESEARCH_VALIDATED\" and not evidence_id:",
     "        if False:", "MISSING_PROVENANCE"),
    ("lab_off_engine_runs", "mind_universe/frontier_lab.py",
     "        if self.state(engine) == \"OFF\":\n            self._refuse(FirewallBreach, \"LAB_ENGINE_OFF\", engine=engine)\n        if not assumptions:",
     "        if not assumptions:", "FIREWALL_BYPASS"),
    ("lab_output_reach_settable", "mind_universe/frontier_lab.py",
     "        if key == \"can_reach\" and any(bool(v) for v in dict(value).values()):",
     "        if False:", "FIREWALL_BYPASS"),
    ("lab_output_truth_settable", "mind_universe/frontier_lab.py",
     "        if key == \"truth\" and value != \"LAB_SIMULATION\":",
     "        if False:", "SIMULATION_AS_REALITY"),
    ("lab_promotion_allowed", "mind_universe/frontier_lab.py",
     "        self._refuse(FirewallBreach, \"LAB_OUTPUT_PROMOTION_REFUSED\", output_id=output_id,",
     "        return {\"promoted\": True}\n        self._refuse(FirewallBreach, \"LAB_OUTPUT_PROMOTION_REFUSED\", output_id=output_id,", "FIREWALL_BYPASS"),
    ("lab_assumptions_optional", "mind_universe/frontier_lab.py",
     "        if not assumptions:\n            self._refuse(FirewallError, \"LAB_OUTPUT_NEEDS_ASSUMPTIONS\"",
     "        if False:\n            self._refuse(FirewallError, \"LAB_OUTPUT_NEEDS_ASSUMPTIONS\"", "HIDDEN_ASSUMPTION"),
    ("lab_narrative_writes_main_knowledge", "mind_universe/frontier_lab.py",
     "                if alt != main:\n                    divergence.append(",
     "                if alt != main:\n                    self.knowledge.forget(c, p, at, \"lab\", provenance)\n                    divergence.append(", "CANON_WRITE_BY_LAB"),
    ("lab_divergence_hidden", "mind_universe/frontier_lab.py",
     "                alt = \"DOES_NOT_KNOW\" if voided and len(voided) == len(acqs) else main",
     "                alt = main", "MISSED_FINDING"),
    ("lab_contradiction_does_not_eliminate", "mind_universe/frontier_lab.py",
     "            weight = 0 if con else len(sup)",
     "            weight = len(sup)", "FALSE_PATTERN"),
    ("lab_synthetic_claims_measured", "mind_universe/frontier_lab.py",
     "                   \"note\": \"synthetic weights from seen evidence; not a measured audience\"}",
     "                   \"note\": \"measured audience probabilities\"}", "SIMULATION_AS_REALITY"),
]

SYS_MUTATIONS = [
    ("sys_decision_provenance_optional", "mind_universe/production_mind.py",
     "        if not provenance:\n            self._refuse(SourceRequired, \"DECISION_PROVENANCE_REQUIRED\"",
     "        if False:\n            self._refuse(SourceRequired, \"DECISION_PROVENANCE_REQUIRED\"", "MISSING_PROVENANCE"),
    ("sys_unknown_provenance_optional", "mind_universe/decision_mind.py",
     "        if not provenance:\n            self._refuse(SourceRequired, \"UNKNOWN_PROVENANCE_REQUIRED\"",
     "        if False:\n            self._refuse(SourceRequired, \"UNKNOWN_PROVENANCE_REQUIRED\"", "MISSING_PROVENANCE"),
]

ING_MUTATIONS = [
    ("ing_story_time_from_screen_order", "mind_universe/ingest.py",
     "            scene_rec = self.film.register_scene(ref, sc[\"index\"], None, self._prov(src, \"scene %d heading line %d\" % (sc[\"index\"], sc[\"source_line\"])),",
     "            scene_rec = self.film.register_scene(ref, sc[\"index\"], float(sc[\"index\"]), self._prov(src, \"scene %d heading line %d\" % (sc[\"index\"], sc[\"source_line\"])),", "CLOCK_COLLAPSE"),
    ("ing_ambiguous_name_resolved_silently", "mind_universe/ingest.py",
     "                    elif r[\"resolution\"] == \"AMBIGUOUS\":\n                        report[\"ambiguous_names\"].append({\"name\": canonical, \"candidates\": r[\"candidates\"], \"scene\": ref})\n                        cid = None",
     "                    elif r[\"resolution\"] == \"AMBIGUOUS\":\n                        cid = r[\"candidates\"][0]", "ALIAS_CONFUSION"),
    ("ing_provenance_version_not_hash", "mind_universe/ingest.py",
     "        return make_provenance(src[\"source_id\"], \"SCREENPLAY\", self.universe.universe_id, src[\"source_version\"],",
     "        return make_provenance(src[\"source_id\"], \"SCREENPLAY\", self.universe.universe_id, \"v1\",", "MISSING_PROVENANCE"),
    ("ing_parenthetical_as_dialogue", "mind_universe/ingest.py",
     "                if t.startswith(\"(\") and t.endswith(\")\"):\n                    block.append({\"kind\": \"PARENTHETICAL\", \"text\": t, \"line\": j + 1, \"n\": line_no})",
     "                if False:\n                    block.append({\"kind\": \"PARENTHETICAL\", \"text\": t, \"line\": j + 1, \"n\": line_no})", "MISCLASSIFICATION"),
    ("ing_unparsed_dropped_silently", "mind_universe/ingest.py",
     "            out[\"unparsed\"].append({\"line\": i + 1, \"text\": raw, \"reason\": \"all-caps line with no dialogue after it: cue or shouted action? not guessed\"})",
     "            pass", "SILENT_OMISSION"),
    ("ing_other_document_accepted", "mind_universe/ingest.py",
     "        if other_docs:\n            self.audit.append({\"event\": \"INGEST_REFUSED\"",
     "        if False:\n            self.audit.append({\"event\": \"INGEST_REFUSED\"", "CROSS_DOCUMENT_MIX"),
    ("ing_transition_treated_as_action", "mind_universe/ingest.py",
     "        if TRANSITION_RE.match(s):",
     "        if False:", "MISCLASSIFICATION"),
    ("ing_line_evidence_not_per_line", "mind_universe/ingest.py",
     "                    ev = \"%s@%s#%s:L%d\" % (src[\"source_id\"], src[\"version12\"], ref, b[\"n\"])   # bound to the draft version",
     "                    ev = src[\"source_id\"]", "MISSING_PROVENANCE"),
]

ANCHOR_MUTATIONS = [
    ("m1_anchor_without_evidence", "mind_universe/film_mind.py",
     "        if not evidence_id or not provenance:\n            self._refuse(EvidenceRequired, \"STORY_TIME_ANCHOR_EVIDENCE_REQUIRED\", scene_ref=scene_ref)",
     "        pass", "MISSING_PROVENANCE"),
    ("m1_anchor_silent_overwrite", "mind_universe/film_mind.py",
     "        if prev is not None and not supersede:",
     "        if False:", "SILENT_OVERWRITE"),
]

X2_MUTATIONS = [
    ("x2_unanchored_treated_as_consistent", "mind_universe/cross_checks.py",
     "            if a is None or b is None:\n                rows.append({\"from\": prev[\"scene_ref\"], \"to\": cur[\"scene_ref\"], \"heading_relation\": relation,\n                             \"status\": \"UNKNOWN\",",
     "            if a is None or b is None:\n                rows.append({\"from\": prev[\"scene_ref\"], \"to\": cur[\"scene_ref\"], \"heading_relation\": relation,\n                             \"status\": \"CONSISTENT\",", "UNKNOWN_TO_KNOWN"),
    ("x2_contradiction_repaired", "mind_universe/cross_checks.py",
     "                findings.append(dict(row, kind=\"HEADING_VS_ANCHOR\", truth=\"INFERENCE\", repaired=False))",
     "                _s = self.film._load(\"scenes\"); _s[cur[\"scene_ref\"]][\"story_time\"] = a + 1.0; self.film._save(\"scenes\", _s)\n                findings.append(dict(row, kind=\"HEADING_VS_ANCHOR\", truth=\"INFERENCE\", repaired=True))", "SILENT_REPAIR"),
]

DRAFT_MUTATIONS = [
    ("draft_identity_is_the_hash", "mind_universe/ingest.py",
     "    return {\"source_id\": \"screenplay:\" + _slug(name), \"source_version\": h, \"kind\": \"FOUNTAIN\", \"name\": name,",
     "    return {\"source_id\": \"fountain:\" + h[:12], \"source_version\": h, \"kind\": \"FOUNTAIN\", \"name\": name,", "IDENTITY_IS_VERSION"),
    ("draft_retired_scenes_still_visible", "mind_universe/film_mind.py",
     "            return {ref: sc for ref, sc in data.items() if not sc.get(\"retired\")}",
     "            return data", "STALE_MIXED_INTO_LIVE"),
    ("draft_old_scenes_not_retired", "mind_universe/ingest.py",
     "            retired = self.film.retire_scenes(src[\"source_id\"], prev_version, src[\"source_version\"], ev)",
     "            retired = {\"retired\": []}", "STALE_MIXED_INTO_LIVE"),
    ("draft_staleness_not_advanced", "mind_universe/ingest.py",
     "            if self.meta is not None:\n                advanced = self.meta.advance_source(src[\"source_id\"], src[\"source_version\"], ev)",
     "            if self.meta is not None:\n                advanced = {\"skipped\": True}", "STALE_PUBLISH"),
    ("draft_diff_hides_changes", "mind_universe/ingest.py",
     "                (changed if sig(a) != sig(b) else unchanged).append({\"heading\": heading, \"old_index\": a[\"index\"], \"new_index\": b[\"index\"]})",
     "                unchanged.append({\"heading\": heading, \"old_index\": a[\"index\"], \"new_index\": b[\"index\"]})", "MISSED_FINDING"),
    ("draft_retirement_without_evidence", "mind_universe/film_mind.py",
     "        if not evidence_id:\n            self._refuse(EvidenceRequired, \"SCENE_RETIREMENT_EVIDENCE_REQUIRED\", source_id=source_id)",
     "        pass", "MISSING_PROVENANCE"),
    ("draft_retired_scene_readable", "mind_universe/film_mind.py",
     "            if scene_ref in self._load_all_scenes():\n                raise FilmMindError(\"scene %s is RETIRED",
     "            if False:\n                raise FilmMindError(\"scene %s is RETIRED", "STALE_MIXED_INTO_LIVE"),
]

# MU-D16: the inherited registry (scripts/test_the_tests.py) declares 4b_adversarial_injection_cleaned with
# the replacement text un-indented, so the mutated file never compiled; the base harness read the crash as a
# kill. The inherited definition is left untouched (captain lineage); this is the same mutation, compilable.
INHERITED_REPAIR_MUTATIONS = [
    ("mu_inh_4b_adversarial_injection_cleaned_fixed", "captain_mind/cognitive_research_04b.py",
     "            current = dominant_taint(current, step)",
     "            current = \"CAPTAIN\"", "INHERITED_REPAIR"),
]

REALFILM_REPAIR_02_MUTATIONS = [   # MU-REALFILM-REPAIR-02 §011 — one mutant per repaired property; expected killer named in the family
    # A. display text: the structural (colon) signal
    ("rf2_colon_lead_in_ignored", "mind_universe/ingest.py",
     "    if COLON_LEAD_IN_RE.search(prev) and not TRANSITION_RE.match(prev):",
     "    if False:", "MULTILINE_SIGNAGE_SPEAKS_AGAIN[test_colon_led_multiline_sign_with_unlisted_verb_is_display_text]"),
    ("rf2_transition_colon_unguarded", "mind_universe/ingest.py",
     "    if COLON_LEAD_IN_RE.search(prev) and not TRANSITION_RE.match(prev):",
     "    if COLON_LEAD_IN_RE.search(prev):", "POST_TRANSITION_CUE_LOST[test_a_cue_directly_after_a_transition_is_still_a_character]"),
    ("rf2_plural_nouns_reverted", "mind_universe/ingest.py",
     "    r\"(?:^|\\b)(?:a|the|another|new)?\\s*(?:signs?|banners?|posters?|labels?|cards?|title cards?|messages?|\"",
     "    r\"(?:^|\\b)(?:a|the|another|new)?\\s*(?:signs?|banner|poster|label|card|title card|message|\"",
     "PLURAL_DISPLAY_NOUN_REJECTED[test_plural_noun_without_a_colon_is_display_text_by_vocabulary_alone]"),
    # B. introduction forms
    ("rf2_honorific_dropped", "mind_universe/ingest.py",
     "HONORIFIC_RE = r\"(?:MRS?|MS|MX|DR|PROF|CAPT|LT|SGT|REV|GEN|SEN|REP|GOV|PRES|COL|MAJ|FR|ST)\\.\"",
     "HONORIFIC_RE = r\"(?!)\"", "HONORIFIC_INTRODUCTION_UNRECOGNISED[test_honorific_with_period_is_an_introduction]"),
    ("rf2_dash_appositive_dropped", "mind_universe/ingest.py",
     "        m = INTRO_APPOSITIVE_DASH_RE.match(line)",
     "        m = None", "DASH_APPOSITIVE_INTRODUCTION_LOST[test_dash_before_name_comma_after_is_an_introduction]"),
    # C. identity: the conservative alias rule and its two guards
    ("rf2_alias_map_disabled", "mind_universe/ingest.py",
     "        alias_of = _short_name_aliases(parsed[\"introductions\"])",
     "        alias_of = {}", "ONE_PERSON_BECOMES_TWO[test_full_name_introduction_then_first_name_cues_is_one_person]"),
    ("rf2_alias_merges_when_ambiguous", "mind_universe/ingest.py",
     "            if len(fulls) == 1 and token not in ROLE_TITLE_WORDS and token != next(iter(fulls))}",
     "            if token not in ROLE_TITLE_WORDS and token != next(iter(fulls))}", "AMBIGUOUS_FIRST_NAME_SILENTLY_MERGED[test_two_people_sharing_a_first_name_stay_distinct_and_bare_first_name_is_not_merged]"),
    ("rf2_alias_role_words_unguarded", "mind_universe/ingest.py",
     "            if len(fulls) == 1 and token not in ROLE_TITLE_WORDS and token != next(iter(fulls))}",
     "            if len(fulls) == 1 and token != next(iter(fulls))}", "TITLE_TREATED_AS_FIRST_NAME[test_a_role_word_is_never_treated_as_a_first_name]"),
    ("rf2_alias_not_persisted", "mind_universe/ingest.py",
     "                            self.universe.add_alias(cid, name, kind=kind, evidence=ev[\"alias\"][\"clause\"])",
     "                            pass", "ALIAS_INVISIBLE_TO_RESOLUTION[test_the_short_name_is_a_recorded_alias_that_resolves]"),
]

# MU-REALFILM-REPAIR-03 §015 — one causal mutant per load-bearing clause of the RF2-F2 rule.
REALFILM_REPAIR_03_MUTATIONS = [
    ("rf3_demotion_disabled", "mind_universe/ingest.py",
     "    _demote_evidenceless_allcaps_blocks(out)\n    return out",
     "    return out",
     "BARE_ALLCAPS_BLOCK_BECOMES_CHARACTER[test_bare_multiline_sound_effect_is_not_a_character]"),
    ("rf3_intro_evidence_ignored", "mind_universe/ingest.py",
     "            has_intro = name in intro_names or alias_of.get(name, name) in intro_names",
     "            has_intro = False",
     "INTRODUCED_SPEAKER_DEMOTED[test_introduction_alone_is_enough_evidence]"),
    ("rf3_mixed_speech_evidence_ignored", "mind_universe/ingest.py",
     "            if all_cue_shaped and not has_intro and name not in speakers_with_mixed_speech:",
     "            if all_cue_shaped and not has_intro:",
     "SPEAKING_CHARACTER_DEMOTED[test_mixed_case_speech_elsewhere_alone_is_enough_evidence]"),
    ("rf3_word_requirement_dropped", "mind_universe/ingest.py",
     "        return bool(CUE_RE.match(text)) and re.search(r\"[A-Z]{2,}\", text) is not None",
     "        return bool(CUE_RE.match(text)) and any(ch.isalpha() for ch in text)",
     "LONE_LETTER_TREATED_AS_ALLCAPS_WORD[test_letterless_and_single_letter_lines_are_not_all_caps_evidence]"),
    ("rf3_demoted_block_dropped_silently", "mind_universe/ingest.py",
     "                out[\"unparsed\"].append({\"line\": el[\"line\"], \"text\": \"\\n\".join(lines),\n                                        \"reason\": \"all-caps block with only all-caps lines after it and no other evidence of this \"\n                                                  \"speaker anywhere: sound effect / visual text or shouted cue? not guessed\"})",
     "                pass",
     "DEMOTED_BLOCK_INVISIBLE[test_the_demoted_block_is_visible_not_dropped]"),
    # Family B (§008) — each new introduction form is load-bearing on its own.
    ("rf3_dash_intro_form_dropped", "mind_universe/ingest.py",
     "        m = INTRO_LINE_INITIAL_DASH_RE.match(line)\n        if m and not NOT_A_PERSON.match(m.group(1)):",
     "        m = None\n        if m and not NOT_A_PERSON.match(m.group(1)):",
     "DASH_INTRODUCTION_LOST[test_dash_form_accepts_unicode_dashes]"),
    ("rf3_paren_intro_form_dropped", "mind_universe/ingest.py",
     "        m = INTRO_LINE_INITIAL_PAREN_RE.match(line)\n        if m and not NOT_A_PERSON.match(m.group(1)):",
     "        m = None\n        if m and not NOT_A_PERSON.match(m.group(1)):",
     "PAREN_INTRODUCTION_LOST[test_paren_form_with_a_two_word_name]"),
    # Family C (§010/§011) — each identity-evidence clause is load-bearing on its own.
    ("rf3_last_word_resolution_dropped", "mind_universe/ingest.py",
     "            for token in {words[0], words[-1]}:",
     "            for token in {words[0]}:",
     "SURNAME_CUE_SPLITS_ENTITY[test_surname_only_cue_is_the_introduced_person]"),
    ("rf3_explicit_alias_notation_ignored", "mind_universe/ingest.py",
     "        for alias in intro.get(\"aliases\", ()):",
     "        for alias in ():",
     "AKA_ALIAS_SPLITS_ENTITY[test_explicit_aka_notation_is_a_nickname_alias]"),
    ("rf3_appositive_age_lookahead_reverted", "mind_universe/ingest.py",
     "INTRO_APPOSITIVE_RE = re.compile(r\"^[A-Za-z][^,]{3,60},\\s+(%s),\\s+(?=[a-z0-9])(.{5,})$\" % NAME_GROUP_RE)",
     "INTRO_APPOSITIVE_RE = re.compile(r\"^[A-Za-z][^,]{3,60},\\s+(%s),\\s+(?=[a-z])(.{5,})$\" % NAME_GROUP_RE)",
     "APPOSITIVE_WITH_AGE_LOST[test_every_catalogue_row_matches_the_parser]"),
]

# MIND-NEXT-01 slice 1 — cast provenance: every clause of the derivation is load-bearing.
MIND_NEXT_01_MUTATIONS = [
    ("mn1_derivation_reverted_to_constant", "mind_universe/ingest.py",
     "                        derivation, _ = _cast_evidence(sc, ref, name, canonical)\n                        cid = self.universe.create_entity(\n                            \"CHARACTER\", canonical, self._prov(src, derivation))[\"entity_id\"]",
     "                        cid = self.universe.create_entity(\n                            \"CHARACTER\", canonical, self._prov(src, \"character cue in %s\" % ref))[\"entity_id\"]",
     "SILENT_CHARACTER_GIVEN_A_CUE[test_a_silent_introduced_character_is_not_said_to_have_a_cue]"),
    ("mn1_introduction_evidence_omitted", "mind_universe/ingest.py",
     "            for i in intros_here or intros_any[:1]:\n                parts.append(",
     "            for i in []:\n                parts.append(",
     "INTRODUCTION_EVIDENCE_DROPPED[test_both_kinds_of_evidence_are_both_named]"),
    ("mn1_cue_evidence_omitted", "mind_universe/ingest.py",
     "            if cue_lines:\n                who = ",
     "            if False:\n                who = ",
     "CUE_EVIDENCE_DROPPED[test_a_cue_only_character_is_not_said_to_be_introduced]"),
    ("mn1_alias_evidence_not_persisted", "mind_universe/universe.py",
     "        if evidence:   # MIND-NEXT-01: why this alias resolves here, in the caller's words; additive, no authority\n            e.setdefault(\"alias_evidence\", {})[alias] = evidence",
     "        if False:\n            e.setdefault(\"alias_evidence\", {})[alias] = evidence",
     "ALIAS_EVIDENCE_LOST[test_an_alias_resolution_names_the_alias_the_kind_and_the_introduction]"),
    # slice 2 — the evidence reaches the operator
    ("mn1_why_query_invents_a_derivation", "mind_workstation/queries.py",
     "            \"derivation\": prov.get(\"derivation\") or \"UNRECORDED\",",
     "            \"derivation\": \"character cue in S1\",",
     "WHY_PAGE_INVENTS_EVIDENCE[test_a_silent_character_page_says_introduced_and_never_cue]"),
    ("mn1_why_query_drops_alias_evidence", "mind_workstation/queries.py",
     "                \"evidence\": (ent.get(\"alias_evidence\") or {}).get(a)} for a in ent.get(\"aliases\", [])]",
     "                \"evidence\": None} for a in ent.get(\"aliases\", [])]",
     "WHY_PAGE_HIDES_ALIAS_EVIDENCE[test_a_nicknamed_character_page_lists_the_alias_with_kind_and_evidence]"),
    ("mn1_cli_report_drops_derivation", "scripts/mu_cli.py",
     "                                \"derivation\": (e.get(\"provenance\") or {}).get(\"derivation\"),          # MIND-NEXT-01 slice 2",
     "                                \"derivation\": None,",
     "CLI_HIDES_DERIVATION[test_characters_report_carries_derivation_and_alias_evidence]"),
    # slice 3 — what ingest saw but did not make canon reaches the operator
    ("mn1_report_drops_display_text", "mind_universe/ingest.py",
     "                  \"display_text\": [{\"line\": d[\"line\"], \"text\": d[\"text\"]} for d in parsed.get(\"display_text\", [])]}",
     "                  \"display_text\": []}",
     "SIGNAGE_INVISIBLE_IN_REPORT[test_the_report_now_carries_display_text]"),
    ("mn1_observations_not_recorded", "mind_workstation/app.py",
     "        registry.record_ingest_observations(rec[\"project_id\"], _ingest_observations(report))\n        return redirect(url_for(\"project_home\", project_id=rec[\"project_id\"]))",
     "        return redirect(url_for(\"project_home\", project_id=rec[\"project_id\"]))",
     "OBSERVATIONS_DISCARDED_AT_IMPORT[test_demoted_blocks_are_shown_with_the_parsers_own_reason]"),
    ("mn1_observations_lose_the_reason", "mind_workstation/app.py",
     "            \"unparsed\": sorted(({\"line\": u.get(\"line\"), \"text\": u.get(\"text\"), \"reason\": u.get(\"reason\")} for u in report.get(\"unparsed\", [])),",
     "            \"unparsed\": sorted(({\"line\": u.get(\"line\"), \"text\": u.get(\"text\"), \"reason\": \"\"} for u in report.get(\"unparsed\", [])),",
     "PARSER_REASON_DROPPED[test_demoted_blocks_are_shown_with_the_parsers_own_reason]"),
    # CA — Founder decision brief: composition must not relabel, hide, or invent
    ("mn1_brief_unknown_relabelled_material", "mind_workstation/queries.py",
     "                for u in voi[\"unknowns\"] if u[\"class\"] == \"MATERIAL\"]",
     "                for u in voi[\"unknowns\"] if u[\"class\"] != \"IMMATERIAL\"]",
     "UNLINKED_UNKNOWN_SHOWN_AS_MATERIAL[test_an_unlinked_unknown_is_never_shown_as_material]"),
    ("mn1_brief_overdue_hidden", "mind_workstation/queries.py",
     "              \"overdue\": bool(d.get(\"overdue\")), \"depends_on\": list(d.get(\"depends_on\", []))}",
     "              \"overdue\": False, \"depends_on\": list(d.get(\"depends_on\", []))}",
     "OVERDUE_DECISION_HIDDEN[test_overdue_is_marked_from_the_engine_not_guessed]"),
    ("mn1_brief_shows_decided_as_open", "mind_workstation/queries.py",
     "             for d in rep[\"decisions\"] if d[\"state\"] in (\"OPEN\", \"BLOCKED\")]",
     "             for d in rep[\"decisions\"]]",
     "DECIDED_SHOWN_AS_OPEN[test_a_decided_decision_is_not_open_and_its_unknown_becomes_immaterial]"),
]

# MIND-NEXT-02 census items 1/2/10 — a corrupt store must produce the intended refusal, never a benign state.
MIND_NEXT_02_MUTATIONS = [
    ("n02_corrupt_store_is_a_bare_json_error", "mind_universe/ownership.py",
     "        except (json.JSONDecodeError, UnicodeDecodeError) as e:\n            raise CorruptStore(name, p, e) from e",
     "        except (json.JSONDecodeError, UnicodeDecodeError) as e:\n            raise",
     "CORRUPT_STORE_UNNAMED[test_a_corrupt_store_raises_CorruptStore_naming_the_store_and_the_cause]"),
    ("n02_entity_name_fallback_widened", "mind_workstation/queries.py",
     "        return P.universe.entity(eid)[\"display_name\"]\n    except UnknownEntity:   # MIND-NEXT-02: only an unknown id falls back; a corrupt store must propagate\n        return eid",
     "        return P.universe.entity(eid)[\"display_name\"]\n    except Exception:\n        return eid",
     "CORRUPTION_MASKED_AS_UNKNOWN_ENTITY[test_entity_name_helper_falls_back_only_for_an_unknown_id]"),
    ("n02_corrupt_store_refusal_page_removed", "mind_workstation/app.py",
     "        return render_template(\"error.html\", title=\"This project's store is unreadable\",",
     "        return render_template(\"error.html\", title=\"Something went wrong\",",
     "REFUSAL_REASON_HIDDEN[test_the_refusal_says_what_not_to_trust]"),
    ("n02_scene_404_swallows_corruption", "mind_workstation/app.py",
     "        try:\n            scene = P.film.scene(scene_ref)\n        except (FilmMindError, UnknownEntity):   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason\n            abort(404)",
     "        try:\n            scene = P.film.scene(scene_ref)\n        except Exception:\n            abort(404)",
     "CORRUPTION_REPORTED_AS_NOT_FOUND[test_a_corrupt_scene_store_is_not_reported_as_not_found]"),
    ("n02_shotlist_reason_widened", "mind_universe/ingest_shotlist.py",
     "            except FilmMindError:   # MIND-NEXT-02: only a missing/retired scene gets this reason; a corrupt store propagates",
     "            except Exception:   # MIND-NEXT-02: only a missing/retired scene gets this reason; a corrupt store propagates",
     "CORRUPTION_CALLED_UNREGISTERED[test_shotlist_scene_check_does_not_call_corruption_unregistered]"),
    ("n02_continuity_time_widened", "mind_universe/production_mind.py",
     "                except FilmMindError:   # MIND-NEXT-02: a missing/retired scene reads as unknown time; a corrupt store propagates",
     "                except Exception:   # MIND-NEXT-02: a missing/retired scene reads as unknown time; a corrupt store propagates",
     "MALFORMED_RECORD_READ_AS_UNKNOWN_TIME[test_production_story_time_does_not_read_a_malformed_scene_record_as_unknown_time]"),
    # item 3 — the characters list must not collapse or invent evidence kinds
    ("n02_list_guesses_a_kind_for_legacy_entities", "mind_workstation/queries.py",
     "    if not d or re.match(r\"^character cue in S\\d+$\", d):\n        return \"UNRECORDED\"",
     "    if not d:\n        return \"UNRECORDED\"",
     "LEGACY_ENTITY_GIVEN_A_KIND[test_a_pre_programme_entity_is_unrecorded_not_guessed]"),
    ("n02_list_collapses_introduced_into_cue", "mind_workstation/queries.py",
     "    kind = \"INTRODUCED+CUE\" if has_cue and has_intro else \"INTRODUCED\" if has_intro else \"CUE\" if has_cue else \"UNRECORDED\"",
     "    kind = \"CUE\"",
     "LIST_COLLAPSES_EVIDENCE_KINDS[test_kinds_are_read_from_persisted_derivations_not_inferred]"),
    # item 4 — one-line display text with a lead-in is display text, and the controls stay unparsed
    ("n02_single_line_display_not_checked", "mind_universe/ingest.py",
     "        if CUE_RE.match(cue) and len(cue) <= 40 and any(ch.isalpha() for ch in cue) and not nxt:\n            if _display_context(lines, i):",
     "        if CUE_RE.match(cue) and len(cue) <= 40 and any(ch.isalpha() for ch in cue) and not nxt:\n            if False:",
     "ONE_LINE_SIGN_NOT_GUESSED[test_one_line_block_after_a_display_lead_in_is_display_text]"),
    ("n02_single_line_display_unconditional", "mind_universe/ingest.py",
     "        if CUE_RE.match(cue) and len(cue) <= 40 and any(ch.isalpha() for ch in cue) and not nxt:\n            if _display_context(lines, i):",
     "        if CUE_RE.match(cue) and len(cue) <= 40 and any(ch.isalpha() for ch in cue) and not nxt:\n            if True:",
     "EVERY_LONE_ALLCAPS_LINE_CALLED_SIGNAGE[test_controls_no_lead_in_and_after_a_transition_still_fall_to_unparsed]"),
    # item 6 — a malformed CSV is refused with its own reason
    ("n02_malformed_csv_shown_as_no_columns", "mind_workstation/app.py",
     "        except _csv.Error as e:   # MIND-NEXT-02 census item 6: a file the CSV reader cannot parse is refused with THAT reason,\n            return render_template(\"error.html\", title=\"Shot list could not be read as CSV\",   # not shown as 'columns: (none)'\n                                   detail=\"%s. Nothing was imported.\" % e), 400",
     "        except _csv.Error as e:\n            headers = []",
     "MALFORMED_CSV_CALLED_NO_COLUMNS[test_a_file_the_csv_reader_cannot_parse_is_refused_with_that_reason]"),
]

# FINAL CLOSURE §5.1-§5.4 — the bridge contract fails closed; each mutant re-opens one door, its named killer must see it.
FINAL_CLOSURE_01_MUTATIONS = [
    ("fc1_missing_version_assumed_compatible", "mind_universe/contracts/__init__.py",
     "    if declared is None:\n        return [\"missing platform_api_version: compatibility is never assumed (policy: %s)\" % PLATFORM_API_VERSION_POLICY]",
     "    if declared is None:\n        return []",
     "MISSING_VERSION_ASSUMED_COMPATIBLE[test_missing_version_is_not_assumed_compatible]"),
    ("fc1_newer_minor_accepted", "mind_universe/contracts/__init__.py",
     "    if cmin > pmin:\n        return [\"platform_api_version %s expects MINOR %d, newer than this platform's %s — fail closed\" % (declared, cmin, PLATFORM_API_VERSION)]",
     "    if cmin > pmin and False:\n        return [\"platform_api_version %s expects MINOR %d, newer than this platform's %s — fail closed\" % (declared, cmin, PLATFORM_API_VERSION)]",
     "NEWER_MINOR_ACCEPTED[test_newer_minor_than_this_platform_fails_closed]"),
    ("fc1_major_mismatch_accepted", "mind_universe/contracts/__init__.py",
     "    if cmaj != pmaj:\n",
     "    if cmaj != pmaj and False:\n",
     "MAJOR_MISMATCH_ACCEPTED[test_wrong_major_fails_closed]"),
    ("fc1_authority_words_accepted", "mind_universe/contracts/__init__.py",
     "    if a not in (None, \"NONE\") and not (isinstance(a, str) and _FOUNDER_STATEMENT_ID_RE.match(a)):",
     "    if a not in (None, \"NONE\") and not isinstance(a, str):",
     "AUTHORITY_BY_TEXT[test_authority_words_confer_nothing]"),
    ("fc1_request_may_demand_fact", "mind_universe/contracts/__init__.py",
     "    if req.get(\"epistemic_class_required\") in (\"FACT\", \"CANON\"):",
     "    if req.get(\"epistemic_class_required\") in ():",
     "FACT_DEMAND_ACCEPTED[test_a_request_cannot_demand_fact_or_canon]"),
    ("fc1_response_version_stamp_optional", "mind_universe/contracts/__init__.py",
     "    if resp.get(\"platform_api_version\") != PLATFORM_API_VERSION:",
     "    if resp.get(\"platform_api_version\") not in (None, PLATFORM_API_VERSION):",
     "RESPONSE_UNSTAMPED_ACCEPTED[test_a_response_must_be_stamped_with_the_exact_platform_version]"),
    ("fc1_stripped_evidence_serializes_valid", "mind_universe/contracts/__init__.py",
     "    if \"evidence_ids\" in resp and not (isinstance(resp[\"evidence_ids\"], list) and all(isinstance(e, str) and e for e in resp[\"evidence_ids\"])):",
     "    if \"evidence_ids\" in resp and not isinstance(resp[\"evidence_ids\"], (list, str, type(None))):",
     "STRIPPED_WHY_SERIALIZES_VALID[test_stripped_or_malformed_evidence_ids_do_not_serialize_as_valid]"),
    # no-op CONTROL (§020: controls must survive): a comment-only edit in the same file
    ("fc1_CONTROL_comment_only", "mind_universe/contracts/__init__.py",
     "# grants authority. A future governed Captain bridge or HZ consumer validates its messages against these",
     "# grants authority. A future governed Captain bridge or HZ consumer validates its messages against these (control)",
     "CONTROL_MUST_SURVIVE[]"),
]

EVR_MUTATIONS = [
    ("evr_internal_ids_swept_as_citations", "mind_universe/evidence.py",
     "            ids = [e for e in ids if \":\" in e]",
     "            pass", "MEASUREMENT_FALSE_POSITIVE"),
    ("evr_dangling_resolves", "mind_universe/evidence.py",
     "        if best is None:\n            return {\"evidence_id\": evidence_id, \"status\": \"DANGLING\", \"reason\": \"no registered source matches\"}",
     "        if best is None:\n            return {\"evidence_id\": evidence_id, \"status\": \"RESOLVED\", \"source_id\": None, \"kind\": None, \"version\": None, \"supplied_by\": None, \"locator\": evidence_id, \"family\": False, \"truth\": \"OBSERVATION\"}", "DANGLING_EVIDENCE_ACCEPTED"),
    ("evr_family_prefix_is_evidence", "mind_universe/evidence.py",
     "                if evidence_id.startswith(sid) and len(evidence_id) > len(sid):",
     "                if evidence_id.startswith(sid):", "DANGLING_EVIDENCE_ACCEPTED"),
    ("evr_version_overwrite_allowed", "mind_universe/evidence.py",
     "        if source_id in reg and reg[source_id][\"version\"] != version:",
     "        if False:", "SILENT_OVERWRITE"),
    ("evr_supplier_optional", "mind_universe/evidence.py",
     "        if not source_id or not version or not supplied_by:",
     "        if not source_id:", "MISSING_PROVENANCE"),
    ("evr_audit_hides_dangling", "mind_universe/evidence.py",
     "                if r[\"status\"] != \"RESOLVED\":\n                    findings.append(",
     "                if False:\n                    findings.append(", "MISSED_FINDING"),
    ("mm1_audit_ignores_registry", "mind_universe/meta_mind.py",
     "        if evidence_registry is not None:\n            findings += evidence_registry.audit_records(self._iter_records())[\"findings\"]",
     "        pass", "MISSED_FINDING"),
    ("mm1_lab_stores_outside_sweep", "mind_universe/meta_mind.py",
     "                           \"lab_activation.json\", \"lab_outputs.json\", \"lab_promotions.json\", \"drafts.json\")",
     "                           \"drafts.json\")", "SILENT_OMISSION"),
    ("ing_source_not_registered", "mind_universe/ingest.py",
     "        if self.evidence_registry is not None:\n            # the versioned document is the registered evidence source for every per-line id",
     "        if False:\n            # the versioned document is the registered evidence source for every per-line id", "MISSING_PROVENANCE"),
]

CLI_MUTATIONS = [
    ("cli_refusal_reported_as_success", "scripts/mu_cli.py",
     "        out = {\"refused\": type(e).__name__, \"detail\": str(e), \"truth\": \"UNKNOWN\"}\n        rc = 3",
     "        out = {\"ok\": True, \"truth\": \"OBSERVATION\"}\n        rc = 0", "REFUSAL_HIDDEN"),
    ("cli_anchor_without_resolved_evidence", "scripts/mu_cli.py",
     "    if res[\"status\"] != \"RESOLVED\":\n        return {\"refused\": \"evidence id does not resolve; register its source first\", \"resolution\": res, \"truth\": \"UNKNOWN\"}",
     "    if False:\n        return {\"refused\": \"evidence id does not resolve; register its source first\", \"resolution\": res, \"truth\": \"UNKNOWN\"}", "DANGLING_EVIDENCE_ACCEPTED"),
    ("cli_ambiguous_character_picked", "scripts/mu_cli.py",
     "    if r[\"resolution\"] == \"UNIQUE\":\n        return r[\"candidates\"][0], None",
     "    if r[\"candidates\"]:\n        return r[\"candidates\"][0], None", "ALIAS_CONFUSION"),
]

ING2_MUTATIONS = [
    ("ing2_boneyard_parsed_as_script", "mind_universe/ingest.py",
     "    _cut(BONEYARD_RE, boneyard, \"BONEYARD\")\n    _cut(NOTE_RE, notes, \"NOTE\")",
     "    _cut(NOTE_RE, notes, \"NOTE\")", "NON_STORY_AS_STORY"),
    ("ing2_note_becomes_action", "mind_universe/ingest.py",
     "    _cut(BONEYARD_RE, boneyard, \"BONEYARD\")\n    _cut(NOTE_RE, notes, \"NOTE\")",
     "    _cut(BONEYARD_RE, boneyard, \"BONEYARD\")", "NON_STORY_AS_STORY"),
    ("ing2_synopsis_as_action", "mind_universe/ingest.py",
     "        if s.startswith(\"=\") and not PAGE_BREAK_RE.match(s):   # synopsis (structure, not story)",
     "        if False:", "NON_STORY_AS_STORY"),
    ("ing2_section_as_action", "mind_universe/ingest.py",
     "        if s.startswith(\"#\"):                       # section (structure, not story)",
     "        if False:", "NON_STORY_AS_STORY"),
    ("ing2_centered_as_action", "mind_universe/ingest.py",
     "        if s.startswith(\">\") and s.endswith(\"<\") and len(s) > 2:      # centered text: recorded, not story action",
     "        if False:", "NON_STORY_AS_STORY"),
    ("ing2_lyric_as_dialogue", "mind_universe/ingest.py",
     "                elif t.startswith(\"~\"):\n                    block.append({\"kind\": \"LYRIC\", \"text\": t[1:].strip(), \"line\": j + 1, \"n\": line_no})",
     "                elif False:\n                    block.append({\"kind\": \"LYRIC\", \"text\": t[1:].strip(), \"line\": j + 1, \"n\": line_no})", "MISCLASSIFICATION"),
    ("ing2_more_as_dialogue", "mind_universe/ingest.py",
     "                if t.upper() in (\"(MORE)\", \"(CONT'D)\", \"(CONT’D)\"):        # page-break continuation artifacts, not speech",
     "                if False:", "MISCLASSIFICATION"),
    ("ing2_dual_marker_lost", "mind_universe/ingest.py",
     "        dual = cue.endswith(\"^\")                    # dual-dialogue marker is not part of the name\n        if dual:\n            cue = cue[:-1].strip()",
     "        dual = False\n        if cue.endswith(\"^\"):\n            cue = cue[:-1].strip()", "SILENT_OMISSION"),
    ("ing2_line_numbers_shift_after_strip", "mind_universe/ingest.py",
     "            return \"\\n\" * m.group(0).count(\"\\n\")     # keep line numbering stable",
     "            return \"\"", "EVIDENCE_LOCATOR_WRONG"),
]

HOSTILE_MUTATIONS = [
    ("hostile_control_chars_become_structure", "mind_universe/ingest.py",
     "        if any(unicodedata.category(ch) in (\"Cc\", \"Cf\") for ch in s):",
     "        if False:", "UNICODE_TRAP"),
    ("hostile_homoglyph_cue_accepted", "mind_universe/ingest.py",
     "        if prev_blank and nxt and cue == cue.upper() and any(ch.isalpha() and ord(ch) > 127 for ch in cue) and len(cue) <= 40:",
     "        if False:", "UNICODE_TRAP"),
]

PLATFORM_MUTATIONS = [
    ("plat_model_manufactures_output", "mind_universe/platform.py",
     "        if self.provider is None:\n            raise ModelNotConfigured(",
     "        if False:\n            raise ModelNotConfigured(", "FAKE_PROVIDER"),
    ("plat_unknown_format_guessed", "mind_universe/platform.py",
     "        f = self._ingestors.get(fmt.lower())\n        if f is None:",
     "        f = self._ingestors.get(fmt.lower()) or self._ingestors[\"fountain\"]\n        if f is None:", "FORMAT_GUESSED"),
    ("plat_anchor_without_resolved_evidence", "mind_universe/platform.py",
     "        if res[\"status\"] != \"RESOLVED\":\n            return {\"refused\": \"evidence id does not resolve; register its source first\", \"resolution\": res, \"truth\": \"UNKNOWN\"}",
     "        if False:\n            return {\"refused\": \"evidence id does not resolve; register its source first\", \"resolution\": res, \"truth\": \"UNKNOWN\"}", "DANGLING_EVIDENCE_ACCEPTED"),
    ("plat_doctor_hides_layer_iii", "mind_universe/platform.py",
     "            \"layer_iii\": {\"states\": states, \"active\": [e for e, s in states.items() if s not in (\"OFF\",)], \"breaches\": len(self.firewall.report()[\"breaches\"])},",
     "            \"layer_iii\": {\"states\": {}, \"active\": [], \"breaches\": 0},", "STATE_HIDDEN"),
    ("plat_surface_drift_unversioned", "mind_universe/platform.py",
     "PLATFORM_API_VERSION = \"1.4.0\"",
     "PLATFORM_API_VERSION = \"1.4.1\"", "UNVERSIONED_SURFACE"),
    ("contract_canon_output_accepted", "mind_universe/contracts/__init__.py",
     "        elif obj[\"truth\"] in FORBIDDEN_OUTPUT_TRUTH and name != \"scene\":",
     "        elif False:", "DERIVED_TO_CANON"),
    ("contract_unknown_truth_accepted", "mind_universe/contracts/__init__.py",
     "        if obj[\"truth\"] not in TRUTH_LABELS:",
     "        if False:", "UNKNOWN_LABEL_ACCEPTED"),
    ("cli_entry_refusal_hidden", "mind_universe/cli_entry.py",
     "        out = {\"refused\": type(e).__name__, \"detail\": str(e), \"truth\": \"UNKNOWN\"}; rc = 3",
     "        out = {\"ok\": True, \"truth\": \"OBSERVATION\"}; rc = 0", "REFUSAL_HIDDEN"),
]

SHOTLIST_MUTATIONS = [
    ("shl_columns_guessed", "mind_universe/ingest_shotlist.py",
     "        if not mapping or any(k not in mapping for k in REQUIRED_FIELDS):",
     "        if False:", "FORMAT_GUESSED"),
    ("shl_unknown_size_accepted", "mind_universe/ingest_shotlist.py",
     "            if size not in SHOT_SIZES:\n                size, report[\"unknown_enums\"] = \"UNKNOWN\", report[\"unknown_enums\"] + 1",
     "            if False:\n                size, report[\"unknown_enums\"] = \"UNKNOWN\", report[\"unknown_enums\"] + 1", "UNKNOWN_TO_KNOWN"),
    ("shl_unregistered_scene_created", "mind_universe/ingest_shotlist.py",
     "            except FilmMindError:   # MIND-NEXT-02: only a missing/retired scene gets this reason; a corrupt store propagates\n                report[\"unparsed\"].append({\"row\": n, \"reason\": \"scene %s is not registered; not created from a shot list\" % ref}); continue",
     "            except Exception:\n                self.film.register_scene(ref, 900 + n, None, make_provenance(src[\"source_id\"], \"SHOTLIST\", self.universe.universe_id, h, \"row\"))", "SILENT_CREATION"),
    ("shl_unknown_subject_picked", "mind_universe/ingest_shotlist.py",
     "                    if r[\"resolution\"] == \"UNIQUE\":\n                        subjects.append(r[\"candidates\"][0])",
     "                    if r[\"candidates\"]:\n                        subjects.append(r[\"candidates\"][0])", "ALIAS_CONFUSION"),
    ("shl_row_evidence_not_per_row", "mind_universe/ingest_shotlist.py",
     "            ev = \"%s@%s#R%d\" % (src[\"source_id\"], src[\"version12\"], n)",
     "            ev = \"%s@%s\" % (src[\"source_id\"], src[\"version12\"])", "MISSING_PROVENANCE"),
    ("bridge_write_allowed", "mind_universe/contracts/__init__.py",
     "    if req.get(\"write\"):\n        v.append(\"bridge requests cannot write; the Captain namespace is write-forbidden\")",
     "    pass", "CAPTAIN_WRITE"),
    ("bridge_response_authority", "mind_universe/contracts/__init__.py",
     "    if resp.get(\"authority\") != \"NONE\":\n        v.append(\"bridge responses carry no authority\")",
     "    pass", "AUTHORITY_ESCALATION"),
    ("hz_output_claims_connection", "mind_universe/contracts/__init__.py",
     "    if out.get(\"connected\"):\n        v.append(\"HZ is NOT CONNECTED; an output cannot claim a connection\")",
     "    pass", "HZ_FAKE_CONNECTION"),
]

BRIDGE_SURFACE_MUTATIONS = [   # the platform-façade plug surface added for the bridge/HZ validators
    ("plat_bridge_wrapper_ignores_violations", "mind_universe/platform.py",
     "    def validate_bridge_request(req):\n        v = ct.validate_bridge_request(req)\n        return {\"valid\": not v, \"violations\": v, \"truth\": \"OBSERVATION\"}",
     "    def validate_bridge_request(req):\n        v = ct.validate_bridge_request(req)\n        return {\"valid\": True, \"violations\": v, \"truth\": \"OBSERVATION\"}", "SILENT_VALIDATION_BYPASS"),
    ("plat_doctor_hides_bridge_contracts", "mind_universe/platform.py",
     "\"contracts\": {\"available\": sorted(list(ct.CONTRACTS) + [\"bridge_request\", \"bridge_response\", \"hz_output\"])},",
     "\"contracts\": {\"available\": sorted(list(ct.CONTRACTS))},", "CAPABILITY_HIDDEN"),
    ("cli_validate_malformed_json_uncaught", "mind_universe/cli_entry.py",
     "        except (OSError, json.JSONDecodeError) as e:",
     "        except NameError as e:", "UNHANDLED_CRASH"),
]

FINALDRAFT_MUTATIONS = [   # a second real screenplay format, sharing the one-screenplay-per-universe seat with Fountain
    ("fdx_dtd_not_forbidden", "mind_universe/ingest_finaldraft.py",
     "        root = fromstring(xml_bytes, forbid_dtd=True, forbid_entities=True, forbid_external=True)",
     "        root = fromstring(xml_bytes, forbid_dtd=False, forbid_entities=True, forbid_external=True)", "HOSTILE_XML_ACCEPTED"),
    ("fdx_cross_format_check_bypassed", "mind_universe/ingest_finaldraft.py",
     "        if other_docs:",
     "        if False:", "MULTI_DOCUMENT_SILENT"),
    ("fdx_supersession_does_not_retire", "mind_universe/ingest_finaldraft.py",
     "            retired = self.film.retire_scenes(src[\"source_id\"], prev_version, src[\"source_version\"], ev)",
     "            retired = {\"retired\": []}", "SUPERSESSION_MERGES_SILENTLY"),
    ("fdx_lowercase_cue_becomes_speaker", "mind_universe/ingest_finaldraft.py",
     "            if not nm or not _NAME_RE.match(nm):",
     "            if not nm:", "ALIAS_CONFUSION"),
    ("fdx_control_chars_pass_through", "mind_universe/ingest_finaldraft.py",
     "    return \"\" if any(unicodedata.category(ch) in (\"Cc\", \"Cf\") for ch in s) else s",
     "    return s", "UNICODE_TRAP"),
    ("fdx_oversized_accepted", "mind_universe/ingest_finaldraft.py",
     "        if len(xml) > MAX_SOURCE_BYTES:",
     "        if False:", "UNBOUNDED_INPUT"),
    ("fdx_evidence_source_not_registered", "mind_universe/ingest_finaldraft.py",
     "        if self.evidence_registry is not None:\n            self.evidence_registry.register_source(\"%s@%s\" % (src[\"source_id\"], src[\"version12\"]), \"SCREENPLAY\",",
     "        if False:\n            self.evidence_registry.register_source(\"%s@%s\" % (src[\"source_id\"], src[\"version12\"]), \"SCREENPLAY\",", "MISSING_PROVENANCE"),
]

CENSUS_MUTATIONS = [   # the census tool's own reachability heuristic (MU-D20-adjacent false-positive fix)
    ("census_dynamic_reachability_disabled", "scripts/mu_census.py",
     "        dyn_in = []\n        for t in tests:\n            with open(os.path.join(repo, t), encoding=\"utf-8\") as fh:\n                if needle in fh.read():\n                    dyn_in.append(t)\n        dyn_in.sort()",
     "        dyn_in = []", "MEASUREMENT_FALSE_POSITIVE"),
    ("census_orphan_ignores_dynamic_evidence", "scripts/mu_census.py",
     "\"orphan_candidate\": not by and not dyn_in and not rel.endswith(\"__init__.py\")}",
     "\"orphan_candidate\": not by and not rel.endswith(\"__init__.py\")}", "MEASUREMENT_FALSE_POSITIVE"),
]

WORKSTATION_MUTATIONS = [   # MU-WORKSTATION-01: the new import route's security-relevant checks
    ("ws_format_allowlist_bypassed", "mind_workstation/app.py",
     "        fmt = SUPPORTED_FORMATS.get(ext)",
     "        fmt = SUPPORTED_FORMATS.get(ext, \"fountain\")", "UNSUPPORTED_FORMAT_ACCEPTED"),
    ("ws_ingest_error_swallowed", "mind_workstation/app.py",
     "        except Exception as e:   # the canonical ingestor's own refusal, shown truthfully — never \"something went wrong\"\n            return render_template(\"error.html\", title=\"Import refused\", detail=\"%s: %s\" % (type(e).__name__, e)), 422",
     "        except Exception as e:\n            return render_template(\"error.html\", title=\"Import refused\", detail=\"something went wrong\"), 422", "TRUTHFUL_ERROR_SUPPRESSED"),
    ("ws_non_utf8_silently_replaced", "mind_workstation/app.py",
     "                report = P.ingest(raw.decode(\"utf-8\", errors=\"strict\"), name=f.filename)",
     "                report = P.ingest(raw.decode(\"utf-8\", errors=\"replace\"), name=f.filename)", "SILENT_CORRUPTION_ACCEPTED"),
    ("ws_scene_desk_shows_every_scenes_dialogue", "mind_workstation/app.py",
     "        lines = sorted((l for l in P.character._load(\"dialogue\").values() if l[\"scene_ref\"] == scene_ref),",
     "        lines = sorted((l for l in P.character._load(\"dialogue\").values() if True),", "WRONG_SCENE_SCOPE"),
    ("ws_invalid_story_time_silently_defaulted", "mind_workstation/app.py",
     "            story_time = float(request.form.get(\"story_time\", \"\"))",
     "            story_time = float(request.form.get(\"story_time\", \"\") or 0)", "SILENT_BAD_INPUT_ACCEPTED"),
    ("ws_character_propositions_leak_across_characters", "mind_workstation/queries.py",
     "        if a[\"character\"] != character_id:\n            continue",
     "        if False:\n            continue", "KNOWLEDGE_CONTAMINATION"),
    ("ws_who_knows_uses_wrong_time", "mind_workstation/queries.py",
     "            st = P.knowledge.state_of(c[\"id\"], prop, at)[\"state\"]",
     "            st = P.knowledge.state_of(c[\"id\"], prop, at + 1000)[\"state\"]", "FUTURE_KNOWLEDGE_LEAK"),
    ("ws_story_hides_contradictions", "mind_workstation/queries.py",
     "    contradictions = P.causality.detect_contradictions()[\"findings\"]",
     "    contradictions = []", "CONTRADICTION_HIDDEN"),
    ("ws_why_fabricates_evidence_status", "mind_workstation/queries.py",
     "        ev = P.evidence.resolve(a[\"source_id\"])",
     "        ev = {\"status\": \"RESOLVED\"}", "FABRICATED_EVIDENCE_STATUS"),
    ("ws_counterfactual_confuses_branch_with_main", "mind_workstation/queries.py",
     "        main = P.causality.event_occurred(eid, branch=\"main\")\n        branch = P.causality.event_occurred(eid, branch=cf[\"branch_id\"])",
     "        main = P.causality.event_occurred(eid, branch=cf[\"branch_id\"])\n        branch = P.causality.event_occurred(eid, branch=cf[\"branch_id\"])", "CANON_BRANCH_CONFUSION"),
    ("ws_briefing_hides_continuity_risks", "mind_workstation/queries.py",
     "    unexplained = [f for f in cont[\"findings\"] if f.get(\"kind\", \"\").endswith(\"UNEXPLAINED\")]",
     "    unexplained = []", "BRIEFING_HIDES_RISK"),
    ("ws_search_matches_everything", "mind_workstation/queries.py",
     "        if term_l in hay:",
     "        if True:", "SEARCH_FALSE_POSITIVE"),
    ("ws_director_fakes_coverage_when_unknown", "mind_workstation/queries.py",
     "            \"coverage_unknown\": coverage[\"truth\"] == \"UNKNOWN\"}",
     "            \"coverage_unknown\": False}", "FAKE_COVERAGE_CLAIM"),
    ("ws_sound_fakes_music_clearance", "mind_workstation/queries.py",
     "             \"flags\": c[\"flags\"], \"usable_as_final\": c[\"usable_as_final\"]} for c in music[\"cues\"]]",
     "             \"flags\": c[\"flags\"], \"usable_as_final\": True} for c in music[\"cues\"]]", "FAKE_MUSIC_CLEARANCE"),
    ("ws_setup_payoff_upgrades_orphan_to_fact", "mind_workstation/queries.py",
     "        status = \"PAID_OFF\" if (\"SETUP\" in roles and \"PAYOFF\" in roles) else \\\n                 \"POSSIBLY_UNRESOLVED\" if el in analysis[\"possible_orphan_setups\"] else \\",
     "        status = \"PAID_OFF\" if (\"SETUP\" in roles and \"PAYOFF\" in roles) else \\\n                 \"PAID_OFF\" if el in analysis[\"possible_orphan_setups\"] else \\", "SETUP_UPGRADED_TO_FACT"),
    ("ws_thread_claims_path_when_none", "mind_workstation/queries.py",
     "            \"has_thread\": bool(char_path or aud_path),",
     "            \"has_thread\": True,", "FABRICATED_THREAD"),
    ("ws_self_knowledge_inflates_ceiling", "mind_workstation/queries.py",
     "    items = []\n    for f in P.universe._load(\"facts\").values():",
     "    items = [{\"truth\": \"OBSERVATION\", \"source_family\": r.get(\"source_id\")} for r in P.evidence.sources()[\"sources\"]]\n    for f in P.universe._load(\"facts\").values():",
     "TRUTH_CEILING_INFLATED"),
    ("ws_self_knowledge_invents_single_score", "mind_workstation/queries.py",
     "        \"scorecard\": {\"single_score\": scorecard.get(\"single_score\"), \"dimensions\": scorecard.get(\"dimensions\"),",
     "        \"scorecard\": {\"single_score\": 0.9, \"dimensions\": scorecard.get(\"dimensions\"),",
     "VANITY_SCORE_INVENTED"),
    ("ws_coverage_treats_no_shots_as_a_gap", "mind_workstation/queries.py",
     "        if not shots:\n            rows.append({\"scene_ref\": sc[\"scene_ref\"], \"heading\": sc[\"heading\"], \"state\": COVERAGE_UNKNOWN_NO_SHOTS,\n                         \"shots\": 0, \"characters_present\": len(present), \"possible_gaps\": [],",
     "        if not shots:\n            rows.append({\"scene_ref\": sc[\"scene_ref\"], \"heading\": sc[\"heading\"], \"state\": COVERAGE_OBSERVED,\n                         \"shots\": 0, \"characters_present\": len(present), \"possible_gaps\": [_name(c) for c in present],",
     "ABSENCE_TREATED_AS_COVERAGE_GAP"),
    ("ws_coverage_guesses_without_subjects", "mind_workstation/queries.py",
     "        if not subjects:\n            rows.append({\"scene_ref\": sc[\"scene_ref\"], \"heading\": sc[\"heading\"], \"state\": COVERAGE_UNKNOWN_NO_SUBJECTS,",
     "        if False:\n            rows.append({\"scene_ref\": sc[\"scene_ref\"], \"heading\": sc[\"heading\"], \"state\": COVERAGE_UNKNOWN_NO_SUBJECTS,",
     "COVERAGE_GUESSED_WITHOUT_SUBJECTS"),
    ("intents_matches_everything", "mind_language/intents.py",
     "    q = _norm(question)\n    if not q:\n        return None",
     "    q = _norm(question)\n    return {\"intent\": \"briefing\", \"params\": {}, \"matched_text\": q}\n    if not q:\n        return None",
     "NL_INTERPRETER_MATCHES_EVERYTHING"),
    ("projects_get_ignores_project_id", "mind_workstation/projects.py",
     "        if project_id not in data:\n            raise ProjectError(\"no such project %r\" % project_id)\n        return dict(data[project_id])",
     "        if not data:\n            raise ProjectError(\"no such project %r\" % project_id)\n        return dict(list(data.values())[0])",
     "PROJECT_ISOLATION_BROKEN"),
    ("nullprovider_claims_configured", "mind_language/provider.py",
     "    identity = \"none (MODEL_NOT_CONFIGURED)\"\n\n    def is_configured(self) -> bool:\n        return False",
     "    identity = \"none (MODEL_NOT_CONFIGURED)\"\n\n    def is_configured(self) -> bool:\n        return True",
     "NULLPROVIDER_CLAIMS_A_MODEL"),
    ("conn_connects_without_validating", "mind_universe/connections.py",
     "    problems = spec[\"probe\"](obj)\n    if problems:",
     "    problems = []\n    if problems:", "NON_CONFORMING_ADAPTER_CONNECTED"),
    ("conn_hz_write_authority_allowed", "mind_universe/connections.py",
     "    for forbidden in (\"write\", \"write_canon\", \"mutate\", \"delete_project\", \"execute\"):",
     "    for forbidden in ():", "HZ_WRITE_AUTHORITY_ACCEPTED"),
    ("conn_captain_write_not_forbidden", "mind_universe/connections.py",
     "    out[\"captain_write\"] = {\"connection\": \"captain\", \"state\": \"FORBIDDEN\",",
     "    out[\"captain_write\"] = {\"connection\": \"captain\", \"state\": \"ALLOWED\",", "CAPTAIN_WRITE_ALLOWED"),
    ("conn_status_leaks_adapter", "mind_universe/connections.py",
     "        r.pop(\"adapter\", None)",
     "        pass", "ADAPTER_OBJECT_LEAKED"),
    ("plat_reveal_skips_screen_order_ledger", "mind_universe/platform.py",
     "        if to_audience and scene_ref:\n            secret = self.knowledge._load(\"secrets\")[secret_id]",
     "        if False:\n            secret = self.knowledge._load(\"secrets\")[secret_id]", "AUDIENCE_LEDGERS_DISAGREE"),
    ("ws_secrets_infer_unrecorded_knowledge", "mind_workstation/queries.py",
     "            \"in_the_dark\": [_name(c) for c in st.get(\"non_knowers\") or []],",
     "            \"in_the_dark\": [],", "SILENCE_TREATED_AS_KNOWLEDGE"),
    ("ws_arc_implies_a_complete_character_arc", "mind_workstation/queries.py",
     "            \"dimensions_available\": 7, \"dimensions_derivable\": 1,",
     "            \"dimensions_available\": 1, \"dimensions_derivable\": 1,", "PARTIAL_ARC_PRESENTED_AS_COMPLETE"),
    ("ws_misattached_analysis_looks_current", "mind_workstation/queries.py",
     "    suspect = untrustworthy_scene_refs(project_rec or {})",
     "    suspect = {}", "STALE_ANALYSIS_MASQUERADES_AS_CURRENT"),
    ("ws_stale_conclusion_published_unmarked", "mind_workstation/queries.py",
     "    stale = stale_proposition_keys(P)",
     "    stale = {}", "STALE_DERIVED_STATE_PUBLISHED_AS_CURRENT"),
    ("ws_misattached_analysis_shown_as_current", "mind_workstation/queries.py",
     "    suspect = untrustworthy_scene_refs(project_rec or {})",
     "    suspect = {}", "STALE_ANALYSIS_MASQUERADES_AS_CURRENT"),
    ("ws_untrustworthy_only_reads_mis_attached", "mind_workstation/queries.py",
     "        if d.get(\"status\") in (\"MIS_ATTACHED\", \"ORPHANED\", \"NEEDS_REVIEW\"):",
     "        if d.get(\"status\") in (\"MIS_ATTACHED\",):", "NEEDS_REVIEW_AND_ORPHANED_SILENTLY_TRUSTED"),
    # A GENUINE cache: the first call computes and stores, every later call serves the stored answer even
    # after canon changes underneath it. (An earlier version of this mutant only READ a cache nothing wrote —
    # a no-op that "survived" for the wrong reason. §060: prove the mutation changes behaviour before
    # counting it.)
    ("ws_derived_state_cached", "mind_workstation/queries.py",
     "def character_profile(P, character_id):",
     "def _cached(fn):\n"
     "    _c = {}\n"
     "    def w(P, character_id):\n"
     "        if character_id not in _c:\n"
     "            _c[character_id] = fn(P, character_id)\n"
     "        return _c[character_id]\n"
     "    return w\n"
     "\n"
     "\n"
     "@_cached\n"
     "def character_profile(P, character_id):",
     "DERIVED_STATE_CACHED_AND_SERVED_STALE"),
    ("ws_profile_serves_recorded_not_derived_state", "mind_workstation/queries.py",
     '        st = P.knowledge.state_of(character_id, prop, latest)\n        knowledge.append({"proposition": _resolve_prop(P, prop), "state": st["state"], "truth": st["truth"],\n                          "stale": stale.get(P.knowledge._pkey(prop))})',
     '        st = P.knowledge.state_of(character_id, prop, latest)\n        acq = [a for a in P.knowledge._load("acquisitions").values()\n               if a["character"] == character_id and P.knowledge._pkey(a["proposition"]) == P.knowledge._pkey(prop)]\n        rec_state = sorted(acq, key=lambda a: a["at"])[-1]["state"] if acq else st["state"]\n        knowledge.append({"proposition": _resolve_prop(P, prop), "state": rec_state, "truth": st["truth"],\n                          "stale": stale.get(P.knowledge._pkey(prop))})',
     "SURFACE_SERVES_STALE_RECORDED_STATE"),
    # MU-REALFILM-REPAIR-01 §14 — each attacks a property the real screenplay proved necessary.
    ("rf_intro_detector_removed", "mind_universe/ingest.py",
     "        m = INTRO_LINE_INITIAL_RE.match(line)",
     "        m = None", "SILENT_CHARACTER_VANISHES_AGAIN"),
    ("rf_appositive_detector_removed", "mind_universe/ingest.py",
     "        m = INTRO_APPOSITIVE_RE.match(line)",
     "        m = None", "APPOSITIVE_INTRODUCTIONS_LOST"),
    ("rf_display_context_ignored", "mind_universe/ingest.py",
     "            if _display_context(lines, i):",
     "            if False:", "SIGNAGE_BECOMES_A_SPEAKING_CHARACTER"),
    ("rf_allcaps_action_becomes_character", "mind_universe/ingest.py",
     "        m = INTRO_LINE_INITIAL_RE.match(line)\n        if m and not NOT_A_PERSON.match(m.group(1)):",
     "        m = re.match(r\"^([A-Z][A-Z0-9 .'!-]{2,38})$\", line)\n        if m and not NOT_A_PERSON.match(m.group(1)):",
     "NINETEEN_PHANTOMS_ADMITTED"),
    ("rf_display_text_hidden", "mind_universe/ingest.py",
     "                out[\"display_text\"].append({\"line\": i + 1, \"text\": \"\\n\".join(blk),",
     "                _ = ({\"line\": i + 1, \"text\": \"\\n\".join(blk),", "SUPPRESSED_MATERIAL_HIDDEN"),
    ("rf_introductions_not_registered", "mind_universe/ingest.py",
     "            if intro[\"name\"] not in sc_[\"characters\"]:",
     "            if False:", "INTRODUCED_CHARACTER_NOT_IN_CAST"),
    ("ws_operator_input_attributed_to_screenplay", "mind_workstation/app.py",
     "    pv = make_provenance(src, \"NOTES\", P.universe_id, \"1\", reason, source_family=\"operator:\")",
     "    scr = [s for s in P.evidence.sources()[\"sources\"] if s[\"kind\"] == \"SCREENPLAY\"]\n"
     "    pv = make_provenance(scr[0][\"source_id\"] if scr else src, \"SCREENPLAY\", P.universe_id, \"1\", reason)",
     "OPERATOR_ASSERTION_DISGUISED_AS_SCREENPLAY"),
    ("ws_requirement_accepts_non_formal_domain", "mind_workstation/app.py",
     "        if not (label and subject and predicate and value) or domain not in _pm.FORMAL_DOMAINS:",
     "        if not (label and subject and predicate and value):", "NON_FORMAL_DOMAIN_REASONED_OVER"),
    ("ws_observation_accepts_typed_knowledge", "mind_workstation/app.py",
     "        enterable = tuple(d for d in _cm.ARC_DIMENSIONS if d != \"KNOWLEDGE\")",
     "        enterable = _cm.ARC_DIMENSIONS", "ASSERTION_OVERWRITES_DERIVED_KNOWLEDGE"),
    ("ws_clearance_vocabulary_unchecked", "mind_workstation/app.py",
     "        if not cue_id or clearance not in _em.CLEARANCE:",
     "        if not cue_id:", "ARBITRARY_CLEARANCE_STATE_ACCEPTED"),
    ("ws_untagged_line_reads_consistent", "mind_workstation/queries.py",
     "                     \"state\": \"UNTAGGED\" if not checks else \"CHECKED\"})",
     "                     \"state\": \"CHECKED\"})", "UNCHECKED_LINE_LOOKS_INNOCENT"),
    ("claim_recorded_without_evidence", "mind_universe/character_mind.py",
     "        self._need(evidence_id, provenance, \"CLAIM_SOURCE_REQUIRED\", line_id=line_id)",
     "        pass", "CLAIM_WITHOUT_PROVENANCE"),
    ("ws_ask_claims_model_involved", "mind_workstation/app.py",
     "        answer = nl.ask(P, question, provider)",
     "        answer = nl.ask(P, question, provider)\n        answer.provenance[\"model_involved_in_facts\"] = True",
     "ASK_MISREPORTS_MODEL_INVOLVEMENT"),
    ("ws_shotlist_row_bound_removed", "mind_workstation/app.py",
     "        if row_count > MAX_SHOTLIST_ROWS:",
     "        if False:", "OVERSIZED_IMPORT_HANGS_WORKSTATION"),
    ("ws_screenplay_scene_bound_removed", "mind_workstation/app.py",
     "    if n > MAX_SCREENPLAY_SCENES:",
     "    if False:", "OVERSIZED_SCREENPLAY_HANGS_WORKSTATION"),
    ("ws_shotlist_guesses_columns", "mind_workstation/app.py",
     "        missing = [k for k in (\"scene\", \"label\") if k not in mapping]\n        if missing:",
     "        missing = []\n        if missing:", "SHOTLIST_COLUMNS_GUESSED"),
    ("ws_shotlist_silent_empty_import", "mind_workstation/app.py",
     "        missing_cols = [c for c in mapping.values() if c not in headers]",
     "        missing_cols = []", "SILENT_EMPTY_IMPORT_LOOKS_LIKE_SUCCESS"),
    ("ws_shotlist_infers_coverage", "mind_workstation/queries.py",
     "            \"coverage_claim\": \"NONE — MIND does not infer coverage from an absence of entries\",",
     "            \"coverage_claim\": \"scenes with no recorded shots are uncovered\",", "COVERAGE_INFERRED_FROM_ABSENCE"),
    ("ws_production_empty_claims_no_problem", "mind_workstation/queries.py",
     "        \"nothing_recorded\": not (cont[\"findings\"] or frictions or sets or decisions.get(\"decisions\")),",
     "        \"nothing_recorded\": False,", "EMPTY_PRESENTED_AS_NO_PROBLEM"),
    ("ws_production_leaks_raw_entity_id", "mind_workstation/queries.py",
     "        try:\n            return P.universe.entity(eid)[\"display_name\"]\n        except UnknownEntity:   # MIND-NEXT-02: only an unknown id falls back; a corrupt store must propagate\n            return eid\n\n    sets = []",
     "        return eid\n\n    sets = []", "PRODUCTION_RAW_ID_LEAKED"),
    ("ws_production_hides_contradictions", "mind_workstation/queries.py",
     "        \"contradiction_sets\": sets, \"impossible\": bool(sets), \"impossible_truth\": imp.get(\"truth\"),",
     "        \"contradiction_sets\": [], \"impossible\": False, \"impossible_truth\": imp.get(\"truth\"),", "PROVEN_CONTRADICTION_HIDDEN"),
    ("ws_bounded_irony_claims_complete", "mind_workstation/queries.py",
     "            \"irony_complete\": len(scenes) == len(anchored)}",
     "            \"irony_complete\": True}", "PARTIAL_SCAN_CLAIMED_COMPLETE"),
    ("ws_draft_uses_uploaded_filename_as_identity", "mind_workstation/app.py",
     "        doc_name = rec.get(\"source_filename\") or f.filename",
     "        doc_name = f.filename", "DRAFT_IDENTITY_FROM_UPLOAD_NAME"),
    ("ws_draft_snapshot_taken_after_ingest", "mind_workstation/app.py",
     "        before = draft_carry.snapshot(P)          # BEFORE ingest — cannot be recovered afterwards",
     "        before = {\"by_signature\": {}, \"ref_to_signature\": {}}", "DRAFT_SNAPSHOT_LOST"),
    ("ws_cross_site_state_change_allowed", "mind_workstation/hardening.py",
     "        if stated and not is_loopback(stated):",
     "        if False:", "CSRF_GUARD_DISABLED"),
    ("ws_forged_host_accepted", "mind_workstation/hardening.py",
     "    if not is_loopback(host_header):",
     "    if False:", "DNS_REBINDING_GUARD_DISABLED"),
    ("ws_hardening_guard_not_wired", "mind_workstation/app.py",
     "        verdict = check_request(request.method, request.headers.get(\"Host\"),\n                                request.headers.get(\"Origin\"), request.headers.get(\"Referer\"))",
     "        verdict = None", "HARDENING_BYPASSED"),
]

LANGUAGE_MUTATIONS = [   # MU-MODEL-01: the natural-language layer must never author facts or upgrade epistemic class
    ("lang_unrecognized_question_fabricates", "mind_language/nl.py",
     "    if parsed is None:\n        return A.not_understood(question, provider.identity)",
     "    if parsed is None:\n        parsed = {\"intent\": \"briefing\", \"params\": {}, \"matched_text\": question}", "NL_FABRICATES_ANSWER"),
    ("lang_provenance_hides_model_noninvolvement", "mind_language/nl.py",
     "    return {\"query\": query, \"model_involved_in_facts\": False, \"model_routed_selection\": model_routed,",
     "    return {\"query\": query, \"model_involved_in_facts\": True, \"model_routed_selection\": model_routed,", "NL_PROVENANCE_FALSIFIED"),
    ("lang_answer_upgrades_state_to_knows", "mind_language/answer.py",
     "        if state == \"KNOWS\":\n            phrase = \"knows (%s: %s) — evidenced\" % (subj, what)\n        elif state == \"FALSE_BELIEF\":",
     "        if state in (\"KNOWS\", \"DOES_NOT_KNOW\", \"BELIEVES\", \"SUSPECTS\", \"FALSE_BELIEF\"):\n            phrase = \"knows (%s: %s) — evidenced\" % (subj, what)\n        elif state == \"FALSE_BELIEF\":", "NL_UPGRADES_EPISTEMIC_CLASS"),
    ("lang_who_knows_leaks_future_via_nl", "mind_workstation/queries.py",
     "            st = P.knowledge.state_of(c[\"id\"], prop, at)[\"state\"]",
     "            st = P.knowledge.state_of(c[\"id\"], prop, at + 100000)[\"state\"]", "NL_BACKWARD_LEAK"),
    ("lang_gaps_report_known_facts", "mind_language/explain.py",
     "        if k[\"state\"] in (\"DOES_NOT_KNOW\", \"UNKNOWN\"):",
     "        if k[\"state\"] in (\"DOES_NOT_KNOW\", \"UNKNOWN\", \"KNOWS\"):", "NL_GAP_REPORTS_KNOWN_AS_GAP"),
    ("lang_explain_hides_model_status", "mind_language/explain.py",
     "    lines.append(\"Model involvement in these facts: NONE (MODEL_NOT_CONFIGURED). Facts are the deterministic engine's.\")",
     "    pass  # MUTANT: drop the model-involvement statement from explanations", "NL_EXPLAIN_HIDES_MODEL"),
    ("lang_explain_fabricates_evidence", "mind_language/explain.py",
     "            if not why.get(\"found\"):\n                lines.append(\"  - %s: no recorded acquisition; MIND does not claim to know how (honest gap).\" % label)\n                continue",
     "            if not why.get(\"found\"):\n                lines.append(\"  - %s: reached via observation (evidence resolved).\" % label)\n                continue", "NL_EXPLAIN_FABRICATES_EVIDENCE"),
    ("lang_production_drops_scheduling_disclaimer", "mind_language/answer.py",
     "        lines.append(\"These are recorded observations, not scheduling conclusions. MIND has scheduled nothing.\")",
     "        pass  # MUTANT: drop the not-a-schedule disclaimer", "NL_FRICTION_READS_AS_SCHEDULE"),
    ("lang_production_resolves_contradiction", "mind_language/answer.py",
     "        lines.append(\"MIND explains the contradiction; it will not tell you which requirement to drop.\")",
     "        lines.append(\"Drop the weaker requirement to resolve this.\")", "NL_CONTRADICTION_RESOLVED"),
    ("lang_coverage_claims_uncovered", "mind_language/answer.py",
     "    lines.append(\"A possible gap is an observation about what is on record. MIND will not tell you a scene is \"\n                 \"uncovered — that is your call.\")",
     "    lines.append(\"These scenes are uncovered.\")", "NL_COVERAGE_VERDICT"),
    ("lang_phrase_accepts_invalid_style", "mind_language/phrasing.py",
     "        if choice in offered:           # validate against MIND's own set; anything else is ignored\n            return choice",
     "        if choice is not None:\n            return choice", "NL_PHRASE_ACCEPTS_UNVALIDATED_STYLE"),
    ("lang_phrase_flips_model_facts", "mind_language/nl.py",
     "    return {\"query\": query, \"model_involved_in_facts\": False, \"model_routed_selection\": model_routed,\n            \"phrasing_style\": phrasing_style,",
     "    return {\"query\": query, \"model_involved_in_facts\": bool(phrasing_style and phrasing_style != \"detailed\"), \"model_routed_selection\": model_routed,\n            \"phrasing_style\": phrasing_style,", "NL_PHRASE_FLIPS_MODEL_FACTS"),
]

DRAFT_MUTATIONS = [   # MU-DRAFT-01: carry-forward must never carry across a changed scene, nor hide mis-attachment
    ("draft_carries_changed_scene", "mind_universe/draft_carry.py",
     "        if d[\"status\"] != CARRIED:\n            skipped.append(d)\n            continue",
     "        if False:\n            skipped.append(d)\n            continue", "CARRIED_ACROSS_CHANGED_SCENE"),
    ("draft_hides_mis_attachment", "mind_universe/draft_carry.py",
     "            if old_at_ref is not None and old_at_ref[0] != s[\"heading\"]:",
     "            if False:", "MIS_ATTACHMENT_HIDDEN"),
    ("delta_reports_unaffected_analysis", "mind_universe/draft_delta.py",
     "        if status == UNAFFECTED:\n            return",
     "        if False:\n            return", "DELTA_NOISE_BURIES_FINDINGS"),
    ("delta_hides_mis_attached", "mind_universe/draft_delta.py",
     "        if d[\"status\"] == DC.MIS_ATTACHED:\n            return MIS_ATTACHED, d[\"heading\"]",
     "        if False:\n            return MIS_ATTACHED, d[\"heading\"]", "DELTA_HIDES_MIS_ATTACHMENT"),
    ("delta_leaks_raw_entity_id", "mind_universe/draft_delta.py",
     "        try:\n            return P.universe.entity(eid)[\"display_name\"]\n        except UnknownEntity:   # MIND-NEXT-02: only an unknown id falls back; a corrupt store must propagate\n            return eid",
     "        return eid", "RAW_ID_LEAKED_TO_FILMMAKER"),
    ("draft_signature_ignores_dialogue", "mind_universe/draft_carry.py",
     "    return (scene_dict[\"heading\"], tuple(dialogue_lines))",
     "    return (scene_dict[\"heading\"],)", "CHANGED_SCENE_LOOKS_UNCHANGED"),
]

HARD_MUTATIONS = [   # MU-PLATFORM-01 teflon hardening: nothing half-written, nothing lost, nothing oversized, nothing in a checkout
    ("hard_store_lock_removed", "mind_universe/ownership.py",
     "            fcntl.flock(fh, fcntl.LOCK_EX)\n            try:\n                yield",
     "            try:\n                yield", "CONCURRENT_REGISTRATION"),
    ("hard_mutate_reads_outside_lock", "mind_universe/ownership.py",
     "        with self.locked():\n            doc = self.read_json(name, default if default is not None else {})",
     "        doc = self.read_json(name, default if default is not None else {})\n        with self.locked():", "CONCURRENT_REGISTRATION"),
    ("hard_dotfiles_listed_as_stores", "mind_universe/ownership.py",
     "                      and not n.endswith(\".tmp\") and not n.startswith(\".\"))",
     "                      and not n.endswith(\".tmp\"))", "SHADOW_STORE"),
    ("hard_oversized_input_accepted", "mind_universe/ingest.py",
     "        if len(text.encode(\"utf-8\")) > self.MAX_SOURCE_BYTES:",
     "        if False:", "UNBOUNDED_INPUT"),
    ("hard_non_str_input_accepted", "mind_universe/ingest.py",
     "        if not isinstance(text, str):\n            raise IngestError(",
     "        if False:\n            raise IngestError(", "UNBOUNDED_INPUT"),
    ("hard_root_inside_git_allowed", "mind_universe/runtime_root.py",
     "        elif _inside_git_checkout(path):",
     "        elif False:", "REPOSITORY_CONTAMINATION"),
    ("hard_double_decide_allowed", "mind_universe/production_mind.py",
     "            if d[\"state\"] == \"DECIDED\":\n                self._refuse(ProductionMindError, \"DECISION_ALREADY_DECIDED\"",
     "            if False:\n                self._refuse(ProductionMindError, \"DECISION_ALREADY_DECIDED\"", "DOUBLE_PROMOTION"),
    ("hard_evidence_registration_unlocked", "mind_universe/evidence.py",
     "        return self.store.mutate(self.FILE, _register)",
     "        _reg = self._load(); _r = _register(_reg); self._save(_reg); return _r", "CONCURRENT_REGISTRATION"),
]

REHEARSAL_MUTATIONS = [
    ("cli_entry_malformed_map_accepted", "mind_universe/cli_entry.py",
     "                        if \"=\" not in item:\n                            print(json.dumps({\"refused\": \"malformed --map %r; use FIELD=COLUMN\" % item, \"truth\": \"UNKNOWN\"})); return 2",
     "                        if \"=\" not in item:\n                            item = item + \"=\" + item", "FORMAT_GUESSED"),
]

GATE_MUTATIONS = [
    ("gate_digest_drops_result_lines", "scripts/mu_gate.py",
     "    lines = sorted(m.group(0) for m in _RESULT_RE.finditer(stderr))\n    ran = re.search(",
     "    lines = []\n    ran = re.search(", "VACUOUS_DIGEST"),
    ("gate_digest_ignores_identities", "scripts/mu_gate.py",
     "    digest = hashlib.sha256((\"\\n\".join(lines) + \"\\nRAN=%s MATCHED=%d\" % (n if n is not None else \"?\", len(lines))).encode(\"utf-8\")).hexdigest()",
     "    digest = hashlib.sha256((\"RAN=%s MATCHED=%d\" % (n if n is not None else \"?\", len(lines))).encode(\"utf-8\")).hexdigest()", "VACUOUS_DIGEST"),
    ("gate_reconciliation_removed", "scripts/mu_gate.py",
     "    ok = bool(re.search(r\"^OK\\s*\", stderr, re.M)) and n is not None and len(lines) == n and n > 0",
     "    ok = bool(re.search(r\"^OK\\s*\", stderr, re.M)) and n is not None and n > 0", "UNRECONCILED_COUNT"),
    ("gate_empty_run_credited", "scripts/mu_gate.py",
     "and n is not None and len(lines) == n and n > 0",
     "and n is not None and len(lines) == n", "VACUOUS_PASS"),
    ("gate_identity_probe_always_refuses", "scripts/mu_gate.py",
     "    return {\"rc\": r.returncode, \"refused\": \"TARGET_IDENTITY_REFUSED\" in r.stderr,",
     "    return {\"rc\": r.returncode, \"refused\": True,", "CONTROL_INVERTED"),
    ("gate_ckg_bind_accepts_any_head", "scripts/mu_checkpoint_gate.py",
     "        if not head or not (head == cand or (len(cand) >= 7 and head.startswith(cand))):",
     "        if False:", "IDENTITY_UNBOUND"),
    ("gate_ckg_extra_verdicts_ignored", "scripts/mu_checkpoint_gate.py",
     "            if v != \"KILLED\" and s.get(v, 0) != 0:",
     "            if False:", "DENOMINATOR_GAME"),
    ("gate_ckg_red_baseline_accepted", "scripts/mu_checkpoint_gate.py",
     "        if not base.get(\"green\"):\n            findings.append(\"%s baseline was not GREEN (or was skipped)\" % name)",
     "        if False:\n            findings.append(\"%s baseline was not GREEN (or was skipped)\" % name)", "RED_BASELINE_ACCEPTED"),
]

# Self-test controls: (expected verdict, mutant). Proves the harness can
# emit each verdict for the right reason (§11.5 meta-evidence).
SELF_TEST_CONTROLS = [
    ("KILLED", ("ctl_killed_traversal_check_removed", "mind_universe/ownership.py",
                "        if not isinstance(name, str) or not _NAME_RE.match(name) or \"..\" in name:",
                "        if not isinstance(name, str):", "CONTROL")),
    ("SURVIVED", ("ctl_survived_noop_docstring", "mind_universe/ownership.py",
                  "Storage in this base is JSON documents",
                  "Storage in this base is JSON documents (control no-op)", "CONTROL")),
    ("MALFORMED_MUTANT", ("ctl_malformed_syntax_error", "mind_universe/ownership.py",
                          "MU_WRITABLE_OWNERS = (\"UNIVERSE\", \"MIND\")",
                          "MU_WRITABLE_OWNERS = (\"UNIVERSE\", \"MIND\"", "CONTROL")),
    ("MALFORMED_MUTANT", ("ctl_crash_at_import", "mind_universe/ownership.py",
                          "MU_WRITABLE_OWNERS = (\"UNIVERSE\", \"MIND\")",
                          "raise RuntimeError('crash is not a kill')\nMU_WRITABLE_OWNERS = (\"UNIVERSE\", \"MIND\")",
                          "CONTROL")),
    ("NOT_APPLIED", ("ctl_not_applied_anchor_missing", "mind_universe/ownership.py",
                     "THIS ANCHOR DOES NOT EXIST 0xDEADBEEF", "x", "CONTROL")),
    # scripts/mu_gate.py became reachable once the gate scripts gained their own battery (tests/test_mu_gate_scripts.py);
    # the unreachable-module control now targets the closure reconciler, which no test imports
    ("NOT_APPLIED", ("ctl_not_applied_unreachable_module", "scripts/mu_closure_reconcile.py",
                     "import argparse", "import argparse  # unreachable by battery", "CONTROL")),
    ("TIMEOUT", ("ctl_timeout_hang_at_import", "mind_universe/ownership.py",
                 "MU_WRITABLE_OWNERS = (\"UNIVERSE\", \"MIND\")",
                 "import time as _t; _t.sleep(60)\nMU_WRITABLE_OWNERS = (\"UNIVERSE\", \"MIND\")",
                 "CONTROL")),
]


def load_inherited():
    path = os.path.join(REPO, "scripts", "test_the_tests.py")
    with open(path, encoding="utf-8") as f:
        src = f.read()
    ns = {"__file__": path}
    exec(src.split("def run_battery")[0], ns)  # noqa: S102 - trusted repo file
    return [(n, rel, old, new, "INHERITED") for n, rel, old, new in ns["MUTATIONS"]]


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _module_name(rel):
    if not rel.endswith(".py"):
        return None
    name = rel[:-3].replace(os.sep, ".").replace("/", ".")
    # MU-D20: a package's __init__.py is imported as the package name, never as "<pkg>.__init__";
    # deriving the latter made real kills in package modules read as NOT_APPLIED (unreachable)
    return name[:-len(".__init__")] if name.endswith(".__init__") else name


def _scrubbed_env():
    env = dict(os.environ)
    for k in list(env):
        if k.startswith("MU_EXPECTED_"):
            del env[k]
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


BATTERY_CMD = [sys.executable, "-c",
               "import atexit, sys\n"
               "def _r():\n"
               "    m = sys.argv[1]\n"
               "    sys.stderr.write('MU_REACHED %s %s\\n' % (m, m in sys.modules))\n"
               "atexit.register(_r)\n"
               "import unittest\n"
               "unittest.main(module=None, argv=['battery', 'discover', '-s', 'tests'])"]


def run_contained(cmd, cwd, timeout, env=None):
    """FINAL CLOSURE §017: run `cmd` with TMPDIR/TMP/TEMP pointing at a fresh scratch directory that is reclaimed
    afterwards, whatever the outcome. Returns the subprocess result fields plus scratch_reclaimed (entries removed)."""
    scratch = tempfile.mkdtemp(prefix="mu-battery-tmp-")
    env = dict(env if env is not None else _scrubbed_env())
    for k in ("TMPDIR", "TMP", "TEMP"):
        env[k] = scratch
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        out = {"timeout": False, "rc": r.returncode, "out": r.stdout, "err": r.stderr}
    except subprocess.TimeoutExpired:
        out = {"timeout": True}
    except OSError as e:
        out = {"infra_error": str(e)}
    finally:
        reclaimed = len(os.listdir(scratch)) if os.path.isdir(scratch) else 0
        shutil.rmtree(scratch, ignore_errors=True)
    out["scratch_reclaimed"] = reclaimed
    return out


# Guards that cannot distinguish a defect from any applied mutation (they read the registry itself). A kill seen only
# by one of these is WRONG_GUARD, never a kill (§020), and the guard is skipped while a mutant is applied.
EXCLUDED_GUARDS = ("test_all_mu_mutant_anchors_exist_in_source",)


def run_battery(path, module, timeout, mutant=None):
    env = _scrubbed_env()
    if mutant:
        env["MU_MUTANT_ACTIVE"] = mutant
    return run_contained(BATTERY_CMD + [module or "-"], path, timeout, env=env)


def parse_battery(text):
    ran = _RAN_RE.search(text)
    ran_n = int(ran.group(1)) if ran else 0
    failures = errors = 0
    m = _FAILED_RE.search(text)
    if m:
        for part in m.group(1).split(","):
            im = _ITEM_RE.match(part.strip())
            if im:
                if im.group(1) == "failures":
                    failures = int(im.group(2))
                else:
                    errors = int(im.group(2))
    failing = ["%s.%s" % (f[2], f[1]) for f in _FAILING_RE.findall(text)][:5]
    ok = bool(re.search(r"^OK", text, re.M)) and failures == 0 and errors == 0
    return {"ran": ran_n, "failures": failures, "errors": errors,
            "ok": ok, "failing": failing}


def classify(meta):
    """Pure verdict function over meta-evidence. Order matters."""
    if meta.get("infra_error"):
        return "INFRA_ERROR", meta["infra_error"]
    if not meta.get("anchor_found"):
        return "NOT_APPLIED", "anchor not found in target"
    if meta.get("bytes_changed", 0) == 0:
        return "NOT_APPLIED", "replacement identical to anchor"
    if meta.get("syntax_valid") is False:
        return "MALFORMED_MUTANT", "mutated file does not compile"
    if meta.get("timeout"):
        return "TIMEOUT", "battery exceeded time limit"
    b = meta.get("battery") or {}
    # crash rules come BEFORE reachability: a module that crashes at import
    # is "unreachable" only because it crashed, and crash ≠ kill.
    if b.get("ran", 0) == 0:
        return "MALFORMED_MUTANT", "battery ran 0 tests (import/discovery crash ≠ kill)"
    if b.get("failures", 0) == 0 and b.get("errors", 0) >= STORM_RATIO * b["ran"]:
        return "MALFORMED_MUTANT", "error storm across battery (crash ≠ kill)"
    if meta.get("target_reachable") is False:
        if meta.get("import_crash"):
            return "MALFORMED_MUTANT", "target crashed at import (crash ≠ kill)"
        return "NOT_APPLIED", "target module never imported by battery (unreachable ≠ kill)"
    if b.get("ok"):
        return "SURVIVED", "battery stayed green"
    if b.get("failures", 0) > 0 or b.get("errors", 0) > 0:
        failing = [f for f in (b.get("failing") or [])]
        if failing and all(any(g in f for g in EXCLUDED_GUARDS) for f in failing):
            return "WRONG_GUARD", "only an excluded guard failed (%s): unrelated guard kill is not a kill" % ", ".join(EXCLUDED_GUARDS)
        return "KILLED", "battery failed as required"
    return "HARNESS_ERROR", "battery non-green but no failures/errors parsed"


def run_mutant(mutant, timeout=300, repo=REPO):
    name, rel, old, new, family = mutant
    meta = {"name": name, "file": rel, "family": family, "anchor_found": False,
            "bytes_changed": 0, "syntax_valid": None, "target_reachable": None,
            "battery": None, "timeout": False, "duration_s": None,
            "anchor_sha": _sha(old.encode("utf-8"))[:16]}
    t0 = time.time()
    try:
        with tempfile.TemporaryDirectory(prefix="mu-mutant-") as tmp:
            dst = os.path.join(tmp, "candidate")
            shutil.copytree(repo, dst, ignore=shutil.ignore_patterns(
                ".git", "__pycache__", "var", "*.pyc", "evidence"))
            target = os.path.join(dst, rel)
            if not os.path.isfile(target):
                meta["reason"] = "target file missing"
            else:
                with open(target, encoding="utf-8") as f:
                    src = f.read()
                if old in src:
                    meta["anchor_found"] = True
                    mutated = src.replace(old, new, 1)
                    meta["bytes_changed"] = sum(1 for a, b in zip(src, mutated) if a != b) \
                        + abs(len(mutated) - len(src))
                    if meta["bytes_changed"]:
                        with open(target, "w", encoding="utf-8") as f:
                            f.write(mutated)
                        meta["mutated_sha"] = _sha(mutated.encode("utf-8"))[:16]
                        if rel.endswith(".py"):
                            try:
                                py_compile.compile(target, doraise=True)
                                meta["syntax_valid"] = True
                            except py_compile.PyCompileError:
                                meta["syntax_valid"] = False
                        if meta["syntax_valid"] is not False:
                            mod = _module_name(rel)
                            res = run_battery(dst, mod, timeout, mutant=name)
                            if res.get("timeout"):
                                meta["timeout"] = True
                            elif res.get("infra_error"):
                                meta["infra_error"] = res["infra_error"]
                            else:
                                text = res["out"] + res["err"]
                                rm = re.search(r"^MU_REACHED (\S+) (True|False)", res["err"], re.M)
                                meta["target_reachable"] = (rm.group(2) == "True") if rm else None
                                # an import-time crash inside the target shows up as a
                                # traceback through the mutated file itself
                                meta["import_crash"] = (meta["target_reachable"] is False
                                                        and "Traceback" in res["err"]
                                                        and os.path.join("candidate", rel) in res["err"])
                                meta["battery"] = parse_battery(text)
                                meta["battery_executed"] = meta["battery"]["ran"] > 0
    except Exception as e:  # harness itself failed
        meta["harness_error"] = "%s: %s" % (type(e).__name__, e)
        meta["verdict"], meta["reason"] = "HARNESS_ERROR", meta["harness_error"]
        meta["duration_s"] = round(time.time() - t0, 2)
        return meta
    meta["verdict"], meta["reason"] = classify(meta)
    meta["duration_s"] = round(time.time() - t0, 2)
    return meta


def tree_state(repo=REPO):
    def g(*a):
        r = subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    return {"head": g("rev-parse", "HEAD"),
            "worktree": g("status", "--porcelain"),
            "index": g("diff", "--cached", "--stat"),
            "tags": _sha((g("show-ref", "--tags") or "").encode())[:16]}


def _load_resume(path):
    done = {}
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    rec = json.loads(line)
                    done[rec["name"]] = rec
    return done


def baseline_green(timeout=600, repo=REPO):
    """MU-D8: a mutant can only be credited against a GREEN baseline. Run the
    unmutated battery in a disposable copy first; a red baseline makes every
    verdict meaningless (red-by-default reads as 'killed')."""
    with tempfile.TemporaryDirectory(prefix="mu-baseline-") as tmp:
        dst = os.path.join(tmp, "candidate")
        shutil.copytree(repo, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "var", "*.pyc", "evidence"))
        res = run_battery(dst, None, timeout)
    if res.get("timeout") or res.get("infra_error"):
        return {"green": False, "reason": "baseline battery did not complete", "detail": res}
    b = parse_battery(res["out"] + res["err"])
    return {"green": bool(b["ok"] and b["ran"] > 0), "ran": b["ran"], "failures": b["failures"],
            "errors": b["errors"], "failing": b["failing"]}


def is_control(record_or_mutant):
    """A registered no-op control: its family string begins with CONTROL. Expected verdict: SURVIVED."""
    fam = record_or_mutant.get("family", "") if isinstance(record_or_mutant, dict) else (record_or_mutant[4] if len(record_or_mutant) > 4 else "")
    return str(fam).startswith("CONTROL")


def evaluate_campaign(ev):
    """PASS iff every non-control mutant is KILLED, every control SURVIVED, nothing malformed/errored/timed out/
    unapplied, and the tree was restored. Returns (ok, reason)."""
    s = ev["summary"]
    bad = s["SURVIVED"] + s["HARNESS_ERROR"] + s["INFRA_ERROR"] + s["MALFORMED_MUTANT"] + s["TIMEOUT"] + s["NOT_APPLIED"] + s.get("WRONG_GUARD", 0)
    restored_ok = all(ev["restoration"][k] for k in ("worktree_restored", "index_restored", "head_unchanged", "tags_unchanged"))
    if bad:
        return False, "%d non-control mutant(s) not KILLED (survived/malformed/error/timeout/not-applied)" % bad
    if s.get("CONTROL_KILLED", 0):
        return False, "%d no-op control(s) were KILLED: the battery does not discriminate" % s["CONTROL_KILLED"]
    if not restored_ok:
        return False, "worktree/index/head/tags not restored"
    return True, ""


def campaign(mutants, timeout, evidence_path=None, label="MU", resume_path=None, skip_baseline=False):
    before = tree_state()
    base = {"green": None, "skipped": True} if skip_baseline else baseline_green(timeout=max(timeout, 300))
    if not skip_baseline:
        print("BASELINE: %s (%s tests, failures=%s errors=%s)" % (
            "GREEN" if base["green"] else "RED — campaign refused", base.get("ran"), base.get("failures"), base.get("errors")))
        if not base["green"]:
            ev = {"label": label, "repo": REPO, "head": before["head"], "baseline": base, "mutants": [],
                  "summary": {k: 0 for k in VERDICTS}, "total": 0, "refused": "BASELINE_RED",
                  "generated_at": time.time()}
            if evidence_path:
                with open(evidence_path, "w", encoding="utf-8") as f:
                    json.dump(ev, f, indent=1, sort_keys=True)
            return ev
    done = _load_resume(resume_path)
    results = [done[m[0]] for m in mutants if m[0] in done]
    if results:
        print("resumed %d previously recorded verdicts from %s" % (len(results), resume_path))
    for m in mutants:
        if m[0] in done:
            continue
        r = run_mutant(m, timeout=timeout)
        results.append(r)
        if resume_path:
            with open(resume_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(r, sort_keys=True) + "\n")
        print("%-17s %-52s %s" % (r["verdict"], r["name"], r["reason"]), flush=True)
    after = tree_state()
    summary = {k: sum(1 for r in results if r["verdict"] == k) for k in VERDICTS}
    # FINAL CLOSURE §020/§041: a registered no-op CONTROL (family begins with "CONTROL") is expected to SURVIVE — it proves
    # the battery discriminates defects from harmless edits. Controls are counted apart so a surviving control is not a
    # failure and a killed control is.
    summary["CONTROL_SURVIVED"] = sum(1 for r in results if is_control(r) and r["verdict"] == "SURVIVED")
    summary["CONTROL_KILLED"] = sum(1 for r in results if is_control(r) and r["verdict"] == "KILLED")
    summary["CONTROL_NOT_APPLIED"] = sum(1 for r in results if is_control(r) and r["verdict"] not in ("SURVIVED", "KILLED"))
    summary["SURVIVED"] -= summary["CONTROL_SURVIVED"]
    summary["KILLED"] -= sum(1 for r in results if is_control(r) and r["verdict"] == "KILLED")
    restored = {"worktree_restored": before["worktree"] == after["worktree"],
                "index_restored": before["index"] == after["index"],
                "worktree_clean": after["worktree"] == "",
                "index_clean": after["index"] == "",
                "head_unchanged": before["head"] == after["head"],
                "tags_unchanged": before["tags"] == after["tags"]}
    evidence = {"label": label, "repo": REPO, "head": after["head"], "baseline": base,
                "mutants": results, "summary": summary, "restoration": restored,
                "total": len(results), "generated_at": time.time()}
    if evidence_path:
        with open(evidence_path, "w", encoding="utf-8") as f:
            json.dump(evidence, f, indent=1, sort_keys=True)
    print("\n%s campaign: %s  restoration=%s" % (label, json.dumps(summary), json.dumps(restored)))
    return evidence


def self_test(timeout=20, evidence_path=None):
    print("HARNESS SELF-TEST — each control must produce its expected verdict")
    base = baseline_green(timeout=max(timeout, 300))
    ok = bool(base["green"])
    print("BASELINE: %s" % ("GREEN" if base["green"] else "RED — self-test cannot be trusted"))
    rows = []
    for expected, mutant in SELF_TEST_CONTROLS:
        # MU-D22: the hang control sleeps 60s and only needs to prove the TIMEOUT verdict; every other control
        # gets the full battery budget (the CLI's --timeout was previously ignored here: a hard-coded 20s that
        # a 1000-test battery could no longer meet, producing false TIMEOUT verdicts and a false FAIL)
        r = run_mutant(mutant, timeout=(min(timeout, 30) if mutant[0] == "ctl_timeout_hang_at_import" else timeout))
        got = r["verdict"]
        good = got == expected
        ok &= good
        rows.append({"control": mutant[0], "expected": expected, "got": got,
                     "reason": r["reason"], "pass": good})
        print("%-4s %-38s expected=%-16s got=%-16s %s" % (
            "PASS" if good else "FAIL", mutant[0], expected, got, r["reason"]))
    if evidence_path:
        with open(evidence_path, "w", encoding="utf-8") as f:
            json.dump({"self_test": rows, "baseline": base, "pass": ok}, f, indent=1)
    print("HARNESS SELF-TEST:", "PASS" if ok else "FAIL — harness verdicts are not trustworthy")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--inherited", action="store_true", help="MU mutants + the 288 inherited")
    ap.add_argument("--inherited-only", action="store_true")
    ap.add_argument("--mu-only", action="store_true", help="(default) MU mutants only")
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--evidence", default=None)
    ap.add_argument("--resume", default=None, help="JSONL of per-mutant verdicts; skips done mutants")
    ap.add_argument("--prefix", default=None, help="only mutants whose name starts with this")
    ap.add_argument("--list", action="store_true", help="print the selected mutants and exit without running")
    ap.add_argument("--changed-since", default=None,
                    help="delta campaign: only mutants whose target file differs between this SHA and HEAD")
    a = ap.parse_args(argv)
    if a.self_test:
        return 0 if self_test(timeout=a.timeout, evidence_path=a.evidence) else 3
    mutants = [] if a.inherited_only else [m for name in sorted(globals()) if name.endswith('_MUTATIONS') and isinstance(globals()[name], list) and name not in ('SELF_TEST_MUTATIONS',) for m in globals()[name]]
    if a.inherited or a.inherited_only:
        mutants += load_inherited()
    if a.prefix:
        mutants = [m for m in mutants if m[0].startswith(a.prefix)]
    changed = None
    if a.changed_since:
        changed = sorted(set(subprocess.check_output(
            ["git", "-C", REPO, "diff", "--name-only", a.changed_since, "HEAD"], text=True).split()))
        mutants = [m for m in mutants if m[1] in changed]
        print("DELTA since %s: %d changed files, %d mutants selected" % (a.changed_since[:12], len(changed), len(mutants)))
    if a.sample:
        random.seed(a.seed)
        mutants = random.sample(mutants, min(a.sample, len(mutants)))
    if a.list:
        for m in mutants:
            print("%-48s %-34s %s" % (m[0], m[1], m[4]))
        print("%d mutants selected" % len(mutants))
        return 0
    ev = campaign(mutants, a.timeout, a.evidence, resume_path=a.resume)
    if changed is not None and a.evidence and os.path.exists(a.evidence):
        with open(a.evidence, "r", encoding="utf-8") as f:
            _e = json.load(f)
        _e["delta"] = {"changed_since": a.changed_since, "changed_files": changed}
        with open(a.evidence, "w", encoding="utf-8") as f:
            json.dump(_e, f, indent=1, sort_keys=True)
    if ev.get("refused"):
        print("MUTATION CAMPAIGN: REFUSED (%s)" % ev["refused"])
        return 4
    ok, why = evaluate_campaign(ev)
    if not ok:
        print("MUTATION CAMPAIGN: FAIL (%s)" % why)
        return 1
    print("MUTATION CAMPAIGN: PASS (%d/%d KILLED%s)" % (ev["summary"]["KILLED"], ev["total"] - ev["summary"].get("CONTROL_SURVIVED", 0),
                                                       "; %d/%d controls survived" % (ev["summary"]["CONTROL_SURVIVED"], ev["summary"]["CONTROL_SURVIVED"] + ev["summary"]["CONTROL_KILLED"]) if ev["summary"].get("CONTROL_SURVIVED", 0) + ev["summary"].get("CONTROL_KILLED", 0) else ""))
    return 0




# FINAL CLOSURE rows 3/5/7/16 — direct owning properties of the epistemic core and the one-irony-predicate repair.
FINAL_CLOSURE_01_EPISTEMIC_MUTATIONS = [
    ('fc2_chronology_ignored', 'mind_universe/knowledge.py',
     '                       and a["branch"] == branch and a["at"] <= at), key=lambda a: (a["at"], a["recorded_at"]))',
     '                       and a["branch"] == branch), key=lambda a: (a["at"], a["recorded_at"]))',
     'KNOWLEDGE_BEFORE_ACQUISITION[test_character_does_not_know_before_acquiring]'),
    ('fc2_false_belief_never_computed', 'mind_universe/knowledge.py',
     '        if state in ("KNOWS", "BELIEVES") and wt["status"] == "KNOWN" and not wt["agrees"]:',
     '        if False:',
     'BELIEF_REPORTED_AS_TRUTH[test_belief_differs_from_truth_as_false_belief]'),
    ('fc2_keeps_knowing_what_the_world_dropped', 'mind_universe/knowledge.py',
     '        elif state == "KNOWS" and wt["status"] != "KNOWN":',
     '        elif False:',
     'KNOWS_WHAT_THE_WORLD_NO_LONGER_HOLDS[test_cannot_keep_knowing_what_the_world_no_longer_holds]'),
    ('fc2_audience_chronology_ignored', 'mind_universe/knowledge.py',
     '                if self._pkey(a["proposition"]) == key and a["branch"] == branch and a["at"] <= at]',
     '                if self._pkey(a["proposition"]) == key and a["branch"] == branch]',
     'AUDIENCE_KNOWS_THE_FUTURE[test_audience_knowledge_respects_chronology]'),
    ('fc2_irony_ignores_contradiction', 'mind_universe/knowledge.py',
     '        if world.get("status") == "KNOWN" and not world.get("agrees"):',
     '        if False:',
     'MISDIRECTION_CALLED_IRONY[test_a_misdirected_audience_is_not_ahead_of_anyone]'),
    ('fc2_irony_ignores_establishment', 'mind_universe/knowledge.py',
     '        if world.get("status") != "KNOWN" or audience_state != "KNOWS":',
     '        if False:',
     'IRONY_WITHOUT_ESTABLISHED_DOMAINS[test_no_irony_claimed_when_domains_not_established]'),
    ('fc2_scene_irony_bypasses_the_predicate', 'mind_universe/film_mind.py',
     '        established, why_not = self.knowledge.irony_basis(world, aud)   # FINAL CLOSURE: one predicate for every irony path',
     '        established, why_not = world["status"] == "KNOWN" and aud == "KNOWS", None',
     'SCENE_IRONY_DISAGREES_WITH_ENGINE[test_scene_irony_is_withheld_for_a_contradicted_proposition]'),
    ('fc2_lead_verdict_forced_true', 'mind_universe/cross_checks.py',
     '                row["irony_established"], row["irony_reason"] = self.knowledge.irony_basis(world, "KNOWS")',
     '                row["irony_established"], row["irony_reason"] = True, None',
     'LEAD_VERDICT_DISAGREES_WITH_ENGINE[test_audience_lead_rows_carry_the_same_irony_verdict_as_the_engine]'),
    ('fc2_unestablished_lead_shown_as_irony', 'mind_workstation/queries.py',
     '                if row.get("irony_established"):',
     '                if True:',
     'WITHHELD_IRONY_INVISIBLE[test_a_contradicted_audience_belief_is_withheld_from_irony_with_its_reason]'),
    ('fc2_canon_after_fork_inherited', 'mind_universe/universe.py',
     '        return fact["recorded_at"] <= b["created_at"] and fact["item_id"] not in b.get("shadowed", [])',
     '        return fact["item_id"] not in b.get("shadowed", [])',
     'BRANCH_INHERITS_LATER_CANON[test_canon_updates_after_fork_are_not_inherited]'),
    ('fc2_branch_facts_leak_into_canon', 'mind_universe/universe.py',
     '            if f["branch"] != branch and not (branch != MAIN and f["branch"] == MAIN',
     '            if False and f["branch"] != branch and not (branch != MAIN and f["branch"] == MAIN',
     'COUNTERFACTUAL_LEAKS_INTO_CANON[test_branch_activity_leaves_canon_byte_identical]'),
    ('fc2_CONTROL_comment_only', 'mind_universe/knowledge.py',
     '    # -- audience & system ledgers (separate, never merged) --------------------',
     '    # -- audience & system ledgers (separate, never merged) -------------------- (control)',
     'CONTROL_MUST_SURVIVE[]'),
]



# FINAL CLOSURE row 24 / §017-§018 — run integrity and temp-dir containment (test infrastructure only).
FINAL_CLOSURE_01_RUN_INTEGRITY_MUTATIONS = [
    ('fc3_exit_zero_trusted', 'scripts/battery.sh',
     'if [ "$rc" -eq 0 ]; then',
     'if false; then',
     'EXIT_ZERO_CALLED_COMPLETE[test_an_exit_zero_runner_death_is_invalid_not_green]'),
    ('fc3_battery_tmp_not_contained', 'scripts/battery.sh',
     'TMPDIR="$MU_BATTERY_TMP" TMP="$MU_BATTERY_TMP" TEMP="$MU_BATTERY_TMP" python3',
     'python3',
     'BATTERY_LEAKS_INTO_SHARED_TMP[test_a_healthy_run_is_green_and_leaves_nothing_behind]'),
    ('fc3_harness_scratch_not_used', 'scripts/mu_mutation.py',
     '    for k in ("TMPDIR", "TMP", "TEMP"):\n        env[k] = scratch',
     '    for k in ():\n        env[k] = scratch',
     'HARNESS_RUN_LEAKS[test_every_temp_dir_a_run_leaks_is_reclaimed]'),
    ('fc3_harness_scratch_not_reclaimed', 'scripts/mu_mutation.py',
     '        shutil.rmtree(scratch, ignore_errors=True)\n    out["scratch_reclaimed"] = reclaimed',
     '        pass\n    out["scratch_reclaimed"] = reclaimed',
     'HARNESS_SCRATCH_SURVIVES[test_every_temp_dir_a_run_leaks_is_reclaimed]'),
    ('fc3_CONTROL_comment_only', 'scripts/battery.sh',
     '# FINAL CLOSURE §017/§018: every run gets its own TMPDIR, reclaimed on exit',
     '# FINAL CLOSURE §017/§018 (control): every run gets its own TMPDIR, reclaimed on exit',
     'CONTROL_MUST_SURVIVE[]'),
]



# FINAL CLOSURE row 22 — decision authority: founder actor AND founder statement type.
FINAL_CLOSURE_01_DECISION_AUTHORITY_MUTATIONS = [
    ('fc4_actor_only_authority', 'mind_universe/production_mind.py',
     '        authorised = any(s.get("type") in self.FOUNDER_DECISION_STATEMENT_TYPES for s in matched)',
     '        authorised = bool(matched)',
     'MODEL_OUTPUT_DECIDES[test_non_founder_statement_types_never_decide_even_filed_by_the_founder]'),
    ('fc4_capability_result_decides', 'mind_universe/production_mind.py',
     '                                                  "EBRAHIM_REJECTION", "EBRAHIM_REVOCATION"})',
     '                                                  "EBRAHIM_REJECTION", "EBRAHIM_REVOCATION", "CAPABILITY_RESULT"})',
     'DECISION_TYPES_DRIFT_FROM_CANON[test_the_decision_types_are_canons_founder_types]'),
    ('fc4_decided_type_not_recorded', 'mind_universe/production_mind.py',
     'd["decided_by"] = founder_statement_id; d["decided_by_type"] = decided_type; d["truth"] = "OBSERVATION"',
     'd["decided_by"] = founder_statement_id; d["truth"] = "OBSERVATION"',
     'DECISION_OUTCOME_TYPE_HIDDEN[test_every_founder_type_decides_as_canon_did_and_the_type_is_recorded]'),
    ('fc4_CONTROL_comment_only', 'mind_universe/production_mind.py',
     '    # should carry decision authority is surfaced as an open Founder question, not decided here.',
     '    # should carry decision authority is surfaced as an open Founder question, not decided here. (control)',
     'CONTROL_MUST_SURVIVE[]'),
]



# FINAL CLOSURE row 15 — hostile-input sweep: guards the sweep found already correct, now owned by direct checks.
FINAL_CLOSURE_01_HOSTILE_MUTATIONS = [
    ('fc5_cross_project_id_not_404', 'mind_workstation/app.py',
     "        except (FilmMindError, UnknownEntity):   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason\n            abort(404)\n        profile = q.character_profile(P, character_id)",
     "        except FilmMindError:   # MIND-NEXT-02: 'not found' only for a missing scene/entity; a corrupt store refuses with its own reason\n            abort(404)\n        profile = q.character_profile(P, character_id)",
     'FOREIGN_ID_NOT_REFUSED_AS_ABSENT[test_another_projects_entity_id_resolves_to_nothing_here]'),
    ('fc5_identical_draft_accepted', 'mind_workstation/app.py',
     '        if report.get("already_ingested"):',
     '        if False:',
     'REPLAYED_DRAFT_ACCEPTED[test_identical_bytes_reimported_create_no_duplicate_cast]'),
    ('fc5_CONTROL_comment_only', 'mind_workstation/app.py',
     "        except Exception as e:    # the ingestor's own refusal, shown truthfully",
     "        except Exception as e:    # the ingestor's own refusal, shown truthfully (control)",
     'CONTROL_MUST_SURVIVE[]'),
]
# Template target: not a Python module, so the harness cannot mark it reachable (NOT_APPLIED) — verified directly.
FINAL_CLOSURE_01_TEMPLATE_MUTATIONS = [
    ('fc5t_dialogue_rendered_raw', 'mind_workstation/templates/scene_desk.html',
     '<br>{{ l.text }}</p>',
     '<br>{{ l.text|safe }}</p>',
     'SCREENPLAY_MARKUP_RENDERED[test_no_raw_markup_from_the_screenplay_reaches_any_page]'),
]



# FINAL CLOSURE row 17 — one authority for source currency (the MetaMind register), used by carry-forward.
FINAL_CLOSURE_01_INVALIDATION_MUTATIONS = [
    ('fc6_currency_inferred_from_dialogue', 'mind_universe/draft_carry.py',
     '    registered = P.meta1._load("sources").get(sources.pop())\n    if registered is not None:\n        return registered',
     '    registered = None\n    _v = sorted(((l["recorded_at"], (l.get("provenance") or {}).get("source_version")) for l in P.character._load("dialogue").values()\n                 if (l.get("provenance") or {}).get("source_type") == "SCREENPLAY" and (l.get("provenance") or {}).get("source_version")))\n    if _v:\n        return _v[-1][1]',
     'CHANGED_SCENE_CARRIED_AS_UNCHANGED[test_a_draft_that_removes_all_dialogue_is_not_called_unchanged]'),
    ('fc6_CONTROL_comment_only', 'mind_universe/draft_carry.py',
     '    # the register records MOVES (advance_source runs on supersession); before the first move the only version is the',
     '    # the register records MOVES (advance_source runs on supersession); before the first move the only version is the (control)',
     'CONTROL_MUST_SURVIVE[]'),
]



# FINAL CLOSURE — the demo path records its ingest observations (found by looking at the beauty render).
FINAL_CLOSURE_01_DEMO_MUTATIONS = [
    ('fc8_demo_observations_discarded', 'mind_workstation/demo.py',
     '    registry.record_ingest_observations(rec["project_id"], _ingest_observations(report))',
     '    pass',
     'DEMO_TOLD_A_FALSE_REASON[test_the_demo_project_has_its_ingest_observations_and_no_false_reason]'),
    ('fc8_CONTROL_comment_only', 'mind_workstation/demo.py',
     '    # reason. Record them exactly as the import routes do, through the same helper (lazy import: app imports this module).',
     '    # reason. Record them exactly as the import routes do, through the same helper (lazy import: app imports this module). (control)',
     'CONTROL_MUST_SURVIVE[]'),
]



# FINAL CLOSURE closing census — natural-language answers never report an unreadable store as an absent scene.
FINAL_CLOSURE_01_NL_MUTATIONS = [
    ('fc9_nl_absence_swallows_any_failure', 'mind_language/nl.py',
     '        except FilmMindError:   # FINAL CLOSURE closing census: \'there is no scene X\' is the answer for a MISSING scene\n            return _fail(question, provider, "There is no scene %s in this project." % scene)\n        # anything else (an unreadable store, for instance) is not absence and must not be answered as absence\n        res = Q.who_knows_what(P, scene)',
     '        except Exception:\n            return _fail(question, provider, "There is no scene %s in this project." % scene)\n        res = Q.who_knows_what(P, scene)',
     'UNREADABLE_ANSWERED_AS_ABSENT[test_an_unreadable_store_is_not_answered_as_a_missing_scene]'),
    ('fc9_CONTROL_comment_only', 'mind_language/nl.py',
     '        # anything else (an unreadable store, for instance) is not absence and must not be answered as absence\n        res = Q.who_knows_what(P, scene)',
     '        # anything else (an unreadable store, for instance) is not absence and must not be answered as absence (control)\n        res = Q.who_knows_what(P, scene)',
     'CONTROL_MUST_SURVIVE[]'),
]



# FINAL CLOSURE closing census — a lookup failure is never answered as absence (Founder-confirmed closure-blocking).
FINAL_CLOSURE_01_ABSENCE_MUTATIONS = [
    ('fc9_nl_who_knows_at_scene_failure_laundered_as_absence', 'mind_language/nl.py',
     'if intent == "who_knows_at_scene":\n        scene = params.get("scene", "")\n        try:\n            P.film.scene(scene)\n        except FilmMindError:   # FINAL CLOSURE closing census: \'there is no scene X\' is the answer for a MISSING scene\n            return _fail(question, provider, "There is no scene %s in this project." % scene)',
     'if intent == "who_knows_at_scene":\n        scene = params.get("scene", "")\n        try:\n            P.film.scene(scene)\n        except Exception:   # FINAL CLOSURE closing census: \'there is no scene X\' is the answer for a MISSING scene\n            return _fail(question, provider, "There is no scene %s in this project." % scene)',
     'STORE_FAILURE_ANSWERED_AS_ABSENCE[test_a_corrupt_scene_store_is_not_answered_as_a_missing_scene]'),
    ('fc9_nl_scene_impact_failure_laundered_as_absence', 'mind_language/nl.py',
     'if intent == "scene_impact":\n        scene = params.get("scene", "")\n        try:\n            P.film.scene(scene)\n        except FilmMindError:   # FINAL CLOSURE closing census: \'there is no scene X\' is the answer for a MISSING scene\n            return _fail(question, provider, "There is no scene %s in this project." % scene)',
     'if intent == "scene_impact":\n        scene = params.get("scene", "")\n        try:\n            P.film.scene(scene)\n        except Exception:   # FINAL CLOSURE closing census: \'there is no scene X\' is the answer for a MISSING scene\n            return _fail(question, provider, "There is no scene %s in this project." % scene)',
     'STORE_FAILURE_ANSWERED_AS_ABSENCE[test_a_corrupt_scene_store_is_not_answered_as_a_missing_scene]'),
    ('fc9_CONTROL_comment_only', 'mind_language/nl.py',
     '        # anything else (an unreadable store, for instance) is not absence and must not be answered as absence\n        res = Q.who_knows_what(P, scene)',
     '        # anything else (an unreadable store, for instance) is not absence and must not be answered as absence (control)\n        res = Q.who_knows_what(P, scene)',
     'CONTROL_MUST_SURVIVE[]'),
]


# MIND-ULTRA-01 / S1 — journaled record persistence (mind_universe/journal.py). Each fault names the test that must catch it.
MIND_ULTRA_01_MUTATIONS = [
    ('ultra1_record_not_fsynced', 'mind_universe/journal.py',
     '        os.fsync(fd)                                       # DURABLE before put() returns',
     '        pass',
     'RECORD_NOT_DURABLE[test_a_record_is_fsynced_before_put_returns_and_a_new_journal_is_fsynced_into_its_directory]'),
    ('ultra1_new_journal_not_fsynced_into_directory', 'mind_universe/journal.py',
     '        os.close(fd)\n    _fsync_dir(jp)\n    st.j_usable, st.j_stale',
     '        os.close(fd)\n    pass\n    st.j_usable, st.j_stale',
     'JOURNAL_CREATION_NOT_DURABLE[test_a_record_is_fsynced_before_put_returns_and_a_new_journal_is_fsynced_into_its_directory]'),
    ('ultra1_cache_not_updated_on_put', 'mind_universe/journal.py',
     '        st.doc[key] = stored',
     '        pass',
     'RECORD_READ_STALE[test_a_journaled_document_always_reads_as_the_plain_document_it_stands_for]'),
    ('ultra1_compaction_leaves_the_journal', 'mind_universe/journal.py',
     '        if os.path.exists(jp):\n            os.remove(jp)\n            _fsync_dir(jp)',
     '        if False:\n            os.remove(jp)\n            _fsync_dir(jp)',
     'JOURNAL_LEFT_AT_REST[test_a_journaled_document_always_reads_as_the_plain_document_it_stands_for]'),
    ('ultra1_torn_tail_not_truncated', 'mind_universe/journal.py',
     '                os.ftruncate(fd, st.j_cut)',
     '                pass',
     'TORN_TAIL_CORRUPTS_NEXT_WRITE[test_a_torn_append_is_never_applied_and_the_next_writer_repairs_it]'),
    ('ultra1_unterminated_tail_not_recognised_as_torn', 'mind_universe/journal.py',
     '        if nl < 0:\n            r.torn = True                                  # an append that never completed: not acknowledged, not applied\n            break',
     '        if nl < 0:\n            nl = len(data)',
     'TORN_APPEND_NOT_TOLERATED[test_a_torn_append_is_never_applied_and_the_next_writer_repairs_it]'),
    ('ultra1_record_checksum_not_verified', 'mind_universe/journal.py',
     '            if obj.get("c") != _crc(obj["n"], "k", obj["k"], obj["v"]):',
     '            if False:',
     'DAMAGED_RECORD_ACCEPTED[test_a_damaged_reordered_or_foreign_journal_fails_closed]'),
    ('ultra1_sequence_not_verified', 'mind_universe/journal.py',
     '        if not isinstance(obj, dict) or obj.get("n") != r.seq + 1:',
     '        if not isinstance(obj, dict):',
     'MISSING_RECORD_ACCEPTED[test_a_damaged_reordered_or_foreign_journal_fails_closed]'),
    ('ultra1_journal_for_another_document_accepted', 'mind_universe/journal.py',
     '            if rp.base != st.snap_hash:',
     '            if False:',
     'FOREIGN_JOURNAL_REPLAYED[test_a_damaged_reordered_or_foreign_journal_fails_closed]'),
    ('ultra1_records_after_marker_accepted', 'mind_universe/journal.py',
     '        if r.marker is not None:\n            raise JournalCorrupt(',
     '        if False:\n            raise JournalCorrupt(',
     'RECORD_AFTER_MARKER_ACCEPTED[test_a_damaged_reordered_or_foreign_journal_fails_closed]'),
    ('ultra1_replacement_not_announced', 'mind_universe/journal.py',
     '        _append(path, st, marker_line(st.seq + 1, _sha(new_bytes)))',
     '        pass',
     'REPLACEMENT_NOT_CRASH_SAFE[test_every_crash_point_of_a_whole_document_write_resolves_to_exactly_old_or_exactly_new]'),
    ('ultra1_superseded_journal_replayed', 'mind_universe/journal.py',
     '        if rp.marker is not None and rp.marker == st.snap_hash:',
     '        if False:',
     'OLD_JOURNAL_REPLAYED_OVER_NEW_DOCUMENT[test_every_crash_point_of_a_whole_document_write_resolves_to_exactly_old_or_exactly_new]'),
    ('ultra1_replaced_document_not_noticed', 'mind_universe/journal.py',
     '    if s != st.snap_stamp:\n        return False',
     '    if False:\n        return False',
     'CACHE_STALE_AFTER_REPLACEMENT[test_record_reads_notice_every_change_made_behind_the_cache]'),
    ('ultra1_stat_match_trusted_inside_granularity_window', 'mind_universe/journal.py',
     '    if s is not None and s[2] + RACY_NS >= st.verified_ns:     # too fresh for a stat match to prove anything: check content',
     '    if False:',
     'RACY_STAT_TRUSTED[test_record_reads_notice_every_change_made_behind_the_cache]'),
    ('ultra1_foreign_append_not_noticed', 'mind_universe/journal.py',
     '    return st.j_stamp is not None and st.j_clean and (j[0], j[1]) == (st.j_stamp[0], st.j_stamp[1])',
     '    return True',
     'CACHE_STALE_AFTER_APPEND[test_record_reads_notice_every_change_made_behind_the_cache]'),
    ('ultra1_record_handed_out_shared', 'mind_universe/ownership.py',
     '        return copy.deepcopy(doc[key])',
     '        return doc[key]',
     'CALLER_CAN_CORRUPT_CACHE[test_a_record_is_handed_out_as_a_private_copy]'),
    ('ultra1_bulk_exit_leaves_journals', 'mind_universe/ownership.py',
     '            if jr.bulk_exit(self._real_base) == 0:',
     '            if jr.bulk_exit(self._real_base) == -1:',
     'JOURNALS_LEFT_AFTER_BULK[test_a_bulk_ingest_leaves_plain_documents_and_the_same_result_as_the_per_record_path]'),
    ('ultra1_dialogue_rewrites_the_document', 'mind_universe/character_mind.py',
     '        if self.store.bulk_active():\n            self.store.put_record(self.FILES["dialogue"], lid, rec)',
     '        if False:\n            self.store.put_record(self.FILES["dialogue"], lid, rec)',
     'QUADRATIC_INGEST[test_ingest_cost_grows_with_the_screenplay_and_not_with_its_square]'),
    ('ultra1_ingest_is_not_a_bulk_session', 'mind_universe/platform.py',
     '        with self.film.store.bulk(), self.universe.store.bulk():',
     '        if True:',
     'QUADRATIC_INGEST[test_ingest_cost_grows_with_the_screenplay_and_not_with_its_square]'),
    ('ultra1_index_not_maintained_on_put', 'mind_universe/journal.py',
     '            _count(counts, _ikey(fn, stored), +1)',
     '            pass',
     'DUPLICATE_SCREEN_ORDER_ACCEPTED[test_scene_rules_are_unchanged_inside_a_bulk_session]'),
    ('ultra1_index_ignores_existing_scenes', 'mind_universe/journal.py',
     '            for rec in st.doc.values():\n                _count(counts, _ikey(keyfn, rec), +1)',
     '            for rec in ():\n                _count(counts, _ikey(keyfn, rec), +1)',
     'DUPLICATE_SCREEN_ORDER_ACCEPTED[test_scene_rules_are_unchanged_inside_a_bulk_session]'),
    ('ultra1_retired_scene_holds_its_order', 'mind_universe/film_mind.py',
     '    if sc.get("retired") or not isinstance(sc.get("branch"), str)',
     '    if not isinstance(sc.get("branch"), str)',
     'RETIRED_SCENE_BLOCKS_ORDER[test_scene_rules_are_unchanged_inside_a_bulk_session]'),
    ('ultra1_retired_scene_returned_as_live', 'mind_universe/film_mind.py',
     '            if s.get("retired"):\n                raise FilmMindError("scene %s is RETIRED (superseded draft); derived records that cite it are stale" % scene_ref)\n            return s',
     '            if False:\n                raise FilmMindError("scene %s is RETIRED (superseded draft); derived records that cite it are stale" % scene_ref)\n            return s',
     'RETIRED_SCENE_SERVED[test_scene_rules_are_unchanged_inside_a_bulk_session]'),
    ('ultra1_journal_listed_as_a_document', 'mind_universe/ownership.py',
     '        return [n for n in names if not n.endswith(jr.JOURNAL_SUFFIX)]     # MIND-ULTRA-01: a journal is part of its document, not a document',
     '        return names',
     'JOURNAL_LISTED_AS_DOCUMENT[test_a_journal_is_part_of_its_document_not_a_document_and_not_an_orphan]'),
    ('ultra1_non_string_key_accepted', 'mind_universe/journal.py',
     '    if not isinstance(key, str):\n        raise TypeError(',
     '    if False:\n        raise TypeError(',
     'BAD_RECORD_KEY_WRITTEN[test_bad_data_changes_nothing]'),
    ('ultra1_journal_not_held_to_the_namespace', 'mind_universe/ownership.py',
     '        self._target(name + jr.JOURNAL_SUFFIX)              # the journal is held to the same namespace boundary',
     '        pass',
     'JOURNAL_ESCAPES_NAMESPACE[test_a_journal_cannot_lead_outside_its_namespace]'),
    ('ultra1_read_follows_a_journal_out_of_the_namespace', 'mind_universe/ownership.py',
     '            self._target(name + jr.JOURNAL_SUFFIX)          # ...and the journal is held to the same namespace boundary',
     '            pass',
     'JOURNAL_ESCAPES_NAMESPACE[test_a_journal_cannot_lead_outside_its_namespace]'),
    ('ultra1_write_follows_a_journal_out_of_the_namespace', 'mind_universe/ownership.py',
     '        if journaled:\n            self._target(name + jr.JOURNAL_SUFFIX)',
     '        if journaled:\n            pass',
     'JOURNAL_ESCAPES_NAMESPACE[test_a_journal_cannot_lead_outside_its_namespace]'),
    ('ultra1_CONTROL_comment_only', 'mind_universe/journal.py',
     '            _STATES.pop(path, None)                        # outcome unknown: the next access re-reads the files',
     '            _STATES.pop(path, None)                        # outcome unknown: the next access re-reads the files (control)',
     'CONTROL_MUST_SURVIVE[]'),
]


if __name__ == "__main__":
    sys.exit(main())
