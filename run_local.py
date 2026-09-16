#!/usr/bin/env python3
"""Start the MIND Cinematic Workstation locally.

    python3 run_local.py [--port 5055]

Binds to 127.0.0.1 only — never reachable from another machine on the network. Project data is stored under
~/.mind_workstation (override with the MIND_WORKSTATION_HOME environment variable). Nothing here uploads a
screenplay anywhere; this process makes no outbound network call of any kind.
"""
import argparse

from mind_workstation.app import create_app
from mind_workstation.projects import workstation_home


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5055)
    a = ap.parse_args()
    app = create_app()
    print("MIND Cinematic Workstation")
    print("  project data: %s" % workstation_home())
    print("  open: http://127.0.0.1:%d/" % a.port)
    app.run(host="127.0.0.1", port=a.port, debug=False)


if __name__ == "__main__":
    main()
