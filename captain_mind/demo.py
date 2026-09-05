"""CM-01A first demo (synthetic/local only).

Ebrahim: "Prepare a plan to create a 20-second Captain Commander trailer."

Captain must: interpret the goal, identify needed capabilities, produce a
plan, check the capability registry, discover Hollywood Zero is
NOT CONNECTED, NOT fake execution, return plan + blocked capability
truthfully, and record audit. This proves Mind Kernel behavior, not
filmmaking.
"""
import time
import uuid

TRAILER_COMMAND_TEXT = "Prepare a plan to create a 20-second Captain Commander trailer."


def run_first_demo(kernel) -> dict:
    command = {
        "command_id": "demo-" + uuid.uuid4().hex,
        "actor": "EBRAHIM",
        "text": TRAILER_COMMAND_TEXT,
        "issued_at": time.time(),
    }
    return kernel.pipeline.execute(command)


if __name__ == "__main__":
    import json
    import sys
    from .kernel import CaptainMind

    root = sys.argv[1] if len(sys.argv) > 1 else "./captain_state"
    k = CaptainMind(root)
    print(json.dumps(run_first_demo(k), indent=2))
