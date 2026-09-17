#!/usr/bin/env python3
"""MU-CONCURRENCY-PROBE — verify the guarantee that justified NOT optimising the quadratic ingest.

The store claims, in code:
    locked():  "Exclusive per-namespace lock for read-modify-write sequences across processes
                (registrations must not lose updates: sequentially correct but concurrently wrong is wrong)."
    mutate():  "the document is re-read inside the lock so no update made by another process is lost."

MU-ADVERSARIAL-PASS 2 invoked exactly this property as the reason the per-record whole-store write must not be
batched away. That justification is only sound if the property actually holds — and the performance fact pack
admits "no concurrency testing". So: test it, with REAL OS processes, not threads.

Method: N worker processes each perform M mutate() calls against the SAME store/namespace, each adding a
uniquely-keyed record. If the lock works, all N*M records survive. Any missing record is a LOST UPDATE.
Also verifies the document is never left corrupt/unparseable.
"""
import json
import multiprocessing as mp
import os
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


class _Audit(list):
    """Minimal audit sink the store requires; records refusals in-process."""
    def append(self, entry):
        list.append(self, entry)


def _worker(base, owner, universe_id, worker_id, n_writes, q):
    """Real separate process: hammer the same namespace with read-modify-write mutations."""
    sys.path.insert(0, REPO)
    from mind_universe.ownership import GovernedStore
    try:
        store = GovernedStore(base, owner, universe_id, _Audit())
        for i in range(n_writes):
            key = "w%d_r%d" % (worker_id, i)
            store.mutate("concurrency_probe.json", lambda doc, k=key: doc.__setitem__(k, {"worker": worker_id}))
        q.put(("ok", worker_id, None))
    except Exception as e:
        q.put(("err", worker_id, "%s: %s" % (type(e).__name__, e)))


def run(n_workers=8, n_writes=25):
    base = tempfile.mkdtemp(prefix="mu-conc-")
    from mind_universe.ownership import GovernedStore
    probe = GovernedStore(base, "UNIVERSE", "conc-probe", _Audit())
    owner, universe_id = probe.owner, probe.universe_id
    probe.write_json("concurrency_probe.json", {})

    q = mp.Queue()
    procs = [mp.Process(target=_worker, args=(base, owner, universe_id, w, n_writes, q))
             for w in range(n_workers)]
    for p in procs:
        p.start()
    for p in procs:
        p.join(timeout=180)

    errors = []
    while not q.empty():
        status, wid, msg = q.get()
        if status == "err":
            errors.append((wid, msg))

    expected = n_workers * n_writes
    path = os.path.join(probe.base, "concurrency_probe.json")
    try:
        with open(path) as fh:
            doc = json.load(fh)
        parseable = True
    except Exception as e:
        doc, parseable = {}, False
        errors.append(("read", "%s: %s" % (type(e).__name__, e)))

    present = len(doc)
    missing = expected - present
    expected_keys = {"w%d_r%d" % (w, i) for w in range(n_workers) for i in range(n_writes)}
    lost = sorted(expected_keys - set(doc))

    print("=== MU-CONCURRENCY-PROBE ===")
    print("  processes: %d x %d writes = %d expected records" % (n_workers, n_writes, expected))
    print("  document parseable (never corrupt/partial): %s" % parseable)
    print("  records present: %d | LOST UPDATES: %d" % (present, missing))
    if lost[:5]:
        print("  examples of lost keys: %s" % lost[:5])
    if errors:
        print("  worker errors: %s" % errors[:3])
    ok = parseable and missing == 0 and not errors
    print("  VERDICT: %s" % ("HELD — no lost updates, no corruption" if ok
                             else "FAILED — the concurrency guarantee does NOT hold"))
    return {"expected": expected, "present": present, "lost": missing, "parseable": parseable,
            "errors": errors, "held": ok}


if __name__ == "__main__":
    r = run()
    os.makedirs(os.path.join(REPO, "evidence"), exist_ok=True)
    with open(os.path.join(REPO, "evidence", "MU-CONCURRENCY-PROBE.json"), "w") as fh:
        json.dump(r, fh, indent=1, sort_keys=True)
    sys.exit(0 if r["held"] else 1)
