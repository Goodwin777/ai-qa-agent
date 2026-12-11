import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

load_dotenv()
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))


class GeneratedTest(BaseModel):
    filename: str = Field(description="Имя файла теста, например test_login.py")
    pytest_code: str = Field(description="Готовый запускаемый код теста на pytest + playwright")


url = "https://www.saucedemo.com/"
scenario = """
1. Открыть https://www.saucedemo.com/
2. Ввести логин standard_user и пароль secret_sauce
3. Нажать кнопку Login
4. Проверить переход на /inventory.html и наличие заголовка 'Products'
"""

html_snippet = """
<div class="login_logo">Swag Labs</div>
<form>
  <input class="input_error form_input" placeholder="Username" type="text" id="user-name" name="user-name">
  <input class="input_error form_input" placeholder="Password" type="password" id="password" name="password">
  <input type="submit" class="submit-button btn_action" id="login-button" value="Login">
</form>
"""

prompt = f"""
Напиши чистый автотест на Python с использованием pytest и sync_playwright (фича page).
URL: {url}
Сценарий:
{scenario}

Фрагмент HTML:
{html_snippet}
"""

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=GeneratedTest,
    ),
)

result: GeneratedTest = response.parsed
out_dir = Path("tests")
out_dir.mkdir(exist_ok=True)
out_path = out_dir / result.filename
out_path.write_text(result.pytest_code, encoding="utf-8")

print(f"Сохранено в {out_path}")