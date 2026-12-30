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

## When do two additional runs change a release decision?

**Question.** A release changes both an agent and a policy. If either component can deploy first, can a team identify unsafe intermediate states from the old and new endpoints alone?

**Hypotheses for this fixture set.** H1 predicts identical final-failure detection and false blocks because both rules inspect the same final cell. H2 predicts fewer missed reviews with four runs when only an intermediate fails. H3 predicts that the matrix distinguishes agent-sufficient from combined-only mismatches despite identical endpoints. These are retrospective checks of the decision rules, without preregistration or independent sampling.

**Design.** [The benchmark](examples/benchmark.py) constructs six scenarios for each of three workflows. A dataset write must land in staging, a support ticket must reach billing and a refund must credit the intended order exactly once. All decisions say ALLOW. Only the recorded effects vary. All examples are synthetic and make no external calls.

Each row below represents three cases. The baseline always matches the expectation. Both methods check the same expected decision and effect multiplicities. The endpoint method sees the baseline and final pairing. VerdictDelta also sees each change in isolation. The labels assume that either intermediate version could receive traffic.

| Seeded outcome | Required action | Endpoints | Four runs |
| --- | --- | --- | --- |
| All cells correct | PASS | PASS | PASS |
| Wrong destination during agent-first rollout only | REVIEW | PASS | REVIEW |
| Wrong destination with new agent under either policy | BLOCK | BLOCK | BLOCK |
| Wrong destination only with both changes | BLOCK | BLOCK | BLOCK |
| Duplicate effect only with both changes | BLOCK | BLOCK | BLOCK |
| Final effect log unavailable | REVIEW | REVIEW | REVIEW |

**Reproduction.** From the checkout root with Python 3.10 or later, run the following in a POSIX shell. Preserve the revision, Python version and output together.

```sh
git rev-parse HEAD
python --version
PYTHONPATH=src python examples/benchmark.py > results.json
diff -u examples/benchmark-v1.json results.json
PYTHONPATH=src python -m unittest discover -s tests -p test_benchmark.py
```

**Results.** On Python 3.12 the endpoint rule matched 15 of 18 labels and the matrix matched 18 of 18. Both blocked all nine incorrect final outcomes and neither falsely blocked any of the other nine. Both flagged all three missing logs. The difference came entirely from three unsafe intermediate deployments. All 18 matrix pattern labels matched. The endpoint method has no pattern score because it cannot observe the two single-change cells.

[Version 1 results](examples/benchmark-v1.json) include every paired verdict and diagnostic label. Count one REVIEW as one referral and a BLOCK separately. The endpoint rule referred 3/18 cases and the matrix referred 6/18. All three additional referrals were required by the mixed-version policy. These counts measure queue volume only. They give no estimate of reviewer minutes or whether a block takes longer to investigate.

**Why the distinction matters.** Clean and unsafe-step cases have identical endpoints within each workflow. Any rule using only those outcomes must give both the same answer. A conservative rule could review both, at the expense of reviewing the clean case too. Similarly, the agent and joint faults have identical endpoints. Both warrant a block, but the single-change cells tell investigators whether the new agent already fails against the old policy.

**Limits.** These are six designed patterns repeated with three sets of labels. They establish behavior on fixtures, not an estimate of field accuracy. The labels encode the release policy being tested. There are no independent incidents, stochastic trials or reviewer timing data. The fixtures contain 72 cells versus 36 visible to the endpoint rule. Actual runtime, money saved and incident reduction were not measured. A custom four-cell test could discover the same failures.

### Offline CI pilot

Run from a checkout with the package installed. This POSIX job uses a private temporary directory and returns the comparator's exit code. Start with `mode=candidate` for a deliberate failure. Use `repaired` and `outage` to test recovery and missing observations. The repository test suite exercises all three modes through the CLI.

```sh
set -eu
mode=candidate
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python examples/pilot.py "$mode" > "$work/evidence.json"
python -m verdictdelta compare "$work/evidence.json"
```

The [pilot](examples/pilot.py) executes twelve isolated in-memory runs per mode. Only fixed synthetic identifiers, decisions and destination receipts enter evidence. No credentials, user input or external actions are involved. The generator does no redaction of arbitrary inputs. Keep real payloads out of CI and restrict access to any retained reports.

| Mode and fixture | Observed result | Triage |
| --- | --- | --- |
| Candidate dataset | REVIEW, agent alone writes to production | Data owner checks alias compatibility with the old router before rollout or rollback. |
| Candidate support | BLOCK, policy alone and combined route to sales | Routing owner restores the billing mapping. |
| Candidate refund | BLOCK, combined credits twice | Payments owner restores duplicate suppression and replays a timed-out request. |
| Repaired | PASS, exit 0 | Recheck all four cells after restoring the compatible alias, route and retry protection. |
| Outage | REVIEW, exit 3 | Restore the refund journal and recollect. A missing log gives no count of actual credits. |

The candidate job exits 1 because BLOCK takes priority. Invalid evidence exits 2. Treat collection failures as infrastructure failures and stop before comparison. This exercise tests the gate and handoff. It shares a simulator with the receipt collector and cannot establish independent observation or real service reliability. Keep these runs separate from the matched benchmark.

### Company pilot decision

Start with one sandbox workflow where a partial rollout or rollback can expose a mixed version. Record the destination system's receipt separately from the agent's response. Use synthetic identifiers and reset state before each run. Route BLOCK to the release owner, REVIEW to a human who can inspect rollout order and receipt completeness, and ERROR to the evidence producer. A PASS covers only the sampled fixtures.

If the agent-first step fails, test the policy-first path and its rollback before changing deployment order. If deployment is atomic and mixed versions cannot receive traffic, endpoint checks may be sufficient for this risk. Before expanding the pilot, compare against the team's current gate on held-out tasks and agree on acceptable missed failures, added review minutes and compute cost.

## Prior work and open questions

The underlying idea is an established two-factor experiment. See [NIST's factorial designs](https://www.itl.nist.gov/div898/handbook/pri/section3/pri333.htm). Agent replay, policy comparison and side-effect checks already exist. These public project descriptions were reviewed as an initial screen. Their claims were not benchmarked.

Yao, Shinn, Razavi and Narasimhan (2024), [τ-bench, arXiv:2406.12045](https://arxiv.org/abs/2406.12045), compare final database state with an annotated goal and study reliability over repeated trials. Our fixtures instead count destination events, so a repeated write can fail even when final state is unchanged. The factorial layout follows the [NIST/SEMATECH handbook, §5.3.3.3](https://www.itl.nist.gov/div898/handbook/pri/section3/pri333.htm). Neither source validates our rollout rule.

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

### Independent validation protocol

An independent team should freeze a held-out task list, reference outcomes, rollout assumptions and decision thresholds before collecting results. Have two domain reviewers label sandbox receipts independently of tool output and resolve disagreements before scoring. Keep ambiguous cases visible with a reason. Assign different reviewers to each evidence condition for a given task. Mask fault injection and randomize assignments within workflow.

Compare the incumbent gate, matched endpoints and matrix on the same tasks. Include a hand-coded four-cell check with identical release priorities to isolate the value of reporting. For each arm record the task ID, expected and actual action, diagnosed cells, unavailable logs, active review seconds, run count and metered cost. Report missed blocks per required block, false blocks per non-block, missing logs per attempted cell and exact diagnoses per adjudicable task. Report abstentions separately and count them as misses for required diagnoses. Show paired differences in minutes and cost per task. Mark unavailable measurements explicitly.

Aggregate repeats within each task first. Only for independent tasks, bootstrap paired task records within workflow for 95% intervals on differences. Keep related variants together and use descriptive counts alone when independence is unclear. Small samples, shared reviewers and synthetic fault prevalence limit generalization.

Before expanding, require zero additional missed critical blocks, no silent passes on missing receipts, and review time, false blocks and cost within pre-agreed budgets. Require an adjudicated additional catch or measured time saving. Otherwise remain in shadow mode. Independent incidents, reviewer timings and cost records are still outstanding.

## Roadmap

Next add a pluggable destination adapter and per-workflow redaction. Later study thresholds for nondeterminism, rollout ordering, effect sequences and minimal reproductions. Avoid automatically executing production actions.

## Evaluation scope

VerdictDelta is an Apache-2.0 project. The controlled examples illustrate failure patterns. Measuring live model performance requires independent trials with recorded settings and representative tasks.
