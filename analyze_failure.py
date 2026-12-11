import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
load_dotenv()


# 1. Описываем, в каком виде хотим получить ответ
class FailureReport(BaseModel):
    root_cause: str = Field(description="Вероятная причина падения теста в 1-2 предложениях")
    is_flaky: bool = Field(description="Похоже ли падение на нестабильный тест / таймаут / сеть")
    suggested_fix: str = Field(description="Что конкретно проверить или поправить в коде/тесте")


# 2. Подключаемся к Gemini (ключ можно передать напрямую или через переменную GEMINI_API_KEY)
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
# 3. Пример реального лога падения Playwright/pytest
error_log = """
FAILED tests/test_checkout.py::test_submit_order - playwright._impl._errors.TimeoutError:
Locator.click: Timeout 30000ms exceeded.
Call log:
  - waiting for locator("button#pay-now")
  - locator resolved to <button id="pay-now" disabled>Pay</button>
  - attempting click action
    - waiting for element to be enabled
"""

# 4. Отправляем запрос и просим заполнить нашу Pydantic-схему
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=f"Разбери причину падения автотеста:\n{error_log}",
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=FailureReport,
    ),
)

# 5. Получаем готовый Python-объект (уже распарсенный в FailureReport)
report: FailureReport = response.parsed
print("Причина:", report.root_cause)
print("Флаки?:", report.is_flaky)
print("Что делать:", report.suggested_fix)