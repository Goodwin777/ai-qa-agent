 # AI QA Agent

UI test automation framework powered by **Python**, **pytest**, **Playwright**, and **Google Gemini** for scenario-based test generation, AST validation, and automated failure analysis.

## Features

- **Test Generation (`generate_test.py`):** CLI tool that converts test scenarios into ready-to-run `pytest` + Playwright test files with one or multiple `def test_*` functions.
- **Safety & Code Validation:** Automatic import/fixture sanitization (`Page`, `page: Page`) and AST syntax validation before saving generated tests.
- **AI Failure Analysis (`analyze_failure.py`):** Analyzes failed test runs and logs with Google Gemini to speed up root-cause debugging.
- **CI/CD Ready:** Designed to integrate with Jenkins pipelines and JUnit reporting.

## Project Structure

```text
ai-qa-agent/
├── generate_test.py     # CLI generator for pytest + Playwright tests
├── analyze_failure.py   # AI-powered failure triage script
├── tests/               # Generated and maintained test suites
├── pyproject.toml       # Project dependencies (uv)
└── README.md
```

## Prerequisites

- Python 3.11+
- `uv` (or `pip`)
- `GEMINI_API_KEY` (environment variable)

## Installation

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/Goodwin777/ai-qa-agent.git](https://github.com/Goodwin777/ai-qa-agent.git)
   cd ai-qa-agent
   ```

2. **Install dependencies and Playwright browsers:**
   ```bash
   uv sync
   uv run playwright install
   ```
   *(If using pip instead of uv: `pip install -r requirements.txt && playwright install`)*

3. **Set your API key:**
   ```bash
   export GEMINI_API_KEY="your_api_key"
   ```

## Usage

**Generate Playwright tests from a scenario:**
```bash
uv run python generate_test.py --help
```

**Run test suite:**
```bash
uv run pytest
```

**Analyze a failed test run:**
```bash
uv run python analyze_failure.py --help
```

## Security Note

Do not commit `.env` files, API keys, tokens, or internal URLs. Use environment variables or CI/CD secrets for `GEMINI_API_KEY`.