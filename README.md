# AI QA Agent

UI test automation framework powered by **Python 3.11+**, **pytest**, **Playwright**, and **Google Gemini** for scenario-based test generation, failure triage, automated test healing, and Jenkins CI/CD integration.

## Features

- **Test Generation (`generate_test.py`):** Generates runnable `pytest` + Playwright test files with one or more `def test_*` functions from a target URL, scenario description, optional test names, cases, or HTML snippet.
- **Safety & Code Validation:** Sanitizes Playwright imports/fixtures (`Page`, `page: Page`) and validates generated and healed code with `ast.parse` before saving.
- **AI Failure Analysis (`analyze_failure.py`):** Summarizes root cause, flakiness, and suggested fixes from failed `pytest` logs via Google Gemini (skips logs without `FAILED`/`ERROR`).
- **Automated Test Healing (`fix_test.py`):** Identifies the failing test file from a `pytest` log and rewrites it with Gemini while preserving passing tests in the same file.
- **Resilient Gemini Client (`gemini_client.py`):** Centralized structured-output helper with exponential backoff + jitter and automatic model fallback on retryable errors (`429`, `500`, `502`, `503`, `504`, `529`).
- **Jenkins CI/CD (`Jenkinsfile.generate-run`, `Jenkinsfile.heal`):** Split generate-and-run and self-healing pipelines connected via archived artifacts, `CopyArtifact`, and `SOURCE_RESULT`.

## How It Works

```mermaid
flowchart LR
    A["generate_test.py<br/>(URL, scenario, cases)"] --> B["gemini_client.py<br/>(retry + fallback)"]
    B --> C["Sanitize & ast.parse<br/>tests/test_*.py"]
    C --> D["pytest + Playwright<br/>reports/pytest.log"]
    D --> E{"SOURCE_RESULT"}
    E -- "SUCCESS" --> F["heal skips stages<br/>(SUCCESS)"]
    E -- "FAILURE / other" --> G["CopyArtifact<br/>reports/pytest.log + tests"]
    G --> H["analyze_failure.py<br/>(warnError, non-blocking)"]
    H --> I["fix_test.py<br/>(Gemini + ast.parse)"]
    I --> J["Re-run pytest<br/>reports/pytest-healed.log"]
```

1. **Generate:** `generate_test.py` builds a prompt from `--url`, `--scenario`, `--test-names`, `--cases`, and optional `--html`, then calls `gemini_client.generate_structured()` with the `GeneratedTest` Pydantic schema. Before writing to `<tests-dir>/test_*.py`, it normalizes Playwright imports/fixtures (`Page`, `page: Page`) and verifies valid Python syntax with `ast.parse`.
2. **Execute & Archive:** `pytest` runs the test suite and saves output to `reports/pytest.log`. In Jenkins, `Jenkinsfile.generate-run` archives `reports/pytest.log` and test files, then triggers `ai-qa-agent-python-heal` from `post.always` with `SOURCE_JOB`, `SOURCE_BUILD_NUMBER`, `SOURCE_RESULT`, and `TESTS_DIR`.
3. **Resilient Gemini Calls:** `gemini_client.py` disables the SDK's hidden retry loop and handles retries itself: up to 3 attempts per model with exponential backoff + jitter on retryable status codes (`429`, `500`, `502`, `503`, `504`, `529`), then automatically falls back across `GEMINI_MODEL` and `GEMINI_FALLBACK_MODELS`. Non-retryable errors (`400`, `401`, `403`) fail immediately.
4. **Skip or Self-Heal:** In `Jenkinsfile.heal`, if `SOURCE_RESULT == 'SUCCESS'`, all stages are skipped. Otherwise, it copies the upstream artifacts via `CopyArtifact`, runs `analyze_failure.py` (wrapped in `warnError` so a triage failure doesn't block healing), runs `fix_test.py` to locate and rewrite the failing test file (validated via `ast.parse`), and re-runs `pytest` into `reports/pytest-healed.log`.

Both `analyze_failure.py` and `fix_test.py` also check for `FAILED` or `ERROR` markers in the log and exit cleanly with code `0` when nothing failed.

## Project Structure

```text
ai-qa-agent/
├── generate_test.py          # CLI generator for pytest + Playwright tests
├── analyze_failure.py        # AI-powered failure triage script
├── fix_test.py               # AI-powered test self-healing script
├── gemini_client.py          # Shared Gemini helper (retry/backoff & fallback)
├── Jenkinsfile.generate-run  # Jenkins pipeline: generate tests, run pytest, trigger heal
├── Jenkinsfile.heal          # Jenkins pipeline: fetch artifacts, analyze, fix & re-run
├── requirements.txt          # Python dependencies
├── tests/                    # Generated and maintained Playwright test suites
└── README.md
```

## Prerequisites

- Python 3.11+
- [`uv`](https://docs.astral.sh/uv/) (recommended) or `pip`
- A Google Gemini API key (`GEMINI_API_KEY`)

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Goodwin777/ai-qa-agent.git
   cd ai-qa-agent
   ```

2. **Create a virtual environment, install dependencies, and install Chromium:**
   ```bash
   uv venv --python 3.11 .venv
   uv pip install --python .venv/bin/python -r requirements.txt
   .venv/bin/playwright install chromium
   ```
   *(With `pip` instead of `uv`:)*
   ```bash
   python3.11 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   .venv/bin/playwright install chromium
   ```

3. **Configure environment variables** (or place them in a local `.env` file, loaded automatically via `python-dotenv`):
   ```bash
   export GEMINI_API_KEY="your_api_key"
   ```

## Configuration

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | Yes | — | Google Gemini API key |
| `GEMINI_MODEL` | No | `gemini-3.5-flash-lite` | Primary Gemini model |
| `GEMINI_FALLBACK_MODELS` | No | `gemini-3.5-flash,gemini-2.5-flash-lite` | Comma-separated fallback models used when retries are exhausted |

## Usage

**Generate Playwright tests from a scenario:**
```bash
.venv/bin/python generate_test.py \
  --url "https://the-internet.herokuapp.com/login" \
  --scenario "Verify successful login and invalid password error message" \
  --tests-count 2 \
  --test-names "test_login_success | test_login_invalid_password" \
  --tests-dir tests
```
See all flags (`--cases`, `--html`, `--out`, etc.) with `.venv/bin/python generate_test.py --help`.

**Run the test suite:**
```bash
mkdir -p reports
.venv/bin/pytest tests --ignore=generate_test.py 2>&1 | tee reports/pytest.log
```

**Analyze a failed test run:**
```bash
.venv/bin/python analyze_failure.py --log reports/pytest.log
```
Pass `--fail-on-error` to exit with code `1` after printing the report. Also accepts log text via `stdin` when `--log` is omitted.

**Auto-fix a failing test file:**
```bash
.venv/bin/python fix_test.py --log reports/pytest.log --tests-dir tests
```

## Jenkins Pipelines

Both jobs should track the `*/main` branch and have a `GEMINI_API_KEY` secret text credential configured.

- **`ai-qa-agent-python-generate-run` (`Jenkinsfile.generate-run`):**
  1. Sets up `.venv` with `uv` and installs Playwright Chromium.
  2. Runs `generate_test.py` and `pytest`, saving output to `reports/pytest.log`.
  3. Archives `reports/pytest.log` and test files, then triggers `ai-qa-agent-python-heal` from `post.always` with `SOURCE_JOB`, `SOURCE_BUILD_NUMBER`, `SOURCE_RESULT`, and `TESTS_DIR`.

- **`ai-qa-agent-python-heal` (`Jenkinsfile.heal`):**
  - Requires the Jenkins **Copy Artifact** plugin.
  - When `SOURCE_RESULT == 'SUCCESS'`, all stages are skipped cleanly so passing runs finish immediately without reinstalling dependencies or calling Gemini.
  - Otherwise, copies artifacts from the upstream build, runs `analyze_failure.py` (non-blocking via `warnError`), runs `fix_test.py`, re-runs `pytest`, and archives `reports/pytest-healed.log` and updated test files.

## Security Note

Do not commit `.env` files, API keys, tokens, or internal URLs. Use environment variables or CI/CD credentials for `GEMINI_API_KEY`.
