import argparse
import ast
import re
import sys
from pathlib import Path
from pydantic import BaseModel, Field

from gemini_client import generate_structured

LOG_IS_EMPTY = "Лог пуст, исправлять нечего."
NO_FAILED_TESTS = "В логе нет упавших тестов, исправлять нечего."
UNABLE_TO_DETERMINE_FAILED_FILE = "Не удалось определить упавший файл теста из лога."
HEALING_TEST = "Исправление теста..."
FIX_SYNTAX_ERROR = "Модель сгенерировала исправление с синтаксической ошибкой:"
FILE_FIXED = "Исправлен файл:"


class FixedTestFile(BaseModel):
    target_file: str = Field(description="Относительный путь к исправленному файлу теста, например tests/test_login.py")
    fixed_code: str = Field(description="Полный валидный Python-код исправленного файла теста без markdown-ограждений")
    summary: str = Field(description="Краткое описание внесённого исправления")


def read_log(log_path: str | None) -> str:
    if log_path:
        path = Path(log_path)
        if not path.exists():
            raise FileNotFoundError(f"Файл лога не найден: {path}")
        return path.read_text(encoding="utf-8", errors="replace")
    if not sys.stdin.isatty():
        data = sys.stdin.read()
        if data.strip():
            return data
    raise RuntimeError("Не передан файл лога (--log) и пустой stdin")


def extract_failed_file(log_text: str, tests_dir: Path) -> Path | None:
    prefix = re.escape(tests_dir.as_posix().rstrip("/"))
    match = re.search(rf"FAILED\s+({prefix}/[^\s:\]]+\.py)", log_text)
    if match:
        candidate = Path(match.group(1))
        if candidate.exists():
            return candidate
    for py_file in sorted(tests_dir.glob("test_*.py")):
        if py_file.name in log_text:
            return py_file
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-heal failed pytest/Playwright test using Gemini")
    parser.add_argument("--log", dest="log_path", required=False, help="Path to pytest log file")
    parser.add_argument("--tests-dir", default="tests", help="Directory containing tests")
    args = parser.parse_args()

    try:
        log_text = read_log(args.log_path).strip()
    except Exception as exc:
        print(f"Ошибка чтения лога: {exc}", file=sys.stderr)
        return 1

    if not log_text:
        print(LOG_IS_EMPTY)
        return 0
    if not re.search(r"\b(FAILED|ERROR)\b", log_text):
        print(NO_FAILED_TESTS)
        return 0

    tests_dir = Path(args.tests_dir)
    failed_file = extract_failed_file(log_text, tests_dir)
    if not failed_file:
        print(UNABLE_TO_DETERMINE_FAILED_FILE)
        return 1

    original_code = failed_file.read_text(encoding="utf-8")

    print(HEALING_TEST)
    prompt = (
        "Fix the failed pytest + Playwright test based on the error log.\n"
        "Do not break other tests in the file and preserve correct locators/expectations.\n\n"
        f"Test file: {failed_file.as_posix()}\n"
        f"Current test code:\n{original_code}\n\n"
        f"Pytest log:\n{log_text[-15000:}"
    )

    result = generate_structured(prompt, FixedTestFile)
    out_path = failed_file

    # More robust cleaning of markdown code blocks
    cleaned_code = result.fixed_code.strip()
    if cleaned_code.startswith("```"):
        lines = cleaned_code.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1
        cleaned_code = "\n".join(lines).strip()
    cleaned_code += "\n"

    try:
        ast.parse(cleaned_code)
    except SyntaxError as exc:
        raise RuntimeError(f"{FIX_SYNTAX_ERROR} {exc}") from exc
    out_path.write_text(cleaned_code, encoding="utf-8")

    print(f"{FILE_FIXED} {out_path.as_posix()}")
    print(f"Changes: {result.summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())