import argparse
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

load_dotenv()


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

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Не задан GEMINI_API_KEY в окружении или .env")

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=f"Разбери причину падения автотеста:\n{error_log[-15000:]}",
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=FailureReport,
        ),
    )

    report: FailureReport | None = response.parsed
    if report is None:
        raise RuntimeError("Модель не вернула FailureReport")
    print("Причина:", report.root_cause)
    print("Флаки?:", report.is_flaky)
    print("Что делать:", report.suggested_fix)

    return 1 if args.fail_on_error else 0


if __name__ == "__main__":
    raise SystemExit(main())