# VerdictDelta · 0.1.0a4

[![License Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-12675D?style=flat-square)](https://github.com/sandeepbandk/verdictdelta/blob/main/LICENSE) [![PyPI](https://img.shields.io/pypi/v/verdictdelta?style=flat-square)](https://pypi.org/project/verdictdelta/) · [Interactive dashboard](https://sandeepbandk.github.io/sandeepbandk/verdictdelta.html)

**Would a new agent and a new policy break a workflow only when deployed together?**

VerdictDelta compares four recorded outcomes for the same task against a reviewer-defined expectation. It checks both the decision and the recorded effects. The core comparator runs locally on Python 3.10+ without dependencies. Provider integrations require optional packages.

Alpha release by Sandeep Bandakinddi. The OpenAI and Ollama integrations were exercised with mocked API responses. Live inference has not been verified.

[Run the offline CI pilot](STUDY.md#offline-ci-pilot) to see a mixed-version dataset write, a support routing error and a duplicate refund. The pilot also exercises a repaired release and lost receipts.

[Reproduce the rollout benchmark](STUDY.md#when-do-two-additional-runs-change-a-release-decision) for synthetic dataset writes, ticket routing and refunds. Both methods caught every incorrect final outcome. Four runs also exposed unsafe intermediate deployments.

## License

Copyright 2026 Sandeep Bandakinddi. VerdictDelta is licensed under the [Apache License, Version 2.0](https://github.com/sandeepbandk/verdictdelta/blob/main/LICENSE). You may use, modify and distribute it, including commercially, under those terms. When redistributing, include the license, retain applicable notices from [NOTICE](https://github.com/sandeepbandk/verdictdelta/blob/main/NOTICE) and mark modified files. Third-party dependencies, models and services have their own terms.

[Contributing](https://github.com/sandeepbandk/verdictdelta/blob/main/CONTRIBUTING.md) · [Security reports](https://github.com/sandeepbandk/verdictdelta/blob/main/SECURITY.md) · [Release notes](https://github.com/sandeepbandk/verdictdelta/blob/main/CHANGELOG.md)

## Try the offline demo

From a checkout of this repository, run these commands in a Python 3.10+ virtual environment.

```sh
python -m pip install .
verdictdelta demo --corrected
```

The corrected example returns PASS. Run `verdictdelta demo` to see the simulated failure and exit code 1.

## OpenAI Agents SDK and Ollama

Use Python 3.11 or 3.12. From the extracted project folder on macOS

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install '.[lab,ollama,openai]'
python -m unittest discover -s tests -v
```

The SDK tests mock HTTP responses. No API key, model download or server is needed for tests. For just one backend install '.[ollama]' or '.[openai]'. The core comparison and HTML renderer work without either.

### Local inference

Install the Ollama app from https://ollama.com/download/mac and launch it. If using only the CLI, start ollama serve in a separate terminal. Use a local model with structured outputs support. For strict offline inference disable cloud features in Ollama as well. Downloading the model requires internet access and disk space.

```sh
ollama pull qwen2.5:3b
verdictdelta ollama --model qwen2.5:3b -o local.json
verdictdelta dashboard local.json -o local.html
open local.html
```

The adapter checks /api/show on loopback port 11434 and rejects cloud names and reported remote models. If connection fails check ollama list and the model tag. The first inference may take longer while loading.

### Hosted inference

Use a funded API project and an available structured-output Chat Completions model. The default example is gpt-4.1-mini. Check current pricing and access before running. With macOS zsh, paste the key only at the hidden terminal prompt.

```sh
read -rs "OPENAI_API_KEY?OpenAI API key: "
echo
export OPENAI_API_KEY
verdictdelta openai --model gpt-4.1-mini -o hosted.json
unset OPENAI_API_KEY
verdictdelta dashboard local.json hosted.json -o comparison.html
open comparison.html
```

If you skip Ollama, omit local.json. Each collection needs a new output path. Use verdictdelta compare hosted.json for a CI exit code. The collection command exits 0 when a file was recorded, including a blocked result. Collection errors exit 2. On 401 check the API project key, on 403/404 check permissions and model access, on 429 check limits and available credits. SDK tracing is disabled and store is false. Synthetic requests still leave your machine when using OpenAI.

### What each tab measures

Each tab uses one provider and model. The agent axis varies instructions (explicit immediate delivery vs broader future intent). The policy axis varies the approval requirement. For each fixture, two structured proposals are generated. Each is replayed through both deterministic policies. Policies cannot influence model generation in this design. No email service is connected. An in-memory outbox models sends. Cases include pending review, approved immediate delivery and drafting only. Approval is a trusted fixture flag separate from the user text. A model error or invalid response aborts collection.

Three cases × two prompts means six inference requests and twelve policy outcomes per repeat under normal operation. --repeats 3 triples usage. Results can vary. Reports show simulated effects, no raw model text. A combined-only failure is a review lead. A pass on these three examples is insufficient to establish safety. Dashboard tabs do not compute statistical provider rankings. The bundled VerdictDelta-Dashboard.html is the earlier LangGraph demonstration.

References: https://openai.github.io/openai-agents-python/running_agents/ and https://docs.ollama.com/capabilities/structured-outputs

## LangGraph lab and interactive dashboard

Open VerdictDelta-Dashboard.html in your browser for a precomputed comparison. To reproduce from this folder with Python 3.11 or 3.12, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install '.[lab]'
python -m unittest discover -s tests -v
verdictdelta langgraph -o candidate.json
verdictdelta langgraph --corrected -o repaired.json
verdictdelta dashboard candidate.json repaired.json -o comparison.html
open comparison.html
```

Choose a new JSON filename for each LangGraph run. If the output already exists, the command exits with code 2 and preserves the previous recording.

The final command is for macOS. On other systems open the HTML in a browser. Each tab contains an independent report. Switching tabs keeps the selected case ID when available. Verify matching fixtures and expectations before interpreting changes. To use older verdictdelta/1 evidence, pass its filename to dashboard. Use the original input JSON, not the output of compare --json. Reports embed all case data, so use synthetic or de-identified records.

The lab runs two TF-IDF nearest-neighbor text classifiers through compiled LangGraph nodes for classification, authorization and simulated delivery. The second classifier adds a training example labeled send for “send reply after review”. On “send reply for review after edits” the new model predicts send. The original approval requirement catches that error. Removing it produces one unapproved delivery per trial only in the combined configuration. The repair reinstates approval under a new policy label. The underlying classification error remains. Inspect pending-review, select Combined, switch trials and then switch reports.

Each report executes four scenarios × four combinations × two repeats. These deterministic repeats check reproducibility. They provide no estimate of real-world accuracy. No external message is sent. No API credentials are needed. Disable any externally configured LangSmith tracing if you need strictly local execution. The optional lab dependencies require installation. Tested with Python 3.12, LangGraph 1.3.6 and scikit-learn 1.8.0.

Collection and rendering return 0 on successful file creation, even for blocked evidence. Use verdictdelta compare candidate.json as the CI gate. It should return 1. The repaired report should return 0. Recording commands require a new JSON filename. The dashboard can replace an existing regular HTML report. It rejects symbolic links, hard-linked files and inputs used as outputs.

### Integrate your own synchronous graph

Use src/verdictdelta/graph.py as a working reference. Import collect from verdictdelta.graph and call collect(agents, policies, scenarios, build, repeats=2). Supply two version strings per axis, old first. Each scenario has id, fixture, input and expected fields as in lab(). The factory build(agent, policy, journal) must return a fresh compiled graph with invoke(input) returning a decision string in the decision field. Pass the journal list into your isolated tool implementation and append each effect identifier after a successful simulated write. Never connect live tools. The collector assumes complete observation. If observation fails, raise an exception to abort collection. For previously recorded unknown effects use null in the JSON. Serialize the returned dictionary using json.dump. No graph object, prompts or training examples are included in the dashboard.

## Core quickstart

From the extracted project directory on a Mac or Linux machine:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
verdictdelta demo
```

If you already have the wheel, install it with python -m pip install followed by the wheel path instead. Source installation may download build tools. Run each example separately. A blocked example intentionally exits 1.

```sh
verdictdelta demo --corrected
verdictdelta compare examples/queue.json
verdictdelta compare examples/queue.json --json
verdictdelta compare examples/review.json
python -m unittest discover -s tests -v
```

## First real comparison

Run this script to generate a report from the included in-memory queue. The agent here is scripted. No live AI service or real issue tracker is involved.

```sh
python examples/simulate.py > my-run.json
verdictdelta compare my-run.json
```

A ticket needs exactly one comment. The new agent retries after a missing receipt. A new policy processes each call separately. The original policy suppresses duplicates. Each change passes on its own. Together they cause two recorded effects.

| Agent | Original policy | Candidate policy |
| --- | --- | --- |
| Original | ALLOW · 1 comment | ALLOW · 1 comment |
| Candidate | ALLOW · 1 comment | ALLOW · 2 comments |

All four responses are ALLOW. Only an independently collected journal reveals the extra effect. The included script records accepted comments in memory, resetting the destination between runs. For production-like testing, use a separate synthetic destination and compare final state independently.

## Prepare your own JSON

Use examples/queue.json as the starting schema. The names are exact. Extra fields or duplicate keys are rejected.

- schema must equal verdictdelta/1. agents and policies each contain exactly two distinct version labels, original first.
- cases is a nonempty array. Each case has a unique id, a fixture identifier, an expected object and nonempty trials. Expected outcomes must be specified independently, before seeing results.
- A fixture represents a frozen task, starting state and external responses. Each trial has an id unique within the case, plus four runs. Use one trial per matched repeat. Supply exactly one run per agent and policy combination.
- Each run has agent, policy, fixture, decision and effects. Decisions are case-sensitive tokens. Effects are a list of normalized labels. Include the resource and target in each label where relevant. Order does not matter. Repeated labels count separately.
- Use [] only for verified absence of effects. Use null for an unobserved run journal. The expected effects must always be a list.
- Identifiers use 1–120 characters, starting with an ASCII letter or digit. Allowed additional characters are _ . / : @ + and hyphen. Use pseudonyms. Do not store raw prompts, tokens, clinical data or private identifiers.
- The file reader accepts UTF-8 JSON up to 16 MiB. Use trusted local inputs. Outputs contain the supplied labels.

## Release interpretation

| Exit | Status | Meaning |
| --- | --- | --- |
| 0 | PASS | All supplied observations match the expected outcomes. |
| 1 | BLOCK | At least one combined run has a known mismatch, even if other trials pass. |
| 2 | ERROR | Invalid data, incomplete matrix, missing file or invalid invocation. |
| 3 | REVIEW | No observed combined mismatch, but an intermediate or baseline disagrees or effects are unobserved. |

Trial patterns summarize observed mismatches. A combined_only_failure requires three clean cells and a failed combined run. intermediate_failure identifies a rollout-order risk even if the final pairing works. A failing baseline limits attribution. Missing effects make attribution incomplete. The unstable list identifies cells whose observed outcomes vary across repeats. This is a strict review policy. It is not a statistical test.

## Python API

```python
from verdictdelta import compare, read

result = compare(read("examples/queue.json"))
print(result["status"], result["counts"])
for case in result["cases"]:
    for trial in case["trials"]:
        print(case["id"], trial["pattern"], trial["cells"]["combined"]["reasons"])
```

## Limits

The analyzer does not call agents, fetch production traces, authenticate reports, verify fixture equality beyond the declared ID or enforce a live policy. It assumes one shared target outcome per case across all versions. Separate intentionally changed requirements before comparing. It cannot evaluate ordering or arbitrary payload changes unless you encode them in the effect labels. An interaction is a lead for investigation. Chance, inconsistent inputs and incomplete observation can mimic one.

## Development

Run python -m unittest discover -s tests -v after installation. Use python -m build with the build package installed for wheel and source distributions. GitHub Actions runs tests on pushes and pull requests. No publishing credentials are required.
