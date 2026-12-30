# AI QA Agent: инструкции для Copilot

Проект генерирует, запускает, анализирует и исправляет UI-тесты на pytest + Playwright с помощью Google Gemini. Jenkins-пайплайны: `Jenkinsfile.generate-run` и `Jenkinsfile.heal`.

## Команды (из корня проекта, через виртуальное окружение)

- Генерация тестов:
  `.venv/bin/python generate_test.py --url "<URL>" --scenario "<SCENARIO>" --tests-count 2 --test-names "test_one | test_two" --tests-dir tests`
- Прогон тестов с логом:
  `mkdir -p reports && .venv/bin/pytest tests --ignore=generate_test.py 2>&1 | tee reports/pytest.log`
- Анализ падений:
  `.venv/bin/python analyze_failure.py --log reports/pytest.log`
- Автоисправление упавшего файла:
  `.venv/bin/python fix_test.py --log reports/pytest.log --tests-dir tests`

## Правила

- Не открывай, не выводи и не копируй содержимое `.env` и значение `GEMINI_API_KEY`. Для проверки ключа показывай только его длину.
- Не коммить `.env`, `reports/` и `.venv/`.
- Перед запуском команд, которые тратят API-запросы Gemini, коротко скажи, что собираешься сделать.
- Перед сохранением изменений в тестах покажи diff.
- Не запускай Jenkins-сборки без явной просьбы.
