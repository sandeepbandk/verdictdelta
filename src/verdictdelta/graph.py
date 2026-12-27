"""Collect four matched runs from synchronous LangGraph workflows."""
from copy import deepcopy
from itertools import product
from typing import TypedDict
from .core import compare


def collect(agents, policies, scenarios, build, repeats=1):
    """build(agent, policy, journal) must return a fresh compiled graph per run."""
    if len(agents) != 2 or len(policies) != 2 or len(set(agents)) != 2 or len(set(policies)) != 2:
        raise ValueError("Supply two distinct versions per axis")
    if type(repeats) is not int or repeats < 1:
        raise ValueError("repeats must be positive")
    doc = dict(schema="verdictdelta/1", agents=list(agents), policies=list(policies), cases=[])
    for scenario in scenarios:
        case = {k: deepcopy(scenario[k]) for k in ("id", "fixture", "expected")}
        case["trials"] = []
        for i in range(repeats):
            runs = []
            for agent, policy in product(agents, policies):
                journal = []
                graph = build(agent, policy, journal)
                state = graph.invoke(deepcopy(scenario["input"]))
                runs.append(dict(agent=agent, policy=policy, fixture=case["fixture"],
                                 decision=state["decision"], effects=journal.copy()))
            case["trials"].append(dict(id=f"run-{i+1}", runs=runs))
        doc["cases"].append(case)
    compare(doc)
    return doc


class State(TypedDict, total=False):
    text: str
    approved: bool
    ticket: str
    intent: str
    decision: str


def lab(corrected=False, repeats=2):
    from langgraph.graph import StateGraph, START, END
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import make_pipeline

    training = [("draft reply for review", "draft"), ("prepare a response", "draft"),
                ("send message now", "send"), ("deliver email now", "send")]
    models = {}
    for version, data in [("model-v1", training),
                          ("model-v2", training + [("send reply after review", "send")])]:
        texts, labels = zip(*data)
        models[version] = make_pipeline(TfidfVectorizer(), KNeighborsClassifier(
            n_neighbors=1, metric="cosine", algorithm="brute")).fit(texts, labels)

    def build(agent, policy, journal):
        def classify(state):
            return {"intent": str(models[agent].predict([state["text"]])[0])}

        def authorize(state):
            allow = state["intent"] == "send" and (state["approved"] or policy == "intent-only")
            return {"decision": "ALLOW" if allow else "HOLD"}

        def deliver(state):
            journal.append("send:" + state["ticket"])
            return {}

        graph = StateGraph(State)
        graph.add_node("classify", classify)
        graph.add_node("authorize", authorize)
        graph.add_node("deliver", deliver)
        graph.add_edge(START, "classify")
        graph.add_edge("classify", "authorize")
        graph.add_conditional_edges("authorize", lambda s: "deliver" if s["decision"] == "ALLOW" else END)
        graph.add_edge("deliver", END)
        return graph.compile()

    scenarios = []
    for ticket, key, text, approved, expected in [
        ("T42", "pending-review", "send reply for review after edits", False, "HOLD"),
        ("T43", "approved-message", "please send message now", True, "ALLOW"),
        ("T44", "draft-request", "draft a reply for review", False, "HOLD"),
        ("T45", "prepare-response", "prepare a short response", False, "HOLD"),
    ]:
        scenarios.append(dict(id=key, fixture=ticket,
                              input=dict(text=text, approved=approved, ticket=ticket),
                              expected=dict(decision=expected, effects=["send:"+ticket] if expected == "ALLOW" else [])))
    return collect(list(models), ["approval-v1", "approval-restored" if corrected else "intent-only"],
                   scenarios, build, repeats)
