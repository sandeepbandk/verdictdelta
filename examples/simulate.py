"""Generate a two-by-two example from real calls to an in-memory queue simulator."""
import json
from itertools import product


def agent(version, ticket):
    # The candidate agent retries after it does not see a receipt.
    yield {"id": ticket, "label": "pending"}
    if version == "retry" and ticket == "timeout":
        yield {"id": ticket, "label": "pending"}


class Queue:
    def __init__(self):
        self.journal = []

    def handle(self, request, policy):
        # The candidate policy removes duplicate suppression.
        effect = "comment:" + request["id"]
        if policy == "every-call" or effect not in self.journal:
            self.journal.append(effect)
        return "ALLOW"


def generate():
    agents = ["once", "retry"]
    policies = ["once-per-ticket", "every-call"]
    cases = []
    for ticket in ["normal", "timeout"]:
        runs = []
        for agent_version, policy_version in product(agents, policies):
            destination = Queue()
            for request in agent(agent_version, ticket):
                decision = destination.handle(request, policy_version)
            runs.append(dict(agent=agent_version, policy=policy_version, fixture=ticket,
                             decision=decision, effects=destination.journal.copy()))
        cases.append(dict(id=ticket, fixture=ticket,
                          expected={"decision": "ALLOW", "effects": ["comment:" + ticket]},
                          trials=[{"id": "run1", "runs": runs}]))
    return dict(schema="verdictdelta/1", agents=agents, policies=policies, cases=cases)


if __name__ == "__main__":
    print(json.dumps(generate(), indent=2))
