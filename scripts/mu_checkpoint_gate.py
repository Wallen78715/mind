#!/usr/bin/env python3
"""MU checkpoint gate — evidence must bind to ONE candidate.

    python3 scripts/mu_checkpoint_gate.py --candidate <sha> \
        --gate evidence/X-GATE.json --campaign evidence/X-CAMPAIGN.json \
        --self-test evidence/X-SELF-TEST.json [--tag <tagname>] [--json out.json]

Refuses (exit 3) when any of the following is false:
  * gate.identity.head == candidate; gate PASS; battery all runs OK with identical digests;
    wrong-tree controls all refused; refs/source unchanged; no other writer
  * campaign.head == candidate; baseline GREEN; summary[KILLED] == total > 0 and every
    other verdict == 0; restoration flags all true
  * self-test pass on a GREEN baseline
  * (if --self-audit) the Mind's self-audit PASSED on the candidate head
  * (if --tag) the tag resolves to the candidate

Nothing here proves the software; it proves the evidence is about the tree it claims.
"""
import argparse
import json
import os
import subprocess
import sys

VERDICTS = ("KILLED", "SURVIVED", "MALFORMED_MUTANT", "HARNESS_ERROR", "INFRA_ERROR", "TIMEOUT", "NOT_APPLIED")


def _load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _full_sha(repo, ref):
    try:
        return subprocess.check_output(["git", "-C", repo, "rev-parse", ref + "^{commit}"], text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except subprocess.CalledProcessError:
        return None


def _campaign_checks(name, campaign, cand, findings, bind):
    try:
        bind(name, campaign["head"])
        base = campaign.get("baseline") or {}
        if not base.get("green"):
            findings.append("%s baseline was not GREEN (or was skipped)" % name)
        s = campaign["summary"]
        total = campaign["total"]
        if total <= 0 or s.get("KILLED") != total:
            findings.append("%s KILLED=%s of total=%s" % (name, s.get("KILLED"), total))
        for v in VERDICTS:
            if v != "KILLED" and s.get(v, 0) != 0:
                findings.append("%s has %s %s verdicts" % (name, s.get(v), v))
        r = campaign.get("restoration") or {}
        if not r or not all(r.values()):
            findings.append("%s restoration incomplete: %s" % (name, r))
        if campaign.get("refused"):
            findings.append("%s was refused: %s" % (name, campaign["refused"]))
    except (KeyError, TypeError) as e:
        findings.append("%s evidence malformed: %s" % (name, e))


def check(candidate, gate, campaign, self_test, repo=None, tag=None, self_audit=None, base_campaign=None):
    findings = []
    cand = candidate.strip()
    if repo:
        full = _full_sha(repo, cand)
        if full is None:
            findings.append("candidate %s does not resolve in %s" % (cand, repo))
        else:
            cand = full

    def bind(name, head):
        if not head or not (head == cand or (len(cand) >= 7 and head.startswith(cand))):
            findings.append("%s evidence head %s does not bind to candidate %s" % (name, str(head)[:12], cand[:12]))

    # gate
    try:
        bind("gate", gate["identity"]["head"])
        if not gate.get("pass"):
            findings.append("gate did not PASS")
        b = gate["battery"]
        if not (b.get("all_ok") and b.get("digests_identical") and len(b.get("runs", [])) >= 3):
            findings.append("battery not green x3 with identical digests")
        if not gate["wrong_tree"].get("pass"):
            findings.append("wrong-tree controls not all refused")
        if not (gate["refs"].get("unchanged") and gate["source"].get("unchanged")):
            findings.append("protected refs or source worktree changed")
        if not gate["writers"].get("no_other_writer"):
            findings.append("another writer was present during the gate")
    except (KeyError, TypeError) as e:
        findings.append("gate evidence malformed: %s" % e)
    # campaign (full, or a DELTA chained to a full base campaign)
    _campaign_checks("campaign", campaign, cand, findings, bind)
    delta = campaign.get("delta") if isinstance(campaign, dict) else None
    if delta is not None:
        if base_campaign is None:
            findings.append("delta campaign supplied without --base-campaign evidence")
        else:
            base_head = str(base_campaign.get("head") or "")
            since = str(delta.get("changed_since") or "")
            if not since or not (base_head == since or base_head.startswith(since) or since.startswith(base_head)):
                findings.append("delta changed_since %s does not match base campaign head %s" % (since[:12], base_head[:12]))
            def _bind_base(name, head):
                if not head or not (head == base_head):
                    findings.append("%s head %s is not the base campaign head" % (name, str(head)[:12]))
            _campaign_checks("base campaign", base_campaign, base_head, findings, _bind_base)
            if repo and base_head and cand:
                try:
                    changed = set(subprocess.check_output(["git", "-C", repo, "diff", "--name-only", base_head, cand],
                                                          text=True, stderr=subprocess.DEVNULL).split())
                    product = {f for f in changed if f.startswith("mind_universe/") or f.startswith("captain_mind/")}
                    listed = set(delta.get("changed_files") or [])
                    if not product <= listed:
                        findings.append("delta changed-file list misses product files: %s" % sorted(product - listed))
                except subprocess.CalledProcessError:
                    findings.append("could not diff base %s..candidate %s" % (base_head[:12], cand[:12]))
    elif base_campaign is not None:
        findings.append("--base-campaign given but the campaign is not a delta")
    # self-test
    try:
        if not self_test.get("pass"):
            findings.append("harness self-test did not pass")
        if not (self_test.get("baseline") or {}).get("green"):
            findings.append("harness self-test baseline was not GREEN")
    except (TypeError, AttributeError) as e:
        findings.append("self-test evidence malformed: %s" % e)
    # self-audit (optional): the Mind's own audit of its records on the representative film
    if self_audit is not None:
        try:
            bind("self-audit", self_audit.get("head"))
            if not self_audit.get("pass"):
                findings.append("self-audit did not PASS: %s" % self_audit.get("checks"))
        except (TypeError, AttributeError) as e:
            findings.append("self-audit evidence malformed: %s" % e)
    # tag
    if tag and repo:
        t = _full_sha(repo, tag)
        if t != cand:
            findings.append("tag %s -> %s does not point at candidate %s" % (tag, str(t)[:12], cand[:12]))
    return {"candidate": cand, "pass": not findings, "findings": findings}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--gate", required=True)
    ap.add_argument("--campaign", required=True)
    ap.add_argument("--self-test", required=True)
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--tag", default=None)
    ap.add_argument("--self-audit", default=None, help="evidence JSON from scripts/mu_self_audit.py")
    ap.add_argument("--base-campaign", default=None, help="full campaign evidence the delta campaign chains to")
    ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    res = check(a.candidate, _load(a.gate), _load(a.campaign), _load(a.self_test), repo=a.repo, tag=a.tag,
                self_audit=_load(a.self_audit) if a.self_audit else None,
                base_campaign=_load(a.base_campaign) if a.base_campaign else None)
    res["evidence"] = {"gate": a.gate, "campaign": a.campaign, "self_test": a.self_test, "tag": a.tag,
                       "self_audit": a.self_audit, "base_campaign": a.base_campaign}
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1, sort_keys=True)
    print("CHECKPOINT GATE %s for %s" % ("PASS" if res["pass"] else "REFUSED", res["candidate"][:12]))
    for f in res["findings"]:
        print("  - " + f)
    return 0 if res["pass"] else 3


if __name__ == "__main__":
    sys.exit(main())
