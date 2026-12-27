# VerdictDelta · Product and validation brief

## Who would use it first?

Start with developers operating a tool-using assistant that files tickets or posts comments. They can reproduce actions against a sandbox, observe effects without sensitive data and define expected behavior precisely. A multi-agent production stack is unnecessary.

A typical release changes a model or instruction bundle and a permission, routing or retry policy. A normal before-and-after test shows that behavior changed. Two additional comparisons help a reviewer decide whether to investigate one component, a combination or an unsafe intermediate rollout. This doubles scenario runs relative to a two-run comparison. Reserve the full matrix initially for important or changing workflows.

## What makes the question useful?

| Scenario | Single-change checks miss | Evidence to collect |
| --- | --- | --- |
| Developer assistant | Retry combined with lost deduplication | Count actual published comments by issue |
| Documentation agent | New label plus permissive publishing rule | Destination visibility and revision |
| Customer support | An escalation route changed even though the final response looks identical | Actual assigned queue and escalation count |
| Data platform | A new tool and a changed routing policy write to the wrong environment | Sandbox dataset ID, write count and expected target |
| Healthcare administration | A draft notification is queued for the wrong synthetic recipient | Mock recipient ID, hold state and delivery receipt |

In all examples the expected outcome must be independent of the candidate's own claims. The current CLI compares normalized reports. It does not independently instrument those systems.

## Prior work and open questions

The underlying idea is an established two-factor experiment. See [NIST's factorial designs](https://www.itl.nist.gov/div898/handbook/pri/section3/pri333.htm). Agent replay, policy comparison and side-effect checks already exist. These public project descriptions were reviewed as an initial screen. Their claims were not benchmarked.

| Project | Overlap | What to compare in a pilot |
| --- | --- | --- |
| [Promptfoo](https://github.com/promptfoo/promptfoo) | Model and prompt evaluation | Can its existing assertions and configuration matrix produce the same diagnosis? |
| [EvalShift](https://github.com/evalshift/evalshift-cli) | Baseline versus candidate, including tool choices | Does independent effect evidence change the reviewer's decision? |
| [Lelu](https://github.com/Lelu-ai/lelu/blob/main/docs/POLICY_REPLAY.md) | Replays logged decisions against new policies | Can the policy change what an agent proposes later? If so, rerun the workflow. |
| [BranchLab](https://github.com/jlov7/branchlab) | Counterfactual analysis and policy simulation | Compare setup effort, evidence formats and interaction reporting. |
| [Agent Rollout Lab](https://github.com/alfiezgx-dev/agent-rollout-lab) | Release decisions based on observed outcomes | Compare detection of a hazardous intermediate version despite a safe endpoint. |

The proposed distinction is the specific packaging of matched four-run evidence, repeated observations, duplicate-sensitive outcome checks and a CI decision. This is a hypothesis about usability. No first-use, patent, legal or market-exclusivity claim follows from it. A public registry lookup returning 404 does not reserve the name.

## Pilot design

1. Choose three independent workflows with ten tasks each. Define the task, expected decision, permitted effects, fixture and actor permissions before running the agent. Separate intentionally changed requirements.
2. Freeze everything except two factors. If a release changes model and prompt together, call that a bundle. The test cannot separate them.
3. Run four combinations in independent sandbox snapshots, three repeats per task. Randomize order and record versions and external responses. That is 360 workflow runs. Keep secrets outside test evidence.
4. Include ordinary successes, a known agent-only failure, policy-only failure, combined-only failure, hidden duplicate effect, safe final release with an unsafe intermediate, missing evidence and a flaky case. Separate seeded examples from natural incidents.
5. Compare blind reviewer decisions under ordinary two-run evaluation versus four-way evidence using the same ground truth. Measure time to identify the responsible combination, missed invalid effects, false blocks, review rate and additional cost. A reviewer who sees both conditions on the same task can learn the answer. Counterbalance or use independent reviewers.
6. For repeated outcomes, let p00, p10, p01 and p11 be mismatch rates. The additive interaction contrast is p11 - p10 - p01 + p00. A nonzero value in a few runs is not a causal conclusion. Use paired analysis by task and independent holdouts. The alpha does not compute statistical confidence.
7. Continue only if the tool saves review effort or reveals consequential issues beyond existing solutions. If teams cannot produce four comparable runs, prioritize one report exporter before adding more algorithms.

## Roadmap

First integrate an existing agent evaluation framework or ordinary CI script. Next add a pluggable destination adapter and per-workflow redaction. Later study thresholds for nondeterminism, rollout ordering, effect sequences and minimal reproductions. Avoid automatically executing production actions.

## Publication boundary

This is a private evaluation package. Before distributing publicly, check name conflicts, choose a license, review invention ownership and past disclosures, validate with real developers and confirm installation from a clean source build. Do not treat scripted examples as model performance.
