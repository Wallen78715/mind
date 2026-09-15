"""Isolated runtime roots (§11.3) and the single-writer lock (§11.1).

Every Mind/Universe process operates inside a dedicated runtime root that
is (a) outside the source tree, (b) not a shared system location, and
(c) owned by exactly one writer at a time. Shared contamination invalidates
evidence, so the root refuses to be created in the wrong place rather than
warning about it.
"""
import json
import os
import socket
import tempfile
import time

from .target_identity import package_root


class RuntimeRootError(Exception):
    pass


class SecondWriterRefused(RuntimeRootError):
    pass


def _inside(child, parent):
    child = os.path.realpath(child)
    parent = os.path.realpath(parent)
    return child == parent or child.startswith(parent + os.sep)


def _inside_git_checkout(path):
    """True if any ancestor (including path) contains a .git entry."""
    cur = os.path.realpath(path)
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            return True
        parent = os.path.dirname(cur)
        if parent == cur:
            return False
        cur = parent


class IsolatedRuntimeRoot:
    """A dedicated directory for runtime state.

    Refuses: paths inside the source tree; bare shared roots (system temp
    dir itself, home directory itself, filesystem root); non-absolute paths.
    """

    def __init__(self, path=None, source_root=None, audit=None):
        self.source_root = source_root or package_root()
        self.audit = audit
        if path is None:
            path = tempfile.mkdtemp(prefix="mu-runtime-")
        path = os.path.abspath(path)
        self._refuse_if_unsafe(path)
        os.makedirs(path, exist_ok=True)
        self.path = path

    def _refuse_if_unsafe(self, path):
        shared = {os.path.realpath(tempfile.gettempdir()),
                  os.path.realpath(os.path.expanduser("~")),
                  os.path.realpath(os.sep)}
        reason = None
        if os.path.realpath(path) in shared:
            reason = "bare shared location is not an isolated root"
        elif _inside(path, self.source_root):
            reason = "runtime root inside the source tree would contaminate " \
                     "the candidate"
        elif _inside_git_checkout(path):
            reason = "runtime root inside a git checkout would contaminate " \
                     "a repository (runtime state is never repository state)"
        if reason:
            if self.audit is not None:
                self.audit.append({"event": "RUNTIME_ROOT_REFUSED",
                                   "path": path, "reason": reason})
            raise RuntimeRootError("%s: %s" % (reason, path))

    def subdir(self, name):
        if not name or os.sep in name or (os.altsep and os.altsep in name) \
                or name in (".", "..") or os.path.isabs(name):
            raise RuntimeRootError("subdir name must be a single path "
                                   "component: %r" % name)
        p = os.path.join(self.path, name)
        os.makedirs(p, exist_ok=True)
        return p


def _pid_alive(pid):
    if pid is None or not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class WriterLock:
    """One writer per runtime root. Corrupt lock files fail CLOSED."""

    FILE = "WRITER.lock"

    def __init__(self, root_path, identity, audit=None):
        self.root_path = root_path
        self.identity = identity
        self.audit = audit
        self.lock_path = os.path.join(root_path, self.FILE)
        self.held = False

    def _read(self):
        with open(self.lock_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _try_create(self):
        """Atomic exclusive creation. True if we own the lock now."""
        body = {"pid": os.getpid(), "identity": self.identity,
                "host": socket.gethostname(), "acquired_at": time.time()}
        try:
            fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(body, f, sort_keys=True)
        return True

    def _audit(self, event, **kw):
        if self.audit is not None:
            self.audit.append({"event": event, "root": self.root_path, **kw})

    def acquire(self):
        result = {"reclaimed_stale": False}
        for attempt in (1, 2):
            if self._try_create():
                self.held = True
                self._audit("WRITER_LOCK_ACQUIRED", identity=self.identity)
                return result
            try:
                existing = self._read()
                pid = existing.get("pid")
                if not isinstance(pid, int) or isinstance(pid, bool):
                    raise ValueError("pid missing")
            except (ValueError, OSError) as e:
                self._audit("WRITER_LOCK_CORRUPT_REFUSED", error=str(e))
                raise SecondWriterRefused(
                    "lock file is corrupt; refusing to assume ownership "
                    "(fail closed): %s" % self.lock_path)
            if pid == os.getpid():
                self.held = True
                return result
            if _pid_alive(pid):
                self._audit("SECOND_WRITER_REFUSED", holder_pid=pid,
                            holder_identity=existing.get("identity"),
                            requester=self.identity)
                raise SecondWriterRefused(
                    "runtime root %s is owned by live writer pid=%s (%s)"
                    % (self.root_path, pid, existing.get("identity")))
            if attempt == 2:
                break
            # stale holder: remove and retry exclusive creation once. A
            # concurrent reclaimer that wins the O_EXCL race is then seen as
            # a live holder on the second pass and we are refused.
            try:
                os.remove(self.lock_path)
            except FileNotFoundError:
                pass
            self._audit("STALE_WRITER_LOCK_RECLAIMED", stale_pid=pid,
                        stale_identity=existing.get("identity"),
                        requester=self.identity)
            result["reclaimed_stale"] = True
            result["stale"] = existing
        self._audit("SECOND_WRITER_REFUSED", reason="lost reclaim race",
                    requester=self.identity)
        raise SecondWriterRefused("lost the reclaim race for %s" % self.root_path)

    def release(self):
        if self.held and os.path.exists(self.lock_path):
            try:
                if self._read().get("pid") == os.getpid():
                    os.remove(self.lock_path)
            except (ValueError, OSError):
                pass
        self.held = False
        self._audit("WRITER_LOCK_RELEASED", identity=self.identity)
