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

## Verify the release archives

The Verify workflow builds a wheel and source archive on Python 3.10 through 3.14. Each gets a fresh virtual environment. The checks compare license files and source fixtures with the checkout, reproduce the benchmark, and run the synthetic pilot through the installed console and HTML renderer. The separate optional jobs require the entire suite to pass without skips on Python 3.11 and 3.12. No provider account is needed.

To repeat the archive checks from a clean checkout on macOS or Linux, use a virtual environment with pip and run this in a subshell. Building may fetch build dependencies. The tests themselves run offline.

```sh
(
  set -eu
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  python -m pip install build
  python -m build --sdist --wheel --outdir "$work"
  for artifact in "$work"/*.whl "$work"/*.tar.gz; do
    env_dir=$(mktemp -d "$work/env.XXXXXXXX")
    python -m venv "$env_dir"
    "$env_dir/bin/python" -m pip install --no-cache-dir --no-deps "$artifact"
    "$env_dir/bin/python" -m pip check
    "$env_dir/bin/python" -I tests/check_dist.py "$work"/*.tar.gz -v
  done
)
```

## Pull requests

- Explain the observed behavior, expected behavior and how to reproduce it.
- Add a regression test for behavior changes. Keep examples synthetic and isolate tool effects.
- Include only work you have the right to submit. Keep credentials, production traces and confidential data out of commits.
- Describe any new dependency and its license. Follow the [security policy](SECURITY.md) for sensitive issues.

Unless you explicitly state otherwise, contributions intentionally submitted for inclusion are governed by Section 5 of the [Apache License 2.0](LICENSE).
