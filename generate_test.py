import argparse
import ast
import os
import re
import sys
from pathlib import Path
from pydantic import BaseModel, Field

from gemini_client import generate_structured
from messages import SAVED_POM_PAGE, SAVED_POM_TEST, SYNTAX_ERROR, GENERATING_TEST, LOG_EMPTY


class GeneratedPOMTest(BaseModel):
    page_object_code: str = Field(description="Python Playwright Page Object class code")
    test_code: str = Field(description="Python pytest test suite importing the Page Object")
    page_object_filename: str = Field(description="Filename for the Page Object class, e.g. login_page.py")
    test_filename: str = Field(description="Filename for the test suite, e.g. test_login.py")
def _parse_list(raw: str, sep: str = r"[|;\n+") -> list[str]:
    if not raw.strip():
        return []
    parts = re.split(sep, raw)
    return [p.strip() for p in parts if p.strip()]


def _normalize_func_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]", "_", name.strip().lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned.startswith("test_"):
        cleaned = f"test_{cleaned}"
    return cleaned


def sanitize_pytest_code(code: str) -> str:
    code = re.sub(
        r"from playwright\.sync_api import ([^\n]+)",
        lambda m: "from playwright.sync_api import "
        + ", ".join(
            "Page" if item.strip() == "page" else item.strip()
            for item in m.group(1).split(",")
            if item.strip()
        ),
        code,
    )
    code = re.sub(r"\bdef (test_[a-zA-Z0-9_]+)\(\s*page\s*\):", r"def \1(page: Page):", code)
    return code


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Playwright tests using Gemini with Page Object Model.")
    parser.add_argument("--url", required=True, help="Target URL for the test")
    parser.add_argument("--scenario", default="", help="Test scenario description")
    parser.add_argument("--tests-count", type=int, default=1, help="Number of tests to generate")
    parser.add_argument(
        "--test-names",
        default="",
        help="Pipe-separated test names",
    )
    parser.add_argument(
        "--cases",
        default="",
        help="Additional test cases",
    )
    parser.add_argument("--html", default="", help="Path to HTML snapshot/markup file")
    parser.add_argument("--out", default="", help="Output test file path (legacy)")
    parser.add_argument("--tests-dir", default="tests", help="Directory to save generated test suites")
    parser.add_argument("--pages-dir", default="pages", help="Directory to save generated Page Object classes")

    args = parser.parse_args()

    if not args.url and not args.scenario:
        print(LOG_EMPTY)
        sys.exit(1)

    func_names = [_normalize_func_name(n) for n in _parse_list(args.test_names, r"[|;,\n]+")]
    cases = _parse_list(args.cases)
    total_tests = max(args.tests_count, len(func_names), len(cases), 1)

    html_snippet = ""
    if args.html:
        html_path = Path(args.html)
        html_snippet = html_path.read_text(encoding="utf-8") if html_path.exists() else args.html

    html_block = f"\nФрагмент HTML:\n{html_snippet}" if html_snippet else ""
    scenario_block = f"\nОбщий контекст:\n{args.scenario}" if args.scenario.strip() else ""

    lines: list[str] = []
    for i in range(total_tests):
        fn = func_names[i] if i < len(func_names) else f"test_case_{i + 1}"
        desc = cases[i] if i < len(cases) else f"Кейс {i + 1} на основе контекста"
        lines.append(f"- Функция `{fn}` -> сценарий: {desc}")
    spec_block = "\n".join(lines)

    print(GENERATING_TEST)

    prompt = f"""
    Generate a Page Object Model (POM) Playwright Python test suite for:
URL: {args.url}
{scenario_block}
{html_block}
    Tests Count: {total_tests}
    Test Specifications:
{spec_block}

    Requirements:
    1. Provide clean, robust Python code using Playwright's sync API and pytest.
    2. Separate selectors and actions into a Page Object class (e.g., inside `pages/`).
    3. Import the Page Object in the test file using relative or direct imports (e.g., `from pages.login_page import LoginPage`).
    4. Ensure proper syntax and Playwright best practices (`expect(page)...`).
    5. Import from `playwright.sync_api` only `Page` and `expect`.
"""

    result = generate_structured(prompt, GeneratedPOMTest)

    # Clean potential markdown fences if model returned them
    page_code_cleaned = (
        result.page_object_code.strip()
        .removeprefix("```python")
        .removeprefix("```")
        .removesuffix("```")
        .strip()
        + "\n"
    )
    test_code_cleaned = (
        result.test_code.strip()
        .removeprefix("```python")
        .removeprefix("```")
        .removesuffix("```")
        .strip()
        + "\n"
    )

    # Validate syntax for Page Object code
    try:
        ast.parse(page_code_cleaned)
    except SyntaxError as e:
        print(f"{SYNTAX_ERROR} Page Object - {e}")
        sys.exit(1)

    # Validate syntax for Test code
    try:
        ast.parse(test_code_cleaned)
    except SyntaxError as e:
        print(f"{SYNTAX_ERROR} Test Suite - {e}")
        sys.exit(1)

    # Ensure directories exist
    os.makedirs(args.pages_dir, exist_ok=True)
    os.makedirs(args.tests_dir, exist_ok=True)

    page_filename = Path(result.page_object_filename).name
    test_filename = Path(result.test_filename).name
    page_path = os.path.join(args.pages_dir, page_filename)
    test_path = os.path.join(args.tests_dir, test_filename)

    with open(page_path, "w", encoding="utf-8") as f:
        f.write(page_code_cleaned)
    print(f"{SAVED_POM_PAGE} {page_path}")

    with open(test_path, "w", encoding="utf-8") as f:
        f.write(test_code_cleaned)
    print(f"{SAVED_POM_TEST} {test_path}")


if __name__ == "__main__":
    main()