import os
from pathlib import Path

from dotenv import load_dotenv

try:
    from groq import Groq
except Exception:  # pragma: no cover
    Groq = None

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

DEFAULT_GROQ_MODELS = [
    "openai/gpt-oss-20b",
    "qwen/qwen3.6-27b",
    "groq/compound",
    "openai/gpt-oss-120b",
    "groq/compound-mini",
]

DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"
DEFAULT_GEMINI_MODELS = [
    "gemini-3.1-pro-preview",
    "gemini-2.5-pro",
    "gemini-3.6-flash",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
    "gemini-1.5-pro",
]
DEFAULT_GEMINI_MODEL = "gemini-3.6-flash"

GROQ_API_KEY = (os.getenv("GROQ_API_KEY") or "").strip()
GEMINI_API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip()

PREFERRED_PROVIDER = (os.getenv("LLM_PROVIDER") or "").strip().lower()
if not PREFERRED_PROVIDER:
    if GEMINI_API_KEY:
        PREFERRED_PROVIDER = "gemini"
    else:
        PREFERRED_PROVIDER = "groq"


def _normalize_model_name(value):
    return (value or "").strip() or DEFAULT_GROQ_MODEL


def _candidate_models(preferred_model=None):
    seen = set()
    ordered = []

    runtime_candidates = []
    if Groq is not None and GROQ_API_KEY:
        try:
            client = Groq(api_key=GROQ_API_KEY)
            available = client.models.list()
            if available:
                runtime_candidates = [
                    getattr(item, "id", None)
                    for item in available
                    if getattr(item, "id", None)
                ]
        except Exception:
            runtime_candidates = []

    for candidate in [
        preferred_model,
        os.getenv("GROQ_MODEL"),
        *runtime_candidates,
        *DEFAULT_GROQ_MODELS,
    ]:
        normalized = _normalize_model_name(candidate)
        if normalized not in seen:
            seen.add(normalized)
            ordered.append(normalized)

    return ordered

GROQ_MODEL = _candidate_models()[0]
GROQ_TEMPERATURE = float(os.getenv("GROQ_TEMPERATURE", "0.1"))
GEMINI_MODEL = (
    (os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL)
    .strip()
    or DEFAULT_GEMINI_MODEL
)
GEMINI_TEMPERATURE = float(
    os.getenv("GEMINI_TEMPERATURE", os.getenv("GROQ_TEMPERATURE", "0.1"))
)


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

        if self.provider == "gemini":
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
            return

        if not GROQ_API_KEY:
            raise RuntimeError(
                f"GROQ_API_KEY is not configured.\n"
                f"Expected .env file at:\n"
                f"{BACKEND_DIR / '.env'}"
            )

        if Groq is None:
            raise RuntimeError("groq is not installed. Run: pip install groq")

        self.client = Groq(api_key=GROQ_API_KEY)
        self.model_name = GROQ_MODEL

    def generate(self, prompt: str):
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        if self.provider == "gemini":
            last_error = None
            for model_name in _gemini_candidates(self.model_name):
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
                    if not _is_gemini_not_found_error(error):
                        raise

            raise RuntimeError(
                "Gemini model is unavailable for this API key. "
                "Update GEMINI_MODEL to a model available for your Google account. "
                f"Last error: {last_error}"
            )

        response = (
            self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=GROQ_TEMPERATURE,
                max_tokens=2048,
            )
        )

        answer = response.choices[0].message.content
        if not answer:
            raise RuntimeError("Groq returned an empty response.")

        return answer.strip()


def _message_to_text(message):
    content = message.get("content", "")
    if isinstance(content, list):
        return "\n".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict)
        )
    return str(content or "")


def _chat_with_groq(messages, model=None, temperature=None, max_tokens=2048):
    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is not configured. Add it to backend/.env "
            "or switch LLM_PROVIDER to gemini."
        )
    if Groq is None:
        raise RuntimeError("groq is not installed. Run: pip install groq")

    client = Groq(api_key=GROQ_API_KEY)
    if temperature is not None:
        selected_temperature = float(temperature)
    else:
        selected_temperature = GROQ_TEMPERATURE
    last_error = None

    for selected_model in _candidate_models(model):
        try:
            response = client.chat.completions.create(
                model=selected_model,
                messages=messages,
                temperature=selected_temperature,
                max_tokens=max_tokens,
            )

            if not response.choices:
                raise RuntimeError("Groq returned no choices.")

            message = response.choices[0].message
            content = message.content if message else None

            if not content:
                raise RuntimeError("Groq returned an empty response.")

            return {
                "answer": content.strip(),
                "model": selected_model,
            }

        except Exception as error:
            last_error = error
            message = str(error).lower()
            if not (
                "model" in message and (
                    "not found" in message
                    or "does not exist" in message
                    or "invalid" in message
                    or "unavailable" in message
                    or "access" in message
                )
                or ("404" in message and "model" in message)
            ):
                raise

    if last_error is not None:
        raise RuntimeError(
            "Groq rejected the current API key or model. "
            "Update backend/.env with a fresh Groq API key. "
            "Use a model returned by your current Groq account. "
            f"Last error: {last_error}"
        )

    raise RuntimeError("Groq request failed without a response.")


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
            "or set LLM_PROVIDER=groq."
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
            if not _is_gemini_not_found_error(error):
                raise

    raise RuntimeError(
        "Gemini model is unavailable for this API key. "
        "Update GEMINI_MODEL to a model available for your Google account. "
        f"Last error: {last_error}"
    )


def chat(messages, model=None, temperature=None, max_tokens=2048):
    """
    Send a chat request to the configured LLM provider.
    """
    if PREFERRED_PROVIDER == "gemini" or (GEMINI_API_KEY and not GROQ_API_KEY):
        return _chat_with_gemini(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    if PREFERRED_PROVIDER == "groq" or GROQ_API_KEY:
        return _chat_with_groq(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    raise RuntimeError(
        "No LLM provider is configured. "
        "Set GEMINI_API_KEY or GROQ_API_KEY."
    )
