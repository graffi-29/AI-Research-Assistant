import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

# --------------------------------------------------
# Find backend/.env reliably
# --------------------------------------------------

CURRENT_FILE = Path(__file__).resolve()

BACKEND_DIR = CURRENT_FILE.parent.parent

ENV_FILE = BACKEND_DIR / ".env"

# Explicitly load the .env file
load_dotenv(
    dotenv_path=ENV_FILE,
    override=False
)


class LLMClient:

    def __init__(self):

        # Read API key after loading .env
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:

            raise RuntimeError(
                f"GROQ_API_KEY is not configured.\n"
                f"Expected .env file at:\n"
                f"{ENV_FILE}"
            )

        self.client = Groq(
            api_key=api_key
        )

        # Groq model
        self.model_name = (
            "llama-3.3-70b-versatile"
        )

    def generate(
        self,
        prompt: str
    ):

        if not prompt or not prompt.strip():

            raise ValueError(
                "Prompt cannot be empty."
            )

        response = (
            self.client
            .chat
            .completions
            .create(

                model=self.model_name,

                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],

                temperature=0.2,

                max_tokens=2048
            )
        )

        answer = (
            response
            .choices[0]
            .message
            .content
        )

        if not answer:

            raise RuntimeError(
                "Groq returned an empty response."
            )

        return answer.strip()
