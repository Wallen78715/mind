"""Target identity — constitution §11.2.

Every battery must record the repository root, HEAD and the expected
candidate it believes it is testing. A green battery that cannot prove
which tree it ran against is invalid ("wrong-tree green").

Rules:
  * The root is the directory that physically contains this package. Tests
    that import this module therefore prove they exercise *this* tree.
  * If git is available at that root, HEAD/branch/tree/dirty are recorded and
    the git toplevel must equal the root (an installed copy pointed at some
    other checkout is refused).
  * If an expected candidate is supplied (MU_EXPECTED_HEAD / MU_EXPECTED_ROOT)
    it must match. If it is supplied but git is unavailable, the claim cannot
    be proven and the battery is REFUSED — unverifiable ≠ verified.
  * If no expectation is supplied, the record says NOT_PROVIDED; it never
    pretends a match.
"""
import json
import os
import re
import subprocess
import sys

ENV_EXPECTED_HEAD = "MU_EXPECTED_HEAD"
ENV_EXPECTED_ROOT = "MU_EXPECTED_ROOT"
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class TargetIdentityError(Exception):
    pass


def _git(root, *args, runner=None):
    """Run git at root. Returns stdout str or None if git is unavailable
    (no binary, not a repository, or any failure). Never raises."""
    runner = runner or subprocess.run
    try:
        r = runner(["git", "-C", root, *args], capture_output=True,
                   text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout.strip()


def package_root(anchor=None):
    """Root = parent of the directory containing this package (or anchor)."""
    anchor = os.path.abspath(anchor or __file__)
    return os.path.dirname(os.path.dirname(anchor))


def resolve(anchor=None, env=None, runner=None):
    env = os.environ if env is None else env
    root = package_root(anchor)
    pkg_dir = os.path.join(root, "mind_universe")
    under = os.path.isfile(os.path.join(pkg_dir, "__init__.py")) and \
        os.path.isdir(os.path.join(root, "tests"))
    record = {
        "root": root,
        "package_under_root": bool(under),
        "git": "UNAVAILABLE",
        "head": None,
        "branch": None,
        "tree": None,
        "dirty_paths": None,
        "toplevel_matches_root": None,
        "expected_head": env.get(ENV_EXPECTED_HEAD) or None,
        "expected_root": env.get(ENV_EXPECTED_ROOT) or None,
        "candidate_match": "NOT_PROVIDED",
        "python": sys.version.split()[0],
    }
    head = _git(root, "rev-parse", "HEAD", runner=runner)
    if head and _SHA_RE.match(head):
        record["git"] = "AVAILABLE"
        record["head"] = head
        record["branch"] = _git(root, "rev-parse", "--abbrev-ref", "HEAD",
                                runner=runner)
        record["tree"] = _git(root, "rev-parse", "HEAD^{tree}", runner=runner)
        top = _git(root, "rev-parse", "--show-toplevel", runner=runner)
        record["toplevel_matches_root"] = (
            top is not None and os.path.realpath(top) == os.path.realpath(root))
        status = _git(root, "status", "--porcelain", runner=runner)
        record["dirty_paths"] = (0 if status is None or status == ""
                                 else len(status.splitlines()))
    exp_head, exp_root = record["expected_head"], record["expected_root"]
    if exp_head or exp_root:
        if record["git"] != "AVAILABLE":
            record["candidate_match"] = "UNVERIFIABLE"
        else:
            ok = True
            if exp_head and exp_head != record["head"]:
                ok = False
            if exp_root and os.path.realpath(exp_root) != os.path.realpath(root):
                ok = False
            record["candidate_match"] = ok
    return record


def assert_target(record):
    """Raise TargetIdentityError unless the record proves this tree."""
    if not record["package_under_root"]:
        raise TargetIdentityError(
            "package is not under the resolved root; refusing to trust "
            "battery results from a stray copy: %s" % record["root"])
    if record["git"] == "AVAILABLE" and record["toplevel_matches_root"] is False:
        raise TargetIdentityError(
            "git toplevel differs from package root — tests would run "
            "against a different checkout than the one being reported")
    if record["candidate_match"] is False:
        raise TargetIdentityError(
            "expected candidate mismatch: expected head=%s root=%s, actual "
            "head=%s root=%s" % (record["expected_head"], record["expected_root"],
                                 record["head"], record["root"]))
    if record["candidate_match"] == "UNVERIFIABLE":
        raise TargetIdentityError(
            "an expected candidate was supplied but git is unavailable at the "
            "root; the claim cannot be proven and is refused (UNKNOWN ≠ KNOWN)")
    return record


def main(argv=None):
    rec = resolve()
    print("TARGET_IDENTITY " + json.dumps(rec, sort_keys=True))
    try:
        assert_target(rec)
    except TargetIdentityError as e:
        print("TARGET_IDENTITY_REFUSED " + str(e), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
