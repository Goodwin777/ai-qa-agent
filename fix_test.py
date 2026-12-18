import argparse
import ast
import re
import sys
from pathlib import Path
from pydantic import BaseModel, Field

from gemini_client import generate_structured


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
    parser = argparse.ArgumentParser(description="Автоисправление упавшего pytest/Playwright теста через Gemini")
    parser.add_argument("--log", dest="log_path", required=True, help="Путь к файлу лога pytest")
    parser.add_argument("--tests-dir", default="tests", help="Директория с тестами")
    args = parser.parse_args()

    log_text = read_log(args.log_path).strip()
    if not log_text:
        print("Лог пуст, исправлять нечего.")
        return 0
    if not re.search(r"\b(FAILED|ERROR)\b", log_text):
        print("В логе нет упавших тестов, исправлять нечего.")
        return 0

    tests_dir = Path(args.tests_dir)
    failed_file = extract_failed_file(log_text, tests_dir)
    if not failed_file:
        print("Не удалось определить упавший файл теста из лога.")
        return 1

    original_code = failed_file.read_text(encoding="utf-8")

    prompt = (
        "Исправь упавший автотест pytest + Playwright на основе лога ошибки.\n"
        "Не ломай остальные тесты в файле и сохрани корректные локаторы/ожидания.\n\n"
        f"Файл теста: {failed_file.as_posix()}\n"
        f"Текущий код теста:\n{original_code}\n\n"
        f"Лог pytest:\n{log_text[-15000:]}"
    )

    result = generate_structured(prompt, FixedTestFile)
    out_path = failed_file
    cleaned_code = (
        result.fixed_code.strip()
        .removeprefix("```python")
        .removeprefix("```")
        .removesuffix("```")
        .strip()
        + "\n"
    )
    try:
        ast.parse(cleaned_code)
    except SyntaxError as exc:
        raise RuntimeError(f"Модель сгенерировала исправление с синтаксической ошибкой: {exc}") from exc
    out_path.write_text(cleaned_code, encoding="utf-8")

    print("Исправлен файл:", out_path.as_posix())
    print("Изменения:", result.summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())