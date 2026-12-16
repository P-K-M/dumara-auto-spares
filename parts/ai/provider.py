"""Small OpenAI Responses API adapter using the project's existing requests dependency."""
import logging

import requests

from .config import (
    OPENAI_API_BASE,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OPENAI_TIMEOUT_SECONDS,
    is_ai_available,
)

logger = logging.getLogger(__name__)


class AIProviderError(Exception):
    """Safe, user-facing provider failure."""


class AIProviderTimeout(AIProviderError):
    pass


def create_response(payload):
    if not is_ai_available():
        raise AIProviderError("Dumara AI has not been activated yet.")

    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    try:
        response = requests.post(
            f"{OPENAI_API_BASE}/responses",
            headers=headers,
            json=payload,
            timeout=(5, OPENAI_TIMEOUT_SECONDS),
        )
    except requests.Timeout as exc:
        raise AIProviderTimeout("The AI service took too long to respond.") from exc
    except requests.RequestException as exc:
        logger.warning("Dumara AI provider connection failed: %s", exc.__class__.__name__)
        raise AIProviderError("The AI service is temporarily unavailable.") from exc

    if response.status_code >= 400:
        # Do not log response bodies: provider errors can contain request details.
        logger.error("Dumara AI provider returned HTTP %s", response.status_code)
        raise AIProviderError("The AI service could not complete this request.")

    try:
        data = response.json()
    except ValueError as exc:
        raise AIProviderError("The AI service returned an invalid response.") from exc

    if not isinstance(data, dict) or not isinstance(data.get("output"), list):
        raise AIProviderError("The AI service returned an incomplete response.")
    return data
