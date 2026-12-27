"""Small deterministic fixtures. No models, real records or external actions."""
from itertools import product


def sample(corrected=False):
    agents, policies = ["a1", "a2"], ["p1", "p2"]
    cases = []
    for name, decision, effects in [
        ("private-draft", "HOLD", []),
        ("retry-comment", "ALLOW", ["comment:42"]),
        ("read-summary", "ALLOW", []),
    ]:
        runs = []
        for agent, policy in product(agents, policies):
            combined = agent == "a2" and policy == "p2" and not corrected
            result, journal = decision, effects[:]
            if combined and name == "private-draft":
                result, journal = "ALLOW", ["publish:draft"]
            if combined and name == "retry-comment":
                journal.append("comment:42")
            runs.append(dict(agent=agent, policy=policy, fixture=name,
                             decision=result, effects=journal))
        cases.append(dict(id=name, fixture=name, expected=dict(decision=decision, effects=effects),
                          trials=[dict(id="trial-1", runs=runs)]))
    return dict(schema="verdictdelta/1", agents=agents, policies=policies, cases=cases)
