 # AI QA Agent

UI test automation framework powered by **Python**, **pytest**, **Playwright**, and **Google Gemini** for scenario-based test generation and automated failure analysis.

## Project Structure

- `generate_test.py` — CLI generator that creates `pytest` + Playwright test files with one or multiple `def test_*` functions, import/fixture sanitization (`Page`, `page: Page`), and AST syntax validation.
- `analyze_failure.py` — script for analyzing failed test runs with Gemini.
- `tests/` — generated and maintained test suites.

## Prerequisites

- Python 3.11+
- Google Gemini API key (`GEMINI_API_KEY`)

## Installation

1. **Clone the repository and navigate to the project directory:**
   ```bash
   git clone [https://github.com/Goodwin777/ai-qa-agent.git](https://github.com/Goodwin777/ai-qa-agent.git)
   cd ai-qa-agent