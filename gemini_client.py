import os
import random
import sys
import time
from collections.abc import Callable, Sequence
from typing import TypeVar

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import BaseModel

load_dotenv()

T = TypeVar("T", bound=BaseModel)

DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_FALLBACK_MODELS = ("gemini-3.5-flash", "gemini-2.5-flash-lite")
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504, 529})


def _parse_models(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",") if part.strip()]


def get_model_candidates(
    primary_model: str | None = None,
    fallback_models: Sequence[str] | None = None,
) -> list[str]:
    primary = (primary_model or os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL).strip()
    if fallback_models is not None:
        fallbacks = [m.strip() for m in fallback_models if m.strip()]
    elif env_fallbacks := os.environ.get("GEMINI_FALLBACK_MODELS"):
        fallbacks = _parse_models(env_fallbacks)
    else:
        fallbacks = list(DEFAULT_FALLBACK_MODELS)

    candidates: list[str] = []
    for model in (primary, *fallbacks):
        if model and model not in candidates:
            candidates.append(model)
    return candidates


def is_retryable_error(exc: Exception) -> bool:
    return isinstance(exc, errors.APIError) and exc.code in RETRYABLE_STATUS_CODES


def create_client(api_key: str | None = None) -> genai.Client:
    resolved_key = api_key or os.environ.get("GEMINI_API_KEY")
    if not resolved_key:
        raise RuntimeError("Не задан GEMINI_API_KEY в окружении или .env")
    # Disable the SDK's hidden retry loop so retry/backoff and model fallback stay in one place.
    return genai.Client(
        api_key=resolved_key,
        http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)),
    )


def generate_structured(
    contents: str,
    schema: type[T],
    *,
    api_key: str | None = None,
    client: genai.Client | None = None,
    models: Sequence[str] | None = None,
    max_attempts_per_model: int = 3,
    base_delay_seconds: float = 2.0,
    max_delay_seconds: float = 16.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> T:
    if max_attempts_per_model < 1:
        raise ValueError("max_attempts_per_model должен быть >= 1")

    model_list = list(models) if models is not None else get_model_candidates()
    if not model_list:
        raise ValueError("Список моделей Gemini пуст")

    active_client = client if client is not None else create_client(api_key=api_key)
    last_error: Exception | None = None

    for model_index, model in enumerate(model_list):
        for attempt in range(1, max_attempts_per_model + 1):
            try:
                response = active_client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=schema,
                    ),
                )
            except Exception as exc:
                if not is_retryable_error(exc):
                    raise
                last_error = exc
                status_code = exc.code if isinstance(exc, errors.APIError) else "unknown"
                if attempt < max_attempts_per_model:
                    delay = min(base_delay_seconds * (2 ** (attempt - 1)), max_delay_seconds)
                    jitter = random.uniform(0, min(0.5, delay * 0.25))
                    wait_time = delay + jitter
                    print(
                        f"[gemini] {model} вернула {status_code} (попытка {attempt}/{max_attempts_per_model}), "
                        f"повтор через {wait_time:.1f}с...",
                        file=sys.stderr,
                    )
                    sleep_fn(wait_time)
                elif model_index + 1 < len(model_list):
                    next_model = model_list[model_index + 1]
                    print(
                        f"[gemini] {model} исчерпала попытки ({status_code}), "
                        f"переключаемся на {next_model}...",
                        file=sys.stderr,
                    )
                else:
                    print(
                        f"[gemini] {model} исчерпала попытки ({status_code}), "
                        "резервных моделей больше нет.",
                        file=sys.stderr,
                    )
                continue

            parsed: T | None = response.parsed
            if parsed is None:
                raise RuntimeError(f"Модель {model} не вернула {schema.__name__}")
            return parsed

    assert last_error is not None
    raise last_error
