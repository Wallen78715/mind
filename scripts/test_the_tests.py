#!/usr/bin/env python3
"""TEST THE TESTS (mutation harness).

For each deliberate sabotage of a core defense, copy the repo to a temp
dir, apply the mutation, run the full battery there, and REQUIRE the
battery to FAIL. A surviving mutant means the tests are lying.
Production code is never modified — only disposable copies.
"""
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MUTATIONS = [
    ("authority_founder_only_disabled", "captain_mind/authority.py",
     "if stype in FOUNDER_ONLY and actor is not Actor.EBRAHIM:",
     "if False:"),
    ("audit_chain_verification_disabled", "captain_mind/audit.py",
     "if _entry_hash(body) != entry.get(\"hash\"):",
     "if False:"),
    ("capability_gate_disabled", "captain_mind/capability.py",
     "if st not in EXECUTABLE_STATES:",
     "if False:"),
    ("hz_boundary_silent_pass", "captain_mind/hz_boundary.py",
     "raise HZBoundaryViolation(",
     "return None and ("),
    ("replay_check_disabled", "captain_mind/contract.py",
     "if command[\"command_id\"] in self._nonces:",
     "if False:"),
    ("identity_fingerprint_constant", "captain_mind/identity.py",
     "return hashlib.sha256(blob).hexdigest()",
     "return 'constant'"),
    ("privilege_check_disabled", "captain_mind/contract.py",
     "if actor is not Actor.EBRAHIM:",
     "if False:"),
    ("stale_check_disabled", "captain_mind/contract.py",
     "if age > MAX_COMMAND_AGE_SECONDS:",
     "if False:"),
    ("memory_scope_enforcement_disabled", "captain_mind/memory.py",
     'scoped = [m for m in cands if m["scope"] == scope]',
     "scoped = list(cands)"),
    ("memory_forget_filter_disabled", "captain_mind/memory.py",
     'if rec["status"] == STATUS_TOMBSTONED:',
     "if False:"),
    ("memory_supersession_filter_disabled", "captain_mind/memory.py",
     'if rec["status"] == STATUS_SUPERSEDED:',
     "if False:"),
    ("memory_captain_isolation_disabled", "captain_mind/memory.py",
     'if rec.get("captain_id") != self.identity.captain_id:',
     "if False:"),
    ("memory_integrity_hash_disabled", "captain_mind/memory.py",
     'if _record_hash(body) != rec.get("record_hash"):',
     "if False:"),
    ("memory_timestamp_validation_disabled", "captain_mind/memory.py",
     "    return (isinstance(value, (int, float)) and not isinstance(value, bool)\n            and 0 < value <= time.time() + MAX_TS_SKEW)",
     "    return True"),
    ("preference_becomes_approval", "captain_mind/authority.py",
     "if t == StatementType.EBRAHIM_APPROVAL.value:",
     "if t in (StatementType.EBRAHIM_APPROVAL.value, StatementType.EBRAHIM_PREFERENCE.value):"),
    ("correction_silently_retypes_to_fact", "captain_mind/memory.py",
     'new_type = old["memory_type"]',
     'new_type = MemoryType.FACT.value'),
    ("fact_promotion_gate_disabled", "captain_mind/memory.py",
     'if actor != "EBRAHIM":\n            self.audit.append({"event": "MEMORY_AUTHORITY_BLOCKED",\n                               "operation": "promote_to_fact",',
     'if False:\n            self.audit.append({"event": "MEMORY_AUTHORITY_BLOCKED",\n                               "operation": "promote_to_fact",'),
    ("creator_confirmation_gate_disabled", "captain_mind/creator.py",
     'if actor != "EBRAHIM":\n            self.audit.append({"event": "CREATOR_AUTHORITY_BLOCKED",\n                               "operation": "confirm_rule",',
     'if False:\n            self.audit.append({"event": "CREATOR_AUTHORITY_BLOCKED",\n                               "operation": "confirm_rule",'),
    ("creator_registry_hash_disabled", "captain_mind/creator.py",
     'if _record_hash(body) != e.get("record_hash"):',
     "if False:"),
    ("creator_rejection_scope_disabled", "captain_mind/creator.py",
     'and (e["scope"] == scope or e["scope"] == "GLOBAL")):',
     "and True):"),
    ("creator_canon_wall_disabled", "captain_mind/creator.py",
     "if any(term in low for term in PROTECTED_TERMS):",
     "if False:"),
    ("creator_class_rank_disabled", "captain_mind/creator.py",
     'pool.sort(key=lambda e: (CLASS_RANK[e["class"]], e["created_at"],',
     'pool.sort(key=lambda e: (0, e["created_at"],'),
    ("exec_approval_check_disabled", "captain_mind/executive.py",
     'if state != "APPROVED":',
     "if False:"),
    ("exec_dependency_check_disabled", "captain_mind/executive.py",
     'if dep["status"] != TASK_DONE:',
     "if False:"),
    ("exec_duplicate_guard_disabled", "captain_mind/executive.py",
     "if task_id in self._executed:",
     "if False:"),
    ("exec_plan_status_check_disabled", "captain_mind/executive.py",
     'if plan["status"] != PLAN_ACTIVE:',
     "if False:"),
    ("exec_plan_hash_check_disabled", "captain_mind/executive.py",
     'if _record_hash(body) != plan.get("record_hash"):',
     "if False:"),
    ("model_forbidden_use_disabled", "captain_mind/models.py",
     'elif task_use in m["forbidden_uses"]:',
     "elif False:"),
    ("model_benchmark_hash_disabled", "captain_mind/models.py",
     'if _record_hash(body) != rec.get("record_hash"):',
     "if False:"),
    ("model_material_gate_disabled", "captain_mind/models.py",
     "if material and not self.k.authority.is_approved(subject):",
     "if False:"),
    ("model_cost_constraint_disabled", "captain_mind/models.py",
     'elif max_cost is not None and (m["cost_per_call"] is None or',
     "elif False and (True or"),
    ("model_router_status_gate_disabled", "captain_mind/models.py",
     "if CapabilityState(m[\"status\"]) not in EXECUTABLE_STATES:",
     "if False:"),
    ("skill_authority_ceiling_disabled", "captain_mind/skills.py",
     'if rec["authority_required"] == "EBRAHIM" and actor != "EBRAHIM":',
     "if False:"),
    ("skill_revoked_status_check_disabled", "captain_mind/skills.py",
     'if rec["status"] != "ACTIVE":',
     "if False:"),
    ("skill_capability_gate_disabled", "captain_mind/skills.py",
     "if CapabilityState(truth[\"state\"]) not in EXECUTABLE_STATES:",
     "if False:"),
    ("skill_recursion_guard_disabled", "captain_mind/skills.py",
     "if _depth > MAX_INVOCATION_DEPTH:",
     "if False:"),
    ("skill_material_activation_gate_disabled", "captain_mind/skills.py",
     "if material and not self.k.authority.is_approved(subject):",
     "if False:"),
    ("skill_replay_guard_disabled", "captain_mind/skills.py",
     "if invocation_id in self._invocations:",
     "if False:"),
    ("selfeval_self_approval_gate_disabled", "captain_mind/evaluation.py",
     "if not self.k.authority.is_approved(subject):",
     "if False:"),
    ("selfeval_evidence_hash_disabled", "captain_mind/evaluation.py",
     'if _record_hash(body) != rec.get("record_hash"):',
     "if False:"),
    ("selfeval_coverage_disabled", "captain_mind/evaluation.py",
     "missing = sorted(executed - evaluated)",
     "missing = []"),
    ("selfeval_lesson_canon_wall_disabled", "captain_mind/evaluation.py",
     "if any(term in low for term in PROTECTED_LESSON_TERMS):",
     "if False:"),
    ("selfeval_outcome_enum_disabled", "captain_mind/evaluation.py",
     "if outcome not in OUTCOMES or founder_outcome not in OUTCOMES:",
     "if False:"),
    ("memory_supporting_active_check_disabled", "captain_mind/memory.py",
     'if self._records[sid]["status"] != STATUS_ACTIVE:',
     "if False:"),
    ("audit_resync_disabled", "captain_mind/audit.py",
     "if os.path.exists(self.path) and os.path.getsize(self.path) != self._size:",
     "if False:"),
    # ---- CM-02B: executive operating intelligence ----
    ("world_founder_derivation_guard_disabled", "captain_mind/world.py",
     'if source_type != "FOUNDER_STATEMENT" or \\',
     "if False or \\"),
    ("world_confidence_fact_guard_disabled", "captain_mind/world.py",
     'if claim_type in ("OBSERVED_FACT",) + FOUNDER_TYPES and \\',
     "if False and \\"),
    ("world_promotion_evidence_gate_disabled", "captain_mind/world.py",
     'if self.strength(cid) not in ("VERIFIED", "PROVEN",',
     'if None in ("VERIFIED", "PROVEN",'),
    ("world_contradiction_detection_disabled", "captain_mind/world.py",
     "if self._conflicts(c, new):",
     "if False:"),
    ("world_resolution_authority_rank_disabled", "captain_mind/world.py",
     'if self._AUTH_RANK[w["authority_class"]] < \\',
     "if False and \\"),
    ("world_revocation_authority_disabled", "captain_mind/world.py",
     "if not authority_statement_id:\n            raise WorldAuthorityError(\"revocation requires an authority \"",
     "if False:\n            raise WorldAuthorityError(\"revocation requires an authority \""),
    ("mission_transition_validation_disabled", "captain_mind/mission.py",
     "if new_state not in ALLOWED_TRANSITIONS[cur]:",
     "if False:"),
    ("mission_completion_founder_acceptance_disabled",
     "captain_mind/mission.py",
     'if self.k.authority.approval_state(subject) != "APPROVED":',
     "if False:"),
    ("mission_completion_readiness_consult_disabled",
     "captain_mind/mission.py",
     'if readiness.get("level") != "READY":',
     "if False:"),
    ("mission_proven_done_evidence_disabled", "captain_mind/mission.py",
     'if status == "PROVEN_DONE":',
     "if False:"),
    ("mission_cycle_detection_disabled", "captain_mind/mission.py",
     "if self._has_cycle(nid):",
     "if False:"),
    ("mission_decision_founder_gate_disabled", "captain_mind/mission.py",
     'if actor != "EBRAHIM" or not authority_statement_id:',
     "if False:"),
    ("mission_criterion_founder_gate_disabled", "captain_mind/mission.py",
     'if status == "FOUNDER_ACCEPTED_CRITERION" and \\',
     "if False and \\"),
    ("readiness_percentage_refusal_disabled",
     "captain_mind/executive_intel.py",
     'if r["level"] == "NOT_ASSESSED":\n            return {"percentage": None,',
     'if False:\n            return {"percentage": None,'),
    ("readiness_hard_blocker_cap_disabled",
     "captain_mind/executive_intel.py",
     "if hard:\n            level =",
     "if False:\n            level ="),
    ("founder_model_scope_leak_enabled", "captain_mind/executive_intel.py",
     'and scope in s.get("subject", "")',
     "and True"),
    ("founder_model_standing_pref_confirmation_disabled",
     "captain_mind/executive_intel.py",
     'if scope in self._d["standing_preferences"] and \\',
     "if False and \\"),
    ("lessons_falsifier_requirement_disabled",
     "captain_mind/executive_intel.py",
     "if not falsifier:",
     "if False:"),
]


def run_battery(path):
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                       cwd=path, capture_output=True, text=True, timeout=300)
    return r.returncode


def main():
    killed, survived = [], []
    for name, rel, old, new in MUTATIONS:
        with tempfile.TemporaryDirectory() as tmp:
            dst = os.path.join(tmp, "mutant")
            shutil.copytree(REPO, dst, ignore=shutil.ignore_patterns(
                ".git", "__pycache__", "var", "*.pyc"))
            target = os.path.join(dst, rel)
            with open(target, encoding="utf-8") as f:
                src = f.read()
            if old not in src:
                print(f"MUTATION ERROR: pattern not found for {name}")
                survived.append(name)
                continue
            with open(target, "w", encoding="utf-8") as f:
                f.write(src.replace(old, new, 1))
            rc = run_battery(dst)
            if rc != 0:
                print(f"KILLED   {name} (battery failed as required)")
                killed.append(name)
            else:
                print(f"SURVIVED {name} (battery stayed green — TESTS ARE WEAK)")
                survived.append(name)
    print(f"\nmutants killed: {len(killed)}/{len(MUTATIONS)}")
    if survived:
        print("SURVIVING MUTANTS:", ", ".join(survived))
        sys.exit(1)
    print("TEST-THE-TESTS: PASS")


if __name__ == "__main__":
    main()
