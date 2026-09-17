"""MU-MODEL-01 — demonstration.

Shows the governed natural-language layer answering real questions with NO model configured, failing honestly
on unrecognized input, and (with a mock provider) proving a model can only route to a real query — never
author a fact.
"""
import os
import tempfile

from mind_workstation.projects import ProjectRegistry
from mind_workstation.demo import build_demo_project
from mind_universe.platform import MindPlatform
from mind_language.nl import ask
from mind_language.provider import NullProvider, ModelProvider, QueryProposal


class DemoRoutingProvider(ModelProvider):
    """A MOCK provider (no real model) that only demonstrates the routing seam: it maps an oddly-phrased
    question to a real intent. It returns a routing proposal, never an answer — so it cannot author a fact."""
    identity = "mock-routing-demo"

    def is_configured(self):
        return True

    def route(self, question, catalog):
        if "clued in" in question.lower():   # phrasing the deterministic interpreter doesn't know
            return QueryProposal("dramatic_irony", {}, self.identity)
        return None


def main():
    os.environ["MIND_WORKSTATION_HOME"] = tempfile.mkdtemp()
    rec = build_demo_project(ProjectRegistry())
    P = MindPlatform(rec["runtime_root"], rec["project_id"])

    print("== MU-MODEL-01 — governed natural-language layer ==\n")
    print("Model provider: NONE (MODEL_NOT_CONFIGURED). Everything below is deterministic.\n")

    for q in ["What does Alex know?", "Who knows what at scene S1?",
              "Where does the audience know more than the characters?",
              "What setups are unresolved?", "Give me the briefing"]:
        a = ask(P, q, NullProvider())
        print(">>", q)
        print(a.prose)
        print("   [provenance: query=%s, model_involved_in_facts=%s, provider=%s]\n"
              % (a.provenance["query"], a.provenance["model_involved_in_facts"], a.provenance["provider"]))

    print(">> What's the weather in Paris?  (unrecognized)")
    a = ask(P, "What's the weather in Paris?", NullProvider())
    print(a.prose, "\n")

    print("== routing seam (mock provider, still no real model) ==")
    print(">> 'Who's clued in that Alex isn't?'  (deterministic interpreter can't parse; provider routes it)")
    a = ask(P, "Who's clued in that Alex isn't?", DemoRoutingProvider())
    print("   routed intent:", a.intent, "| model_routed_selection:", a.provenance["model_routed_selection"],
          "| model_involved_in_facts:", a.provenance["model_involved_in_facts"])
    print("   (the model only chose which real query to run; the facts are the engine's)")
    print("\n== demo complete ==")


if __name__ == "__main__":
    main()
