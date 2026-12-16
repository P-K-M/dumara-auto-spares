"""Request validation and basic abuse controls for Dumara AI endpoints."""
import hashlib
import json

from django.core.cache import cache
from django.http import JsonResponse

MAX_BODY_BYTES = 12000
MAX_MESSAGE_CHARS = 1200
MAX_HISTORY_ITEMS = 8
MAX_HISTORY_TOTAL_CHARS = 6000
RATE_LIMIT = 10
RATE_WINDOW_SECONDS = 60


def parse_chat_payload(request):
    if request.content_type != "application/json":
        return None, JsonResponse({"code": "invalid_content_type", "message": "Send the message as JSON."}, status=415)
    if len(request.body) > MAX_BODY_BYTES:
        return None, JsonResponse({"code": "request_too_large", "message": "Please shorten your message."}, status=413)
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, JsonResponse({"code": "invalid_json", "message": "The request was not valid JSON."}, status=400)
    if not isinstance(payload, dict):
        return None, JsonResponse({"code": "invalid_request", "message": "The request format was not valid."}, status=400)

    message = payload.get("message")
    if not isinstance(message, str):
        return None, JsonResponse({"code": "invalid_message", "message": "Please enter a text message."}, status=400)
    message = message.strip()
    if len(message) < 2 or len(message) > MAX_MESSAGE_CHARS:
        return None, JsonResponse({"code": "invalid_message", "message": "Please enter a message between 2 and 1,200 characters."}, status=400)

    raw_history = payload.get("history", [])
    if not isinstance(raw_history, list):
        raw_history = []
    history = []
    total = 0
    for item in raw_history[-MAX_HISTORY_ITEMS:]:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            continue
        content = item.get("content")
        if not isinstance(content, str):
            continue
        content = content.strip()
        if not content or len(content) > MAX_MESSAGE_CHARS:
            continue
        total += len(content)
        if total > MAX_HISTORY_TOTAL_CHARS:
            break
        history.append({"role": item["role"], "content": content})
    return {"message": message, "history": history}, None


def check_rate_limit(request):
    address = request.META.get("REMOTE_ADDR", "unknown")
    digest = hashlib.sha256(address.encode("utf-8", "ignore")).hexdigest()[:24]
    key = f"dumara-ai-chat:{digest}"
    try:
        if cache.add(key, 1, timeout=RATE_WINDOW_SECONDS):
            return None
        count = cache.incr(key)
        if count > RATE_LIMIT:
            return JsonResponse({"code": "rate_limited", "message": "You've sent several messages. Please wait a minute and try again."}, status=429)
    except Exception:
        # Fail closed if the configured cache/rate limiter is unavailable.
        return JsonResponse({"code": "temporarily_unavailable", "message": "Dumara AI is temporarily unavailable. Please try again shortly."}, status=503)
    return None
