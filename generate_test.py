import argparse
import ast
import os
import re
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

load_dotenv()


class GeneratedTest(BaseModel):
    filename: str = Field(description="Имя файла теста, например test_login.py")
    pytest_code: str = Field(description="Готовый запускаемый код теста на pytest + playwright")


def _parse_list(raw: str, sep: str = r"[|;\n]+") -> list[str]:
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
    parser = argparse.ArgumentParser(description="Генератор pytest + Playwright тестов по URL и сценарию")
    parser.add_argument("--url", required=True, help="Целевой URL")
    parser.add_argument("--scenario", default="", help="Общее описание контекста/сценария")
    parser.add_argument("--tests-count", type=int, default=3, help="Сколько функций def test_* сгенерировать")
    parser.add_argument(
        "--test-names",
        default="",
        help="Имена функций через | или ; (например: test_valid_login | test_wrong_password)",
    )
    parser.add_argument(
        "--cases",
        default="",
        help="Список конкретных кейсов через | или ; (например: вход с tomsmith | неверный пароль | пустой логин)",
    )
    parser.add_argument("--html", default="", help="Опциональный HTML-фрагмент или путь к .html файлу")
    parser.add_argument("--out", default="", help="Имя выходного файла в tests/, например test_check.py")
    parser.add_argument("--tests-dir", default="tests", help="Директория для сохранения тестов")
    args = parser.parse_args()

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

    prompt = f"""
Напиши чистый автотест-файл на Python с использованием pytest и sync_playwright (фикстура page).
URL: {args.url}
{scenario_block}
{html_block}

Сгенерируй ровно {total_tests} независимые функции в одном файле, строго закрепив имена и кейсы:
{spec_block}

Требования:
- Импортируй из playwright.sync_api только `Page` и `expect` (`from playwright.sync_api import Page, expect`). Никогда не импортируй `page` в нижнем регистре из `playwright.sync_api`.
- В каждой функции теста принимай фикстуру `page: Page` как аргумент: `def test_...(page: Page):`.
- Используй ровно указанные имена функций `def test_...`.
- Не делай общих зависимостей между тестами — каждый тест открывает страницу и выполняет свой кейс сам.
"""

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Не задан GEMINI_API_KEY в окружении или .env")

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GeneratedTest,
        ),
    )

    result: GeneratedTest | None = response.parsed
    if result is None:
        raise RuntimeError("Модель не вернула GeneratedTest")

    raw_name = args.out or result.filename
    safe_name = Path(raw_name).name
    if not safe_name.startswith("test_"):
        safe_name = f"test_{safe_name}"
    if not safe_name.endswith(".py"):
        safe_name = f"{safe_name}.py"

    out_dir = Path(args.tests_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / safe_name

    clean_code = sanitize_pytest_code(result.pytest_code)
    try:
        ast.parse(clean_code)
    except SyntaxError as exc:
        raise RuntimeError(f"Модель сгенерировала код с синтаксической ошибкой: {exc}") from exc

    out_path.write_text(clean_code, encoding="utf-8")

    print(f"Сохранено в {out_path}")


if __name__ == "__main__":
    main()