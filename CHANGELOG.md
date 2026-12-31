# Release notes

## Unreleased

- Protect evidence from linked dashboard outputs and preserve an existing report if rendering fails.
- Test installed wheels and source archives on Python 3.10–3.14, including licenses, benchmark reproduction and the offline pilot dashboard. Require all optional tests on Python 3.11 and 3.12.
- Exercise the offline CLI gate with synthetic dataset, support and refund receipts, including recovery and missing evidence. Check matched benchmark results against a versioned snapshot.
- Add a reproducible comparison of endpoint and four-run release checks across three synthetic workflows.
- Prevent LangGraph runs from overwriting existing evidence. All three recording commands now validate the comparison before creating the output file.

## 0.1.0a4

- Adopt Apache License 2.0 and include LICENSE and NOTICE in the wheel and source archive.
- Add repository links, contribution guidelines and security reporting instructions.
- Keep the comparison logic, integrations and evidence schema unchanged from 0.1.0a3.

## 0.1.0a3

Added paired policy replay for the OpenAI Agents SDK and Ollama. The published 0.1.0a3 archives carry no license metadata.
