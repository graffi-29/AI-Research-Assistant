import os
import time
from pathlib import Path

from dotenv import load_dotenv

try:
    from google import genai as genai
except Exception:  # pragma: no cover
    genai = None

BACKEND_DIR = Path(__file__).resolve().parents[1]

for env_path in [
    BACKEND_DIR / ".env",
    BACKEND_DIR.parent / ".env",
]:
    if env_path.exists():
        load_dotenv(env_path, override=False)

DEFAULT_GEMINI_MODELS = [
    "gemini-flash-lite-latest",
    "gemini-flash-latest",
    "gemini-2.5-pro",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
    "gemini-1.5-pro",
]
DEFAULT_GEMINI_MODEL = "gemini-flash-lite-latest"

GEMINI_API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip()
PREFERRED_PROVIDER = "gemini"
GEMINI_MODEL = (
    (os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL)
    .strip()
    or DEFAULT_GEMINI_MODEL
)


def _is_gemini_retryable_error(error):
    message = str(error).lower()
    return (
        _is_gemini_not_found_error(error)
        or "503" in message
        or "service unavailable" in message
        or "temporarily unavailable" in message
        or "high demand" in message
        or "overloaded" in message
        or "deadline exceeded" in message
    )


def _is_gemini_model_selection_error(error):
    message = str(error).lower()
    return (
        "not found" in message
        or "404" in message
        or "does not exist" in message
        or "invalid model" in message
    )


def _retry_attempts():
    value = os.getenv("GEMINI_RETRY_ATTEMPTS", "2")
    try:
        attempts = int(value)
    except ValueError as error:
        raise RuntimeError(
            "GEMINI_RETRY_ATTEMPTS must be a positive integer."
        ) from error
    if attempts < 1:
        raise RuntimeError("GEMINI_RETRY_ATTEMPTS must be at least 1.")
    return attempts


def _temperature_from_environment():
    value = os.getenv("GEMINI_TEMPERATURE", "0.1")
    try:
        temperature = float(value)
    except (TypeError, ValueError) as error:
        raise RuntimeError(
            "GEMINI_TEMPERATURE must be a number between 0 and 2."
        ) from error

    if not 0 <= temperature <= 2:
        raise RuntimeError(
            "GEMINI_TEMPERATURE must be between 0 and 2."
        )

    return temperature


GEMINI_TEMPERATURE = _temperature_from_environment()


def _gemini_candidates(preferred_model=None):
    seen = set()
    ordered = []

    for candidate in [
        preferred_model,
        os.getenv("GEMINI_MODEL"),
        *DEFAULT_GEMINI_MODELS,
    ]:
        normalized = (candidate or "").strip()
        if normalized and normalized not in seen:
            seen.add(normalized)
            ordered.append(normalized)

    return ordered


class LLMClient:
    def __init__(self):
        self.provider = PREFERRED_PROVIDER

        if not GEMINI_API_KEY:
            raise RuntimeError(
                f"GEMINI_API_KEY is not configured.\n"
                f"Expected .env file at:\n"
                f"{BACKEND_DIR / '.env'}"
            )
        if genai is None:
            raise RuntimeError(
                "google-genai is not installed. Run: pip install google-genai"
            )
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.model_name = GEMINI_MODEL

    def generate(self, prompt: str):
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        last_error = None
        for model_name in _gemini_candidates(self.model_name):
            for attempt in range(_retry_attempts()):
                try:
                    response = self.client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config={
                            "temperature": GEMINI_TEMPERATURE,
                            "max_output_tokens": 2048,
                        },
                    )
                    answer = getattr(response, "text", None)
                    if not answer:
                        raise RuntimeError("Gemini returned an empty response.")
                    self.model_name = model_name
                    return answer.strip()
                except Exception as error:
                    last_error = error
                    if not _is_gemini_retryable_error(error):
                        raise
                    if _is_gemini_model_selection_error(error):
                        break
                    if attempt + 1 < _retry_attempts():
                        time.sleep(2 ** attempt)

        raise RuntimeError(
            "Gemini model is unavailable for this API key. "
            "Update GEMINI_MODEL to a model available for your Google account. "
            f"Last error: {last_error}"
        )


def _message_to_text(message):
    content = message.get("content", "")
    if isinstance(content, list):
        return "\n".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict)
        )
    return str(content or "")


def _is_gemini_not_found_error(error):
    message = str(error).lower()
    return (
        "not found" in message
        or "404" in message
        or ("model" in message and "not found" in message)
        or "resource exhausted" in message
        or "quota" in message
        or "rate limit" in message
        or "429" in message
    )


def _chat_with_gemini(messages, model=None, temperature=None, max_tokens=2048):
    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. Add it to backend/.env "
            "or set GEMINI_API_KEY in backend/.env."
        )
    if genai is None:
        raise RuntimeError(
            "google-genai is not installed."
            " Run: pip install google-genai"
        )

    client = genai.Client(api_key=GEMINI_API_KEY)
    if temperature is not None:
        selected_temperature = float(temperature)
    else:
        selected_temperature = GEMINI_TEMPERATURE

    system_instruction = next(
        (
            _message_to_text(message)
            for message in messages
            if message.get("role") == "system"
        ),
        None,
    )

    prompt = "\n\n".join(
        f"{message.get('role', 'user').title()}: {_message_to_text(message)}"
        for message in messages
        if _message_to_text(message)
    )

    if system_instruction:
        prompt = f"System instruction: {system_instruction}\n\n{prompt}"

    last_error = None
    for selected_model in _gemini_candidates(model or GEMINI_MODEL):
        for attempt in range(_retry_attempts()):
            try:
                response = client.models.generate_content(
                    model=selected_model,
                    contents=prompt,
                    config={
                        "temperature": selected_temperature,
                        "max_output_tokens": max_tokens,
                    },
                )

                text = getattr(response, "text", None)
                if not text:
                    raise RuntimeError("Gemini returned an empty response.")

                return {
                    "answer": text.strip(),
                    "model": selected_model,
                }
            except Exception as error:
                last_error = error
                if not _is_gemini_retryable_error(error):
                    raise
                if _is_gemini_model_selection_error(error):
                    break
                if attempt + 1 < _retry_attempts():
                    time.sleep(2 ** attempt)

    raise RuntimeError(
        "Gemini model is unavailable for this API key. "
        "Update GEMINI_MODEL to a model available for your Google account. "
        f"Last error: {last_error}"
    )


def chat(messages, model=None, temperature=None, max_tokens=2048):
    """
    Send a chat request to the configured LLM provider.
    """
    return _chat_with_gemini(
        messages,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
    )
