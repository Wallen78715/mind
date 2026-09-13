"""Self-match-safe process forensics (M0 outcome 9).

Reports live processes that hold a directory (cwd) or an open file inside a
root, excluding the probe itself and its parent shell so the probe can
never count itself as a second writer. Uses /proc directly; no lsof/fuser
dependency. Unreadable processes are reported as UNKNOWN, not dropped.
"""
import os


def _inside(child, parent):
    return child == parent or child.startswith(parent + os.sep)


def _readlink(p):
    try:
        return os.readlink(p)
    except OSError:
        return None


def _cmdline(pid):
    try:
        with open("/proc/%d/cmdline" % pid, "rb") as f:
            return f.read().replace(b"\0", b" ").decode("utf-8", "replace").strip()
    except OSError:
        return None


def writers_on(root, exclude_pids=None):
    """Return {"holders": [...], "unknown": [...], "excluded": [...]}."""
    root = os.path.realpath(root)
    me, parent = os.getpid(), os.getppid()
    exclude = set(exclude_pids or ()) | {me, parent}
    holders, unknown = [], []
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        pid = int(entry)
        if pid in exclude:
            continue
        cwd = _readlink("/proc/%d/cwd" % pid)
        if cwd is None:
            # kernel thread or permission-denied: cannot prove either way
            if _cmdline(pid):
                unknown.append({"pid": pid, "cmd": _cmdline(pid)})
            continue
        hit = None
        if _inside(os.path.realpath(cwd), root):
            hit = "cwd"
        else:
            fd_dir = "/proc/%d/fd" % pid
            try:
                for fd in os.listdir(fd_dir):
                    target = _readlink(os.path.join(fd_dir, fd))
                    if target and _inside(target, root):
                        hit = "fd:" + fd
                        break
            except OSError:
                pass
        if hit:
            holders.append({"pid": pid, "how": hit, "cmd": _cmdline(pid)})
    return {"root": root, "holders": holders, "unknown": unknown,
            "excluded": sorted(exclude)}


def assert_no_other_writer(root, exclude_pids=None):
    rep = writers_on(root, exclude_pids)
    if rep["holders"]:
        raise RuntimeError("other process(es) hold %s: %s" % (root, rep["holders"]))
    return rep
