"""Runtime configuration for Dumara AI. Secrets stay server-side."""
from decouple import config

AI_ENABLED = config("DUMARA_AI_ENABLED", default=False, cast=bool)
OPENAI_API_KEY = config("OPENAI_API_KEY", default="")
OPENAI_MODEL = config("OPENAI_MODEL", default="gpt-6-luna")
OPENAI_API_BASE = config("OPENAI_API_BASE", default="https://api.openai.com/v1").rstrip("/")
OPENAI_TIMEOUT_SECONDS = config("OPENAI_TIMEOUT_SECONDS", default=35, cast=int)
MAX_OUTPUT_TOKENS = config("DUMARA_AI_MAX_OUTPUT_TOKENS", default=500, cast=int)


def is_ai_available():
    return bool(AI_ENABLED and OPENAI_API_KEY)
