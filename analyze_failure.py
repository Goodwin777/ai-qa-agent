import argparse
import re
import sys
from pathlib import Path
from pydantic import BaseModel, Field

from gemini_client import generate_structured


class FailureReport(BaseModel):
    root_cause: str = Field(description="Вероятная причина падения теста в 1-2 предложениях")
    is_flaky: bool = Field(description="Похоже ли падение на нестабильный тест / таймаут / сеть")
    suggested_fix: str = Field(description="Что конкретно проверить или поправить в коде/тесте")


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


def main() -> int:
    parser = argparse.ArgumentParser(description="Анализ лога падения тестов через Gemini")
    parser.add_argument("--log", dest="log_path", help="Путь к файлу лога pytest")
    parser.add_argument(
        "--fail-on-error",
        action="store_true",
        help="Вернуть код выхода 1 после вывода отчёта",
    )
    args = parser.parse_args()

    error_log = read_log(args.log_path).strip()
    if not error_log:
        print("Лог пуст, анализировать нечего.")
        return 0
    if not re.search(r"\b(FAILED|ERROR)\b", error_log):
        print("В логе нет упавших тестов, анализировать нечего.")
        return 0

    report = generate_structured(
        f"Разбери причину падения автотеста:\n{error_log[-15000:]}",
        FailureReport,
    )
    print("Причина:", report.root_cause)
    print("Флаки?:", report.is_flaky)
    print("Что делать:", report.suggested_fix)

    return 1 if args.fail_on_error else 0


if __name__ == "__main__":
    raise SystemExit(main())