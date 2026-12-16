"""CSRF-protected Dumara AI and read-only catalogue endpoints."""
import logging

from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .catalogue import search_catalogue, serialize_part
from .config import is_ai_available
from .engine import run_dumara_ai
from .provider import AIProviderError, AIProviderTimeout
from .security import check_rate_limit, parse_chat_payload

logger = logging.getLogger(__name__)


@require_POST
def chat(request):
    if not is_ai_available():
        return JsonResponse({
            "code": "ai_disabled",
            "message": "Dumara AI is not activated yet. I can still search the live catalogue for you.",
        }, status=503)

    limited = check_rate_limit(request)
    if limited:
        return limited

    payload, error = parse_chat_payload(request)
    if error:
        return error

    try:
        result = run_dumara_ai(payload["history"], payload["message"])
        return JsonResponse({
            "message": result["message"],
            "products": result.get("products", []),
            "fitment": result.get("fitment"),
            "source": "dumara_ai",
        })
    except AIProviderTimeout:
        return JsonResponse({
            "code": "ai_timeout",
            "message": "Dumara AI took too long to respond. Please try again.",
        }, status=504)
    except AIProviderError:
        logger.warning("Dumara AI request failed at provider layer")
        return JsonResponse({
            "code": "ai_provider_error",
            "message": "Dumara AI is temporarily unavailable. Please try again or use Request a Part.",
        }, status=502)
    except Exception:
        logger.exception("Unexpected Dumara AI orchestration failure")
        return JsonResponse({
            "code": "ai_internal_error",
            "message": "I couldn't complete that request. Please try again.",
        }, status=500)


@require_POST
def catalogue_search(request):
    """Read-only, rate-limited catalogue search and AI fallback."""
    limited = check_rate_limit(request)
    if limited:
        return limited

    payload, error = parse_chat_payload(request)
    if error:
        return error

    query = payload["message"]

    try:
        parts = search_catalogue(query, limit=8)
        products = [serialize_part(part) for part in parts]
    except Exception:
        logger.exception("Dumara catalogue search failed")
        return JsonResponse({
            "message": "Catalogue search is temporarily unavailable. Please try again."
        }, status=503)

    message = (
        f"I found {len(products)} matching catalogue reference(s). "
        "These are catalogue matches, not confirmation of current stock or vehicle compatibility."
        if products else
        "I couldn't find a clear match in the current Dumara catalogue. "
        "You can send the vehicle and part details to our team using Request a Part."
    )

    return JsonResponse({
        "message": message,
        "products": products,
        "notice": (
            "Catalogue matches do not guarantee current availability or vehicle compatibility. "
            "Please confirm these details with Dumara."
        ),
        "source": "dumara_catalogue",
    })
