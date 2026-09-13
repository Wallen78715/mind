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


def _session_of(pid):
    """Session id from /proc/<pid>/stat (field 6). None if unreadable."""
    try:
        with open("/proc/%d/stat" % pid, "r", encoding="utf-8") as f:
            stat = f.read()
        # comm may contain spaces/parens: split after the last ')'
        fields = stat[stat.rindex(")") + 2:].split()
        return int(fields[3])
    except (OSError, ValueError, IndexError):
        return None


def writers_on(root, exclude_pids=None):
    """Return {"holders": [...], "same_session": [...], "unknown": [...],
    "excluded": [...]}.

    "Self" is the probe's own session: the probe, its ancestors and the
    shell pipeline it was launched from all share one session id. A
    genuinely foreign writer (another agent, a daemon, a detached
    campaign) lives in a different session and is reported as a holder.
    Same-session holders are listed separately, never counted, never
    hidden."""
    root = os.path.realpath(root)
    me, parent = os.getpid(), os.getppid()
    my_session = _session_of(me)
    exclude = set(exclude_pids or ()) | {me, parent}
    holders, unknown, same_session = [], [], []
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
            rec = {"pid": pid, "how": hit, "cmd": _cmdline(pid)}
            if my_session is not None and _session_of(pid) == my_session:
                same_session.append(rec)
            else:
                holders.append(rec)
    return {"root": root, "holders": holders, "same_session": same_session,
            "unknown": unknown, "excluded": sorted(exclude), "session": my_session}


def assert_no_other_writer(root, exclude_pids=None):
    rep = writers_on(root, exclude_pids)
    if rep["holders"]:
        raise RuntimeError("other process(es) hold %s: %s" % (root, rep["holders"]))
    return rep
