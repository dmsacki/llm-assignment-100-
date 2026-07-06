"""
Unified LLM client.

Supports three hosted providers -- Gemini 2.5 Flash, Groq, and OpenRouter --
behind one interface, selected by config.LLM_PROVIDER. A "mock" provider is
included and used automatically when no API key is configured, so the full
pipeline (retrieval -> prompt -> response -> logging) can always be
demonstrated and tested without needing live credentials or network access.

Every provider function raises one of the typed exceptions below so
main.py can translate failures into the specific error responses required
by the assignment's error-handling table (Task 7).
"""
import time
import httpx

try:
    from . import config
    from .logging_config import get_logger
except ImportError:  # pragma: no cover - supports running backend/main.py directly
    import config
    from logging_config import get_logger

logger = get_logger(__name__)


class LLMConfigError(Exception):
    """Raised when the selected provider is missing required configuration (e.g. API key)."""


class LLMTimeoutError(Exception):
    """Raised when the provider does not respond within LLM_TIMEOUT_SECONDS."""


class LLMProviderError(Exception):
    """Raised when the provider responds with an error (bad key, rate limit, model down, etc.)."""


async def generate_answer(system_prompt: str, user_turn: str) -> tuple[str, str]:
    """
    Returns (answer_text, provider_name_used).
    """
    provider = config.LLM_PROVIDER

    if provider == "gemini":
        if not config.GEMINI_API_KEY:
            raise LLMConfigError("GEMINI_API_KEY is not set. Add it to backend/.env.")
        return await _call_gemini(system_prompt, user_turn), "gemini"

    if provider == "groq":
        if not config.GROQ_API_KEY:
            raise LLMConfigError("GROQ_API_KEY is not set. Add it to backend/.env.")
        return await _call_groq(system_prompt, user_turn), "groq"

    if provider == "openrouter":
        if not config.OPENROUTER_API_KEY:
            raise LLMConfigError("OPENROUTER_API_KEY is not set. Add it to backend/.env.")
        return await _call_openrouter(system_prompt, user_turn), "openrouter"

    # Default / fallback: mock provider, no network, no key required.
    return _call_mock(user_turn), "mock"


async def _with_retries(coro_factory, attempts: int):
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return await coro_factory()
        except httpx.TimeoutException as exc:
            last_error = LLMTimeoutError(f"LLM provider timed out after {config.LLM_TIMEOUT_SECONDS}s.")
            logger.warning("LLM timeout on attempt %s/%s: %s", attempt, attempts, exc)
        except httpx.HTTPStatusError as exc:
            last_error = LLMProviderError(
                f"LLM provider returned HTTP {exc.response.status_code}: {exc.response.text[:200]}"
            )
            logger.warning("LLM provider HTTP error on attempt %s/%s: %s", attempt, attempts, exc)
            # Don't retry on 4xx (bad key / bad request) -- only on 5xx.
            if exc.response.status_code < 500:
                break
        except httpx.HTTPError as exc:
            last_error = LLMProviderError(f"Network error contacting LLM provider: {exc}")
            logger.warning("LLM network error on attempt %s/%s: %s", attempt, attempts, exc)
    raise last_error


async def _call_gemini(system_prompt: str, user_turn: str) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{config.GEMINI_MODEL}:generateContent?key={config.GEMINI_API_KEY}"
    )
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_turn}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1024},
    }

    async def do_call():
        async with httpx.AsyncClient(timeout=config.LLM_TIMEOUT_SECONDS) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]

    return await _with_retries(do_call, config.LLM_MAX_RETRIES)


async def _call_groq(system_prompt: str, user_turn: str) -> str:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {config.GROQ_API_KEY}"}
    payload = {
        "model": config.GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_turn},
        ],
        "temperature": 0.3,
        "max_tokens": 1024,
    }

    async def do_call():
        async with httpx.AsyncClient(timeout=config.LLM_TIMEOUT_SECONDS) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    return await _with_retries(do_call, config.LLM_MAX_RETRIES)


async def _call_openrouter(system_prompt: str, user_turn: str) -> str:
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {"Authorization": f"Bearer {config.OPENROUTER_API_KEY}"}
    payload = {
        "model": config.OPENROUTER_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_turn},
        ],
        "temperature": 0.3,
        "max_tokens": 1024,
    }

    async def do_call():
        async with httpx.AsyncClient(timeout=config.LLM_TIMEOUT_SECONDS) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    return await _with_retries(do_call, config.LLM_MAX_RETRIES)


def _call_mock(user_turn: str) -> str:
    """
    Deterministic offline stand-in used when LLM_PROVIDER=mock (the default
    with no API key configured). Lets the whole pipeline run for local
    development, demos, and pytest without network access or billing.
    """
    time.sleep(0.2)  # simulate latency so the frontend spinner is visible
    marker = "=== STUDENT QUESTION ==="
    if marker in user_turn:
        question_line = user_turn.split(marker, 1)[1].strip().splitlines()[0]
    else:
        question_line = user_turn[:200]
    return (
        "[MOCK RESPONSE -- no LLM_PROVIDER API key configured]\n\n"
        "I received your question and retrieved the documents above, but I'm running in "
        "offline mock mode right now. Set LLM_PROVIDER and the matching API key in "
        "backend/.env (see .env.example) to get a real generated answer.\n\n"
        f"Your question was: {question_line}"
    )
