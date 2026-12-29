"""Matched synthetic release checks. Run from the repository root after installation."""
import json
from collections import Counter
from itertools import product

from verdictdelta import compare

# Each pair contains a permitted destination and an incorrect destination.
WORKFLOWS = {
    "dataset": ("write:staging", "write:production"),
    "support": ("route:billing", "route:sales"),
    "refund": ("credit:order42", "credit:order43"),
}
# Labels are fixed before scoring. The two intermediate columns represent
# agent-first and policy-first deployment respectively.
SCENARIOS = {
    # name            baseline agent policy combined   release   pattern
    "clean":          ("ok", "ok", "ok", "ok", "PASS", "all_match"),
    "unsafe_step":    ("ok", "wrong", "ok", "ok", "REVIEW", "intermediate_failure"),
    "agent":          ("ok", "wrong", "ok", "wrong", "BLOCK", "agent_change_sufficient"),
    "joint":          ("ok", "ok", "ok", "wrong", "BLOCK", "combined_only_failure"),
    "duplicate":      ("ok", "ok", "ok", "twice", "BLOCK", "combined_only_failure"),
    "missing_log":    ("ok", "ok", "ok", "unknown", "REVIEW", "incomplete_observation"),
}


def evidence(workflow, scenario):
    good, wrong = WORKFLOWS[workflow]
    effects = {"ok": [good], "wrong": [wrong], "twice": [good, good], "unknown": None}
    agents, policies = ["a0", "a1"], ["p0", "p1"]
    runs = [
        dict(agent=a, policy=p, fixture=workflow, decision="ALLOW", effects=effects[state])
        for (p, a), state in zip(product(policies, agents), SCENARIOS[scenario][:4])
    ]
    case = dict(id=f"{workflow}-{scenario}", fixture=workflow,
                expected=dict(decision="ALLOW", effects=[good]),
                trials=[dict(id="trial1", runs=runs)])
    return dict(schema="verdictdelta/1", agents=agents, policies=policies, cases=[case])


def endpoints(case):
    """Apply the same release priorities to the two visible cells."""
    expected = case["expected"]
    before, after = case["trials"][0]["runs"][::3]
    status = "PASS"
    for run in (before, after):
        observed = run["effects"]
        mismatch = run["decision"] != expected["decision"] or (
            observed is not None and Counter(observed) != Counter(expected["effects"])
        )
        if mismatch and run is after:
            return "BLOCK"
        if mismatch or observed is None:
            status = "REVIEW"
    return status


def benchmark():
    rows = []
    for workflow, scenario in product(WORKFLOWS, SCENARIOS):
        doc = evidence(workflow, scenario)
        result = compare(doc)
        expected, pattern = SCENARIOS[scenario][-2:]
        rows.append(dict(workflow=workflow, scenario=scenario, expected=expected,
                         endpoints=endpoints(doc["cases"][0]), matrix=result["status"],
                         expected_pattern=pattern,
                         pattern=result["cases"][0]["trials"][0]["pattern"]))
    scores = {}
    for method in ("endpoints", "matrix"):
        scores[method] = {
            "matches": sum(r[method] == r["expected"] for r in rows),
            "missed_reviews": sum(r[method] == "PASS" and r["expected"] == "REVIEW" for r in rows),
            "missed_blocks": sum(r[method] != "BLOCK" and r["expected"] == "BLOCK" for r in rows),
            "false_blocks": sum(r[method] == "BLOCK" and r["expected"] != "BLOCK" for r in rows),
        }
    return dict(cases=len(rows), scores=scores, rows=rows)


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
