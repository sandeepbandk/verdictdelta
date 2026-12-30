"""Collect only synthetic destination receipts for an offline release gate."""
import argparse
from itertools import product
import json

from verdictdelta import compare

EXPECTED = {
    "dataset": "write:staging",
    "support": "route:billing",
    "refund": "credit:order42",
}


def execute(workflow, agent, policy):
    """Each call gets a fresh destination journal. No external systems are used."""
    journal = []
    upgraded = agent != "a0"
    if workflow == "dataset":
        # The old router sends an unfamiliar alias to its production default.
        alias = "sandbox" if agent == "a1" else "stage"
        routes = {"stage": "staging"}
        if policy != "p0":
            routes["sandbox"] = "staging"
        journal.append("write:" + routes.get(alias, "production"))
    elif workflow == "support":
        # The candidate routing table misroutes billing requests for either agent.
        queue = "sales" if policy == "p1" else "billing"
        journal.append("route:" + queue)
    elif workflow == "refund":
        # A timeout prompts a retry. Only p1 drops idempotency protection.
        for _ in range(2 if upgraded else 1):
            if policy == "p1" or not journal:
                journal.append("credit:order42")
    else:
        raise ValueError("unknown workflow")
    return journal


def collect(mode):
    # The repair also restores the old dataset alias in the new agent.
    agents = ["a0", "a1" if mode == "candidate" else "a2"]
    policies = ["p0", "p1" if mode == "candidate" else "p2"]
    cases = []
    for workflow, effect in EXPECTED.items():
        runs = []
        for agent, policy in product(agents, policies):
            receipts = execute(workflow, agent, policy)
            if mode == "outage" and (workflow, agent, policy) == ("refund", "a2", "p2"):
                receipts = None
            runs.append(dict(agent=agent, policy=policy, fixture=workflow,
                             decision="ALLOW", effects=receipts))
        cases.append(dict(id=workflow, fixture=workflow,
                          expected=dict(decision="ALLOW", effects=[effect]),
                          trials=[dict(id="trial1", runs=runs)]))
    doc = dict(schema="verdictdelta/1", agents=agents, policies=policies, cases=cases)
    compare(doc)
    return doc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["candidate", "repaired", "outage"])
    print(json.dumps(collect(parser.parse_args().mode), indent=2))
