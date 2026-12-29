---
name: ai-qa-agent
description: UI test automation framework powered by Python 3.11+, pytest, Playwright, and Google Gemini for test generation, failure triage, self-healing, and Jenkins CI/CD.
---

# AI QA Agent

Generates, executes, triages, and self-heals `pytest` + Playwright UI tests using Google Gemini, with optional Jenkins CI/CD pipelines (`Jenkinsfile.generate-run` and `Jenkinsfile.heal`).

## Prerequisites

- Python 3.11+
- `uv` or `pip`
- Playwright Chromium browser binaries
- `GEMINI_API_KEY` environment variable (do not store secrets inside the skill or commit `.env`)

## Commands

- Generate tests:
  `.venv/bin/python generate_test.py --url "<URL>" --scenario "<SCENARIO>" --tests-count 2 --test-names "test_one | test_two" --tests-dir tests`
- Run tests and capture log:
  `mkdir -p reports && .venv/bin/pytest tests --ignore=generate_test.py 2>&1 | tee reports/pytest.log`
- Analyze failures (exits `0` if no `FAILED`/`ERROR`):
  `.venv/bin/python analyze_failure.py --log reports/pytest.log`
- Heal failing tests while preserving passing ones:
  `.venv/bin/python fix_test.py --log reports/pytest.log --tests-dir tests`

## Configuration

- `GEMINI_API_KEY` (required)
- `GEMINI_MODEL` (default: `gemini-3.5-flash-lite`)
- `GEMINI_FALLBACK_MODELS` (default: `gemini-3.5-flash,gemini-2.5-flash-lite`)

## Guardrails

- Validate generated and healed Python code with `ast.parse` and normalize Playwright `Page` fixtures.
- Never include `.env`, API keys, tokens, or internal credentials in archives or commits.
- In Jenkins, skip healing when `SOURCE_RESULT == 'SUCCESS'`; keep `analyze_failure.py` non-blocking via `warnError`.