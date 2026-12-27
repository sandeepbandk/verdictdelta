# Contributing to VerdictDelta

Start with a small change, such as a synthetic example of a repeated action or an explanation of a REVIEW result. For a new integration or schema change, open an issue describing the workflow and the outcome you expect.

## Local setup

Use Python 3.11 or 3.12 for the optional integrations. From the repository root on macOS or Linux, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[lab,openai,ollama]'
python -m unittest discover -s tests -v
```

For core work, install with `python -m pip install -e .`. Tests for missing extras will skip. The SDK tests use mocked responses and require no keys.

## Pull requests

- Explain the observed behavior, expected behavior and how to reproduce it.
- Add a regression test for behavior changes. Keep examples synthetic and isolate tool effects.
- Include only work you have the right to submit. Keep credentials, production traces and confidential data out of commits.
- Describe any new dependency and its license. Follow the [security policy](SECURITY.md) for sensitive issues.

Unless you explicitly state otherwise, contributions intentionally submitted for inclusion are governed by Section 5 of the [Apache License 2.0](LICENSE).
