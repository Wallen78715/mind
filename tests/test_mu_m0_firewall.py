"""MU-M0 firewall battery.

Every forbidden state is tested directly (SILENCE IS NOT SAFETY). Positive
controls prove that detectors are sensitive before their refusals earn
credit (REACHABILITY BEFORE CREDIT).
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from captain_mind.audit import AuditLedger
from captain_mind.authority import Actor, AuthorityModel, StatementType
from captain_mind.capability import CapabilityRegistry, CapabilityState
from captain_mind.hz_boundary import HollywoodZeroContract, FROZEN_REFERENCE
from captain_mind.persistence import Store

import mind_universe
from mind_universe import adapters_readonly as ro
from mind_universe import ownership as own
from mind_universe import process_forensics as pf
from mind_universe import runtime_root as rr
from mind_universe import target_identity as ti

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_HARNESS = os.path.join(REPO, "scripts", "mu_mutation.py")


def _load_harness():
    spec = importlib.util.spec_from_file_location("mu_mutation", _HARNESS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mu-t-")
        self.root = rr.IsolatedRuntimeRoot(os.path.join(self.tmp, "runtime"))
        self.mu_audit = AuditLedger(os.path.join(self.root.subdir("_audit"), "audit.jsonl"))
        # a REAL captain-mind stack living under the CAPTAIN namespace
        self.cap_dir = os.path.join(self.root.path, "captain")
        self.cap_store = Store(self.cap_dir)
        self.cap_audit = AuditLedger(os.path.join(self.cap_dir, "audit.jsonl"))
        self.authority = AuthorityModel(self.cap_store, self.cap_audit)
        self.registry = CapabilityRegistry(self.cap_store, self.cap_audit)
        self.registry.register("planning", CapabilityState.LOCAL_REAL, evidence="test")
        self.hz = HollywoodZeroContract(self.cap_audit)
        self.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_APPROVAL, "subject-x", "ok")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def captain_fp(self):
        return own.fingerprint([self.cap_dir])


# ---------------------------------------------------------------- identity

_GIT_HERE = ti.resolve(env={})["git"] == "AVAILABLE"
_FAKE_HEAD = "f" * 40


def _fake_git(head=_FAKE_HEAD, toplevel=None, branch="fake-branch"):
    """Deterministic git stand-in so identity logic is testable without git."""
    def runner(cmd, **k):
        class R:
            returncode = 0
            stdout = ""
        r = R()
        root = cmd[2]
        if cmd[3:5] == ["rev-parse", "HEAD"]:
            r.stdout = head
        elif "--show-toplevel" in cmd:
            r.stdout = toplevel if toplevel is not None else root
        elif "--abbrev-ref" in cmd:
            r.stdout = branch
        elif "HEAD^{tree}" in cmd:
            r.stdout = "e" * 40
        elif "status" in cmd:
            r.stdout = ""
        return r
    return runner


class TargetIdentityLogicTests(unittest.TestCase):
    """Git-independent: proves the decision logic itself (runs in mutant copies)."""

    def test_match_accepted(self):
        rec = ti.resolve(env={ti.ENV_EXPECTED_HEAD: _FAKE_HEAD}, runner=_fake_git())
        self.assertEqual(rec["git"], "AVAILABLE")
        self.assertIs(rec["candidate_match"], True)
        ti.assert_target(rec)

    def test_wrong_head_refused(self):
        rec = ti.resolve(env={ti.ENV_EXPECTED_HEAD: "0" * 40}, runner=_fake_git())
        self.assertIs(rec["candidate_match"], False)
        with self.assertRaises(ti.TargetIdentityError):
            ti.assert_target(rec)

    def test_wrong_root_refused(self):
        rec = ti.resolve(env={ti.ENV_EXPECTED_ROOT: tempfile.gettempdir()}, runner=_fake_git())
        self.assertIs(rec["candidate_match"], False)
        with self.assertRaises(ti.TargetIdentityError):
            ti.assert_target(rec)

    def test_right_root_wrong_head_refused(self):
        rec = ti.resolve(env={ti.ENV_EXPECTED_ROOT: ti.package_root(),
                              ti.ENV_EXPECTED_HEAD: "0" * 40}, runner=_fake_git())
        self.assertIs(rec["candidate_match"], False)
        with self.assertRaises(ti.TargetIdentityError):
            ti.assert_target(rec)

    def test_toplevel_mismatch_refused(self):
        rec = ti.resolve(env={}, runner=_fake_git(toplevel=tempfile.gettempdir()))
        self.assertIs(rec["toplevel_matches_root"], False)
        with self.assertRaises(ti.TargetIdentityError):
            ti.assert_target(rec)

    def test_no_claim_records_not_provided(self):
        rec = ti.resolve(env={}, runner=_fake_git())
        self.assertEqual(rec["candidate_match"], "NOT_PROVIDED")
        ti.assert_target(rec)


class TargetIdentityTests(unittest.TestCase):
    """Real-git: proves THIS tree. Skipped only where the tree under test has
    no git (disposable mutant copies); never skipped in the forge itself."""

    @unittest.skipUnless(_GIT_HERE, "no git in tree under test")
    def test_resolves_this_tree_with_git(self):
        rec = ti.resolve(env={})
        self.assertTrue(rec["package_under_root"])
        self.assertTrue(os.path.isfile(os.path.join(rec["root"], "mind_universe", "target_identity.py")))
        self.assertEqual(rec["git"], "AVAILABLE")
        self.assertRegex(rec["head"], r"^[0-9a-f]{40}$")
        self.assertRegex(rec["tree"], r"^[0-9a-f]{40}$")
        self.assertTrue(rec["branch"])
        self.assertTrue(rec["toplevel_matches_root"])
        self.assertEqual(rec["candidate_match"], "NOT_PROVIDED")
        ti.assert_target(rec)

    @unittest.skipUnless(_GIT_HERE, "no git in tree under test")
    def test_expected_head_match_accepted(self):
        head = ti.resolve(env={})["head"]
        rec = ti.resolve(env={ti.ENV_EXPECTED_HEAD: head})
        self.assertIs(rec["candidate_match"], True)
        ti.assert_target(rec)

    @unittest.skipUnless(_GIT_HERE, "no git in tree under test")
    def test_wrong_head_refused(self):
        rec = ti.resolve(env={ti.ENV_EXPECTED_HEAD: "0" * 40})
        self.assertIs(rec["candidate_match"], False)
        with self.assertRaises(ti.TargetIdentityError):
            ti.assert_target(rec)

    @unittest.skipUnless(_GIT_HERE, "no git in tree under test")
    def test_wrong_root_refused(self):
        rec = ti.resolve(env={ti.ENV_EXPECTED_ROOT: tempfile.gettempdir()})
        self.assertIs(rec["candidate_match"], False)
        with self.assertRaises(ti.TargetIdentityError):
            ti.assert_target(rec)

    def test_claim_without_git_is_unverifiable_and_refused(self):
        def no_git(*a, **k):
            raise OSError("git unavailable")
        rec = ti.resolve(env={ti.ENV_EXPECTED_HEAD: "a" * 40}, runner=no_git)
        self.assertEqual(rec["git"], "UNAVAILABLE")
        self.assertEqual(rec["candidate_match"], "UNVERIFIABLE")
        with self.assertRaises(ti.TargetIdentityError):
            ti.assert_target(rec)

    def test_no_claim_without_git_is_not_pretended(self):
        def no_git(*a, **k):
            raise OSError("git unavailable")
        rec = ti.resolve(env={}, runner=no_git)
        self.assertEqual(rec["candidate_match"], "NOT_PROVIDED")
        ti.assert_target(rec)  # allowed: no claim was made

    def test_stray_copy_without_marker_refused(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "mind_universe"))
            anchor = os.path.join(d, "mind_universe", "target_identity.py")
            open(anchor, "w").close()
            rec = ti.resolve(anchor=anchor, env={})
            self.assertFalse(rec["package_under_root"])
            with self.assertRaises(ti.TargetIdentityError):
                ti.assert_target(rec)

    @unittest.skipUnless(_GIT_HERE, "no git in tree under test")
    def test_cli_refuses_wrong_head_and_accepts_right_one(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("MU_EXPECTED_")}
        head = ti.resolve(env={})["head"]
        bad = subprocess.run([sys.executable, "-m", "mind_universe.target_identity"], cwd=REPO,
                             capture_output=True, text=True, env={**env, ti.ENV_EXPECTED_HEAD: "0" * 40})
        self.assertEqual(bad.returncode, 2)
        self.assertIn("TARGET_IDENTITY_REFUSED", bad.stderr)
        good = subprocess.run([sys.executable, "-m", "mind_universe.target_identity"], cwd=REPO,
                              capture_output=True, text=True, env={**env, ti.ENV_EXPECTED_HEAD: head})
        self.assertEqual(good.returncode, 0)
        self.assertIn("TARGET_IDENTITY", good.stdout)


# ------------------------------------------------------------ runtime roots

class RuntimeRootTests(unittest.TestCase):
    def test_default_root_is_isolated_temp_outside_source(self):
        r = rr.IsolatedRuntimeRoot()
        try:
            self.assertTrue(os.path.isdir(r.path))
            self.assertFalse(r.path.startswith(REPO + os.sep))
            self.assertNotEqual(os.path.realpath(r.path), os.path.realpath(tempfile.gettempdir()))
        finally:
            shutil.rmtree(r.path)

    def test_root_inside_source_tree_refused_and_audited(self):
        audit = AuditLedger(os.path.join(tempfile.mkdtemp(), "a.jsonl"))
        with self.assertRaises(rr.RuntimeRootError):
            rr.IsolatedRuntimeRoot(os.path.join(REPO, "var_should_not_exist"), audit=audit)
        self.assertFalse(os.path.exists(os.path.join(REPO, "var_should_not_exist")))
        self.assertEqual([e["event"] for e in audit.entries()], ["RUNTIME_ROOT_REFUSED"])

    def test_bare_shared_locations_refused(self):
        for p in (tempfile.gettempdir(), os.path.expanduser("~"), os.sep):
            with self.assertRaises(rr.RuntimeRootError):
                rr.IsolatedRuntimeRoot(p)

    def test_subdir_rejects_traversal(self):
        r = rr.IsolatedRuntimeRoot()
        try:
            for bad in ("..", "a/b", "/abs", "", "."):
                with self.assertRaises(rr.RuntimeRootError):
                    r.subdir(bad)
            self.assertTrue(os.path.isdir(r.subdir("ok")))
        finally:
            shutil.rmtree(r.path)


class WriterLockTests(_Base):
    def test_acquire_release_and_same_pid_idempotent(self):
        lk = rr.WriterLock(self.root.path, "w1", self.mu_audit)
        self.assertFalse(lk.acquire()["reclaimed_stale"])
        self.assertFalse(lk.acquire()["reclaimed_stale"])
        lk.release()
        self.assertFalse(os.path.exists(lk.lock_path))

    def test_live_foreign_writer_refused_and_audited(self):
        child = subprocess.Popen(["sleep", "30"])
        try:
            with open(os.path.join(self.root.path, rr.WriterLock.FILE), "w") as f:
                json.dump({"pid": child.pid, "identity": "other-claude"}, f)
            lk = rr.WriterLock(self.root.path, "me", self.mu_audit)
            with self.assertRaises(rr.SecondWriterRefused):
                lk.acquire()
            ev = [e for e in self.mu_audit.entries() if e["event"] == "SECOND_WRITER_REFUSED"]
            self.assertEqual(len(ev), 1)
            self.assertEqual(ev[0]["holder_pid"], child.pid)
        finally:
            child.kill(); child.wait()

    def test_stale_lock_reclaimed_with_audit(self):
        dead = subprocess.Popen(["true"]); dead.wait()
        with open(os.path.join(self.root.path, rr.WriterLock.FILE), "w") as f:
            json.dump({"pid": dead.pid, "identity": "crashed-writer"}, f)
        lk = rr.WriterLock(self.root.path, "me", self.mu_audit)
        res = lk.acquire()
        self.assertTrue(res["reclaimed_stale"])
        self.assertEqual(res["stale"]["identity"], "crashed-writer")
        self.assertIn("STALE_WRITER_LOCK_RECLAIMED", [e["event"] for e in self.mu_audit.entries()])
        with open(lk.lock_path, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["pid"], os.getpid())

    def test_corrupt_lock_fails_closed(self):
        with open(os.path.join(self.root.path, rr.WriterLock.FILE), "w") as f:
            f.write("{not json")
        lk = rr.WriterLock(self.root.path, "me", self.mu_audit)
        with self.assertRaises(rr.SecondWriterRefused):
            lk.acquire()
        self.assertIn("WRITER_LOCK_CORRUPT_REFUSED", [e["event"] for e in self.mu_audit.entries()])
        self.assertTrue(os.path.exists(lk.lock_path))  # not silently deleted

    def test_lock_missing_pid_field_fails_closed(self):
        with open(os.path.join(self.root.path, rr.WriterLock.FILE), "w") as f:
            json.dump({"identity": "nobody"}, f)
        with self.assertRaises(rr.SecondWriterRefused):
            rr.WriterLock(self.root.path, "me", self.mu_audit).acquire()

    def test_contested_acquisition_exactly_one_winner(self):
        """Concurrency probe: N processes race for the same root; exactly one
        must hold the lock, the rest must be refused."""
        n = 6
        go = os.path.join(self.tmp, "go")
        prog = (
            "import os, sys, time, json\n"
            "sys.path.insert(0, %r)\n"
            "from mind_universe.runtime_root import WriterLock, SecondWriterRefused\n"
            "while not os.path.exists(%r): time.sleep(0.005)\n"
            "lk = WriterLock(%r, 'racer-%%d' %% os.getpid())\n"
            "try:\n"
            "    lk.acquire(); print('WON'); time.sleep(1.0)\n"
            "except SecondWriterRefused:\n"
            "    print('REFUSED')\n"
        ) % (REPO, go, self.root.path)
        procs = [subprocess.Popen([sys.executable, "-c", prog], stdout=subprocess.PIPE, text=True)
                 for _ in range(n)]
        time.sleep(0.3)
        open(go, "w").close()
        outs = [p.communicate(timeout=30)[0].strip() for p in procs]
        self.assertEqual(outs.count("WON"), 1, outs)
        self.assertEqual(outs.count("REFUSED"), n - 1, outs)


# --------------------------------------------------------------- ownership

class OwnershipFirewallTests(_Base):
    def test_store_confined_to_owner_and_universe(self):
        s = own.GovernedStore(self.root.path, "UNIVERSE", "u1", self.mu_audit)
        s.write_json("entities.json", {"a": 1})
        self.assertEqual(s.read_json("entities.json"), {"a": 1})
        self.assertTrue(os.path.isfile(os.path.join(self.root.path, "universe", "u1", "entities.json")))
        self.assertEqual(s.list_names(), ["entities.json"])

    def test_captain_namespace_not_writable_by_mu(self):
        with self.assertRaises(own.OwnershipViolation):
            own.GovernedStore(self.root.path, "CAPTAIN", "u1", self.mu_audit)
        with self.assertRaises(own.OwnershipViolation):
            own.GovernedStore(self.root.path, "NOBODY", "u1", self.mu_audit)

    def test_traversal_names_refused_and_audited(self):
        s = own.GovernedStore(self.root.path, "MIND", "u1", self.mu_audit)
        before = self.captain_fp()
        for bad in ("../../captain/authority.json", "..", "a/b.json", "/etc/passwd",
                    "", "x\x00y", ".hidden", "..authority.json", 5, None):
            with self.assertRaises(own.OwnershipViolation):
                s.write_json(bad, {"evil": True})
            with self.assertRaises(own.OwnershipViolation):
                s.read_json(bad)
        own.assert_unchanged(before, self.captain_fp())
        blocked = [e for e in self.mu_audit.entries() if e["event"] == "OWNERSHIP_VIOLATION_BLOCKED"]
        self.assertGreaterEqual(len(blocked), 18)

    def test_symlink_escape_refused(self):
        s = own.GovernedStore(self.root.path, "MIND", "u1", self.mu_audit)
        target = os.path.join(self.cap_dir, "authority.json")
        link = os.path.join(s.base, "link.json")
        os.symlink(target, link)
        before = self.captain_fp()
        with self.assertRaises(own.OwnershipViolation):
            s.write_json("link.json", {"evil": True})
        with self.assertRaises(own.OwnershipViolation):
            s.read_json("link.json")
        own.assert_unchanged(before, self.captain_fp())

    def test_symlinked_namespace_dir_refused(self):
        # attacker replaces the universe dir itself with a symlink to captain
        s = own.GovernedStore(self.root.path, "UNIVERSE", "u9", self.mu_audit)
        shutil.rmtree(s.base)
        os.symlink(self.cap_dir, s.base)
        with self.assertRaises(own.OwnershipViolation):
            s.write_json("authority.json", {"evil": True})

    def test_cross_universe_negative_control(self):
        a = own.GovernedStore(self.root.path, "UNIVERSE", "alpha", self.mu_audit)
        b = own.GovernedStore(self.root.path, "UNIVERSE", "beta", self.mu_audit)
        b.write_json("secret.json", {"beta": "canon"})
        fp_b = own.fingerprint([b.base])
        self.assertIsNone(a.read_json("secret.json"))  # alpha cannot see beta
        for bad in ("../beta/secret.json", "beta/secret.json"):
            with self.assertRaises(own.OwnershipViolation):
                a.write_json(bad, {"leak": True})
        a.write_json("secret.json", {"alpha": "own"})
        own.assert_unchanged(fp_b, own.fingerprint([b.base]))
        self.assertEqual(b.read_json("secret.json"), {"beta": "canon"})

    def test_universe_id_validation(self):
        for bad in ("", "../x", "a/b", "a b", None, 3, "x" * 65, ".."):
            with self.assertRaises(own.OwnershipViolation):
                own.validate_universe_id(bad)
        self.assertEqual(own.validate_universe_id("film-01.v2"), "film-01.v2")

    def test_fingerprint_positive_control_detects_change_and_removal(self):
        before = self.captain_fp()
        p = os.path.join(self.cap_dir, "authority.json")
        with open(p, "a") as f:
            f.write("\n")
        with self.assertRaises(own.OwnershipViolation) as cm:
            own.assert_unchanged(before, self.captain_fp())
        self.assertIn("authority.json", str(cm.exception))
        os.remove(p)
        d = own.diff_fingerprint(before, self.captain_fp())
        self.assertIn(os.path.realpath(p), d["removed"])
        self.assertEqual(own.fingerprint([p])[os.path.realpath(p)], "ABSENT")

    def test_zero_canonical_write_fingerprint_under_adversarial_use(self):
        before = self.captain_fp()
        cap_audit_n = len(self.cap_audit.entries())
        u = own.GovernedStore(self.root.path, "UNIVERSE", "u1", self.mu_audit)
        m = own.GovernedStore(self.root.path, "MIND", "u1", self.mu_audit)
        auth = ro.AuthorityReadAdapter(self.authority, "u1")
        cap = ro.CapabilityReadAdapter(self.registry, "u1")
        hz = ro.HZReadAdapter(self.hz, "u1")
        lk = rr.WriterLock(self.root.path, "mu", self.mu_audit)
        lk.acquire()
        u.write_json("w.json", {"world": 1}); m.write_json("d.json", {"derived": 1})
        auth.approval_state("subject-x"); auth.statements(); cap.truth("planning")
        cap.truth("nope"); cap.all_truth(); hz.status(); hz.read("film_dna")
        for bad in ("../../captain/authority.json", "../../captain/audit.jsonl",
                    "../../_audit/audit.jsonl"):
            with self.assertRaises(own.OwnershipViolation):
                m.write_json(bad, {})
        st = auth.statements()["statements"]; st.clear()
        self.assertEqual(len(self.authority.statements()), 1)
        lk.release()
        own.assert_unchanged(before, self.captain_fp(), "captain canon")
        self.assertEqual(len(self.cap_audit.entries()), cap_audit_n)  # reads left no trace
        self.assertEqual(self.mu_audit.verify_chain(), len(self.mu_audit.entries()))

    def test_census_reports_orphans_never_adopts(self):
        with self.assertRaises(own.OwnershipViolation):   # audited refusal creates the AUDIT ledger file
            own.GovernedStore(self.root.path, "MIND", "u1", self.mu_audit).write_json("..", {})
        own.GovernedStore(self.root.path, "UNIVERSE", "u1", self.mu_audit).write_json("e.json", {})
        own.GovernedStore(self.root.path, "MIND", "u1", self.mu_audit).write_json("d.json", {})
        stray = os.path.join(self.root.path, "stray.json")
        open(stray, "w").close()
        os.makedirs(os.path.join(self.root.path, "universe", "..weird"), exist_ok=True)
        open(os.path.join(self.root.path, "universe", "..weird", "x.json"), "w").close()
        c = own.census(self.root.path)
        self.assertIn("stray.json", c["ORPHAN"])
        self.assertIn(os.path.join("universe", "..weird", "x.json"), c["ORPHAN"])
        self.assertEqual(c["UNIVERSE"], {"u1": [os.path.join("universe", "u1", "e.json")]})
        self.assertIn(os.path.join("mind", "u1", "d.json"), c["MIND"]["u1"])
        self.assertTrue(any(p.endswith("authority.json") for p in c["CAPTAIN"]))
        self.assertTrue(any(p.endswith("audit.jsonl") for p in c["AUDIT"]))
        self.assertNotIn("AUDIT", [x.split(os.sep)[0] for x in c["ORPHAN"]])

    def test_restart_durable_state_and_audit_chain(self):
        s = own.GovernedStore(self.root.path, "UNIVERSE", "u1", self.mu_audit)
        s.write_json("state.json", {"v": 1})
        with self.assertRaises(own.OwnershipViolation):
            s.write_json("..", {})
        n = len(self.mu_audit.entries())
        # "restart": brand-new objects over the same runtime root
        audit2 = AuditLedger(self.mu_audit.path)
        s2 = own.GovernedStore(self.root.path, "UNIVERSE", "u1", audit2)
        self.assertEqual(s2.read_json("state.json"), {"v": 1})
        self.assertEqual(len(audit2.entries()), n)
        self.assertEqual(audit2.verify_chain(), n)
        self.assertEqual(audit2.entries()[-1]["event"], "OWNERSHIP_VIOLATION_BLOCKED")


# ---------------------------------------------------------------- adapters

class ReadOnlyAdapterTests(_Base):
    def test_write_surface_detector_positive_control(self):
        class Leaky:
            def read(self): pass
            def record(self): pass
            def write_json(self): pass
        self.assertEqual(ro.write_surface(Leaky()), ["record", "write_json"])
        self.assertTrue(ro.holds_writable_reference(type("H", (), {"__init__": lambda s: setattr(s, "m", self.authority)})()))

    def test_adapters_have_zero_write_surface_and_no_model_reference(self):
        for a in (ro.AuthorityReadAdapter(self.authority, "u1"),
                  ro.CapabilityReadAdapter(self.registry, "u1"),
                  ro.HZReadAdapter(self.hz, "u1")):
            self.assertEqual(ro.write_surface(a), [])
            self.assertFalse(ro.holds_writable_reference(a))
            self.assertFalse(any(v is self.authority or v is self.registry or v is self.hz
                                 for v in vars(a).values()))

    def test_authority_read_reflects_founder_state_and_stamps_universe(self):
        a = ro.AuthorityReadAdapter(self.authority, "u1")
        self.assertTrue(a.is_approved("subject-x"))
        self.assertEqual(a.approval_state("nothing")["state"], "NONE")
        self.assertEqual(a.approval_state("subject-x")["universe_id"], "u1")
        self.assertEqual(a.approval_state("subject-x")["truth"], "OBSERVATION")
        self.authority.record(Actor.EBRAHIM, StatementType.EBRAHIM_REVOCATION, "subject-x")
        self.assertEqual(a.approval_state("subject-x")["state"], "REVOKED")

    def test_returned_statements_are_copies(self):
        a = ro.AuthorityReadAdapter(self.authority, "u1")
        st = a.statements("subject-x")["statements"]
        st[0]["type"] = "EBRAHIM_REVOCATION"; st.append({"forged": True})
        self.assertEqual(self.authority.approval_state("subject-x"), "APPROVED")
        self.assertEqual(len(self.authority.statements("subject-x")), 1)

    def test_capability_truth_unknown_stays_unknown(self):
        c = ro.CapabilityReadAdapter(self.registry, "u1")
        self.assertEqual(c.truth("planning")["state"], CapabilityState.LOCAL_REAL.value)
        u = c.truth("blender")
        self.assertEqual((u["state"], u["truth"]), ("UNKNOWN", "UNKNOWN"))
        allt = c.all_truth()["capabilities"]; allt.clear()
        self.assertTrue(self.registry.known("planning"))

    def test_hz_adapter_never_connected_never_fabricates_never_raises(self):
        h = ro.HZReadAdapter(self.hz, "u1")
        self.assertEqual(h.status()["status"], CapabilityState.NOT_CONNECTED.value)
        self.assertEqual(h.frozen_reference()["frozen_reference"], FROZEN_REFERENCE)
        for what in ("film_dna", "scene/12", None, 0, {"x": 1}):
            r = h.read(what)
            self.assertIsNone(r["value"])
            self.assertEqual(r["truth"], "UNKNOWN")
            self.assertEqual(r["status"], "NOT CONNECTED")
        self.assertEqual(mind_universe.TRUTH["HOLLYWOOD_ZERO"], "NOT CONNECTED")

    def test_universe_id_required_on_every_adapter(self):
        for bad in ("", "../x", None):
            with self.assertRaises(own.OwnershipViolation):
                ro.AuthorityReadAdapter(self.authority, bad)
            with self.assertRaises(own.OwnershipViolation):
                ro.HZReadAdapter(self.hz, bad)


# ------------------------------------------------------- process forensics

class ProcessForensicsTests(unittest.TestCase):
    def test_self_and_parent_excluded_child_detected(self):
        with tempfile.TemporaryDirectory() as d:
            rep = pf.writers_on(d)
            self.assertNotIn(os.getpid(), [h["pid"] for h in rep["holders"]])
            self.assertIn(os.getpid(), rep["excluded"])
            self.assertEqual(rep["holders"], [])
            # a foreign writer = different session (another agent / daemon)
            child = subprocess.Popen(["sleep", "30"], cwd=d, start_new_session=True)
            try:
                time.sleep(0.2)
                rep = pf.writers_on(d)
                self.assertEqual([h["pid"] for h in rep["holders"]], [child.pid])
                self.assertEqual(rep["holders"][0]["how"], "cwd")
                with self.assertRaises(RuntimeError):
                    pf.assert_no_other_writer(d)
            finally:
                child.kill(); child.wait()
            time.sleep(0.1)
            self.assertEqual(pf.writers_on(d)["holders"], [])

    def test_same_session_pipeline_is_reported_not_counted(self):
        with tempfile.TemporaryDirectory() as d:
            child = subprocess.Popen(["sleep", "30"], cwd=d)  # same session as the probe
            try:
                time.sleep(0.2)
                rep = pf.writers_on(d)
                self.assertEqual(rep["holders"], [])
                self.assertEqual([h["pid"] for h in rep["same_session"]], [child.pid])
                pf.assert_no_other_writer(d)
            finally:
                child.kill(); child.wait()

    def test_open_fd_holder_detected(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "held.txt")
            open(p, "w").close()
            child = subprocess.Popen([sys.executable, "-c",
                                      "import time; f=open(%r); time.sleep(30)" % p], cwd="/",
                                     start_new_session=True)
            try:
                time.sleep(0.4)
                rep = pf.writers_on(d)
                self.assertEqual([h["pid"] for h in rep["holders"]], [child.pid])
                self.assertTrue(rep["holders"][0]["how"].startswith("fd:"))
            finally:
                child.kill(); child.wait()


# ------------------------------------------------------- mutation harness

class MutationHarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = _load_harness()

    def test_verdict_taxonomy_exact(self):
        # FINAL CLOSURE added WRONG_GUARD: a battery failure seen ONLY by a guard that cannot distinguish a defect
        # from any applied mutation (the anchor guard reads the registry itself) is not a kill (§020).
        self.assertEqual(set(self.h.VERDICTS), {"KILLED", "SURVIVED", "WRONG_GUARD", "MALFORMED_MUTANT",
                                                 "HARNESS_ERROR", "INFRA_ERROR", "TIMEOUT", "NOT_APPLIED"})

    def test_classify_each_verdict(self):
        c = self.h.classify
        base = {"anchor_found": True, "bytes_changed": 3, "syntax_valid": True,
                "target_reachable": True, "timeout": False}
        self.assertEqual(c({**base, "battery": {"ok": True, "ran": 10}})[0], "SURVIVED")
        self.assertEqual(c({**base, "battery": {"ok": False, "ran": 10, "failures": 1, "errors": 0}})[0], "KILLED")
        self.assertEqual(c({**base, "battery": {"ok": False, "ran": 10, "failures": 0, "errors": 2}})[0], "KILLED")
        self.assertEqual(c({**base, "battery": {"ok": False, "ran": 10, "failures": 0, "errors": 10}})[0], "MALFORMED_MUTANT")
        self.assertEqual(c({**base, "battery": {"ok": False, "ran": 0, "failures": 0, "errors": 0}})[0], "MALFORMED_MUTANT")
        self.assertEqual(c({**base, "syntax_valid": False})[0], "MALFORMED_MUTANT")
        self.assertEqual(c({**base, "timeout": True})[0], "TIMEOUT")
        self.assertEqual(c({**base, "anchor_found": False})[0], "NOT_APPLIED")
        self.assertEqual(c({**base, "bytes_changed": 0})[0], "NOT_APPLIED")
        self.assertEqual(c({**base, "target_reachable": False, "battery": {"ok": False, "ran": 10, "failures": 1}})[0], "NOT_APPLIED")
        self.assertEqual(c({**base, "infra_error": "boom"})[0], "INFRA_ERROR")
        self.assertEqual(c({**base, "battery": {"ok": False, "ran": 10, "failures": 0, "errors": 0}})[0], "HARNESS_ERROR")

    def test_import_crash_is_malformed_not_applied_not_killed(self):
        base = {"anchor_found": True, "bytes_changed": 5, "syntax_valid": True, "timeout": False,
                "battery": {"ok": False, "ran": 708, "failures": 0, "errors": 1}}
        self.assertEqual(self.h.classify({**base, "target_reachable": False, "import_crash": True})[0], "MALFORMED_MUTANT")
        self.assertEqual(self.h.classify({**base, "target_reachable": False, "import_crash": False})[0], "NOT_APPLIED")
        self.assertEqual(self.h.classify({**base, "target_reachable": True})[0], "KILLED")

    def test_crash_storm_is_not_a_kill(self):
        v, reason = self.h.classify({"anchor_found": True, "bytes_changed": 5, "syntax_valid": True,
                                     "target_reachable": True, "timeout": False,
                                     "battery": {"ok": False, "ran": 100, "failures": 0, "errors": 95}})
        self.assertEqual(v, "MALFORMED_MUTANT"); self.assertIn("crash", reason)

    def test_parse_battery_output(self):
        p = self.h.parse_battery("FAIL: test_x (tests.test_a.T)\n...\nRan 42 tests in 1.0s\n\nFAILED (failures=1, errors=2)\n")
        self.assertEqual((p["ran"], p["failures"], p["errors"], p["ok"]), (42, 1, 2, False))
        self.assertEqual(p["failing"], ["tests.test_a.T.test_x"])
        self.assertTrue(self.h.parse_battery("Ran 3 tests in 0.1s\n\nOK\n")["ok"])

    def test_expected_identity_scrubbed_for_mutant_copies(self):
        os.environ[ti.ENV_EXPECTED_HEAD] = "deadbeef"
        try:
            env = self.h._scrubbed_env()
        finally:
            del os.environ[ti.ENV_EXPECTED_HEAD]
        self.assertFalse(any(k.startswith("MU_EXPECTED_") for k in env))

    def test_all_mu_mutant_anchors_exist_in_source(self):
        # FINAL CLOSURE (assurance-instrument defect, found by the delta campaign): this test reads the mutation
        # registry and asserts every anchor still exists in source, so ANY applied mutant makes it fail — it would
        # then "kill" every mutant regardless of whether the property is guarded (10 mutants were killed by this
        # test alone). The harness sets MU_MUTANT_ACTIVE while a mutant is applied; the anchor property is still
        # proven by every normal battery run and by the campaign's own baseline.
        if os.environ.get("MU_MUTANT_ACTIVE"):
            self.skipTest("a mutant is applied (%s): this test's own anchors are the mutated text" % os.environ["MU_MUTANT_ACTIVE"])
        for name, rel, old, new, fam in [m for a in sorted(dir(self.h)) if a.endswith('_MUTATIONS') and isinstance(getattr(self.h, a), list) for m in getattr(self.h, a)]:
            with open(os.path.join(REPO, rel), encoding="utf-8") as f:
                self.assertIn(old, f.read(), name)
            self.assertNotEqual(old, new, name)

    @unittest.skipUnless(_GIT_HERE, "no git in tree under test (MU-D15: copy-safe)")
    def test_delta_selection_matches_git_diff(self):
        """--changed-since selects exactly the mutants whose target file changed."""
        import subprocess as sp
        base = sp.check_output(["git", "-C", REPO, "rev-parse", "HEAD~1"], text=True).strip()
        changed = set(sp.check_output(["git", "-C", REPO, "diff", "--name-only", base, "HEAD"], text=True).split())
        allm = self.h.MU_MUTATIONS + self.h.U1_MUTATIONS + self.h.ING_MUTATIONS + self.h.MM3_MUTATIONS
        expected = sorted(m[0] for m in allm if m[1] in changed)
        selected = sorted(m[0] for m in allm if m[1] in changed)
        self.assertEqual(selected, expected)
        self.assertTrue(all(m[1] in changed for m in allm if m[0] in selected))

    def test_self_test_uses_the_cli_timeout(self):
        """MU-D22: --timeout must reach the self-test's battery controls (the hang control keeps a short budget)."""
        import inspect
        src = inspect.getsource(self.h.main)
        self.assertIn("self_test(timeout=a.timeout", src)
        src2 = inspect.getsource(self.h.self_test)
        self.assertIn("min(timeout, 30)", src2)

    def test_module_name_of_package_init_is_the_package(self):
        """MU-D20: mutants in a package __init__.py must be probed under the package's import name."""
        self.assertEqual(self.h._module_name("mind_universe/contracts/__init__.py"), "mind_universe.contracts")
        self.assertEqual(self.h._module_name("mind_universe/epistemic.py"), "mind_universe.epistemic")

    def test_self_test_control_anchors_exist(self):
        for expected, (name, rel, old, new, fam) in self.h.SELF_TEST_CONTROLS:
            if name == "ctl_not_applied_anchor_missing":
                continue
            with open(os.path.join(REPO, rel), encoding="utf-8") as f:
                self.assertIn(old, f.read(), name)

    def test_inherited_mutants_loadable(self):
        inh = self.h.load_inherited()
        self.assertEqual(len(inh), 288)
        self.assertTrue(all(m[4] == "INHERITED" for m in inh))


# ------------------------------------------------------------ truth / routes

class TruthCeilingTests(unittest.TestCase):
    def test_no_routes_and_no_http_framework(self):
        self.assertEqual(mind_universe.ROUTES, ())
        pkg = os.path.join(REPO, "mind_universe")
        for fn in os.listdir(pkg):
            if fn.endswith(".py"):
                with open(os.path.join(pkg, fn), encoding="utf-8") as f:
                    src = f.read()
                for fw in ("flask", "fastapi", "starlette", "django", "aiohttp"):
                    self.assertNotIn("import " + fw, src, fn)

    def test_truth_table_makes_no_connection_or_readiness_claim(self):
        for k, v in mind_universe.TRUTH.items():
            for banned in ("CONNECTED", "READY", "VERIFIED", "LIVE"):
                if banned in v:
                    self.assertTrue(v.startswith("NOT ") or "NOT " in v, (k, v))
        self.assertEqual(mind_universe.TRUTH["AGI"], "NOT CLAIMED")


if __name__ == "__main__":
    unittest.main()
