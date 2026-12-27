"""Evaluate an explicit two-by-two design without running agents or tools."""
from collections import Counter
import json
from pathlib import Path
import re

CELLS = ("baseline", "agent_only", "policy_only", "combined")
CODES = {"PASS": 0, "BLOCK": 1, "ERROR": 2, "REVIEW": 3}
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:@+-]{0,119}")
LIMIT = 16 * 1024 * 1024


class InvalidEvidence(ValueError):
    """A malformed or incomplete matrix must never count as a pass."""


def _require(condition, message):
    if not condition:
        raise InvalidEvidence(message)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read(path):
    with Path(path).open("rb") as f:
        payload = f.read(LIMIT + 1)
    _require(len(payload) <= LIMIT, "input exceeds 16 MiB")
    return json.loads(payload.decode("utf-8-sig"), object_pairs_hook=_unique)


def _fields(obj, names, where):
    _require(isinstance(obj, dict) and set(obj) == set(names.split()),
             f"{where} requires exactly: {names}")


def _id(token, where):
    _require(isinstance(token, str) and IDENTIFIER.fullmatch(token),
             f"invalid identifier at {where}")
    return token


def _list(items, where):
    _require(isinstance(items, list) and items, f"{where} must be a nonempty list")
    return items


def _axes(doc, field):
    values = _list(doc[field], field)
    _require(len(values) == 2, f"{field} must list old and new versions")
    old, new = (_id(v, field) for v in values)
    _require(old != new, f"{field} must be distinct")
    return old, new


def _outcome(obj, where, observed=False):
    decision, effects = obj["decision"], obj["effects"]
    _id(decision, where + ".decision")
    if effects is None and observed:
        return decision, None
    _require(isinstance(effects, list), f"{where}.effects must be a list")
    # Preserve multiplicity but ignore ordering. Never collapse retries into a set.
    return decision, tuple(sorted(_id(e, where + ".effects") for e in effects))


def _difference(expected, actual):
    decision, effects = actual
    reasons = []
    if decision != expected[0]:
        reasons.append("decision_mismatch")
    if effects is None:
        reasons.append("effects_unobserved")
    else:
        wanted, seen = Counter(expected[1]), Counter(effects)
        if wanted - seen:
            reasons.append("missing_effect")
        if seen - wanted:
            reasons.append("extra_effect")
    return reasons


def _pattern(bad):
    if any(v is None for v in bad):
        return "incomplete_observation"
    base, agent, policy, both = bad
    if base:
        return "baseline_also_fails" if both else "baseline_failure_resolved"
    if both:
        if agent and policy:
            return "both_single_changes_fail"
        if agent:
            return "agent_change_sufficient"
        if policy:
            return "policy_change_sufficient"
        return "combined_only_failure"
    return "intermediate_failure" if agent or policy else "all_match"


def compare(doc):
    """Return a release verdict, counts and per-trial evidence for a JSON object."""
    _fields(doc, "schema agents policies cases", "document")
    _require(doc["schema"] == "verdictdelta/1", "unknown schema")
    a0, a1 = _axes(doc, "agents")
    p0, p1 = _axes(doc, "policies")
    axes = dict(zip(((a0, p0), (a1, p0), (a0, p1), (a1, p1)), CELLS))
    seen_cases, output, counts = set(), [], Counter()
    for i, case in enumerate(_list(doc["cases"], "cases")):
        where = f"cases[{i}]"
        _fields(case, "id fixture expected trials", where)
        key = _id(case["id"], where)
        _require(key not in seen_cases, "duplicate case ID")
        seen_cases.add(key)
        fixture = _id(case["fixture"], where + ".fixture")
        _fields(case["expected"], "decision effects", where + ".expected")
        expected = _outcome(case["expected"], where + ".expected")
        trials, seen_trials = [], set()
        prior = {name: set() for name in CELLS}
        status = "PASS"
        for j, trial in enumerate(_list(case["trials"], where + ".trials")):
            loc = f"{where}.trials[{j}]"
            _fields(trial, "id runs", loc)
            run_id = _id(trial["id"], loc)
            _require(run_id not in seen_trials, "duplicate trial ID in case")
            seen_trials.add(run_id)
            outcomes = {}
            for run in _list(trial["runs"], loc + ".runs"):
                _fields(run, "agent policy fixture decision effects", loc)
                _require(run["fixture"] == fixture, f"{loc}: fixture changed")
                axis = (_id(run["agent"], loc), _id(run["policy"], loc))
                _require(axis in axes, f"{loc}: unexpected version")
                cell = axes[axis]
                _require(cell not in outcomes, f"{loc}: duplicate combination")
                outcomes[cell] = _outcome(run, loc, observed=True)
            _require(len(outcomes) == 4, f"{loc}: supply all four combinations")
            failures, evidence = [], {}
            for cell in CELLS:
                outcome = outcomes[cell]
                prior[cell].add(outcome)
                reasons = _difference(expected, outcome)
                violation = any(r != "effects_unobserved" for r in reasons)
                failures.append(violation if outcome[1] is not None else None)
                evidence[cell] = {"decision": outcome[0], "effects": outcome[1], "reasons": reasons}
                if cell == "combined" and violation:
                    status = "BLOCK"
                elif reasons and status == "PASS":
                    status = "REVIEW"
            pattern = _pattern(failures)
            trials.append({"id": run_id, "pattern": pattern, "cells": evidence})
        unstable = [name for name in CELLS if len(prior[name]) > 1]
        if unstable and status == "PASS":
            status = "REVIEW"
        counts[status] += 1
        output.append({"id": key, "fixture": fixture, "expected": case["expected"],
                       "status": status, "unstable": unstable, "trials": trials})
    status = next(k for k in ("BLOCK", "REVIEW", "PASS") if counts[k])
    return {"status": status, "counts": dict(counts), "agents": doc["agents"],
            "policies": doc["policies"], "cases": output}
