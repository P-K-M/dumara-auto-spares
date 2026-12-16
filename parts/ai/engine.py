"""Dumara AI orchestration and tightly-scoped read-only function tools."""
import json
import logging

from django.urls import reverse
from .catalogue import search_catalogue, serialize_part
from .compatibility import verify_fitment
from .config import MAX_OUTPUT_TOKENS, OPENAI_MODEL
from .prompts import SYSTEM_INSTRUCTIONS
from .provider import create_response

logger = logging.getLogger(__name__)

TOOLS = [
    {
        "type": "function",
        "name": "search_dumara_catalogue",
        "description": "Search Dumara's active parts catalogue by part name, part number, brand, category, OE number or vehicle terms. Use for product availability/catalogue questions. This is read-only.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "verify_dumara_fitment",
        "description": "Check whether Dumara's recorded fitment database links a part to a specified vehicle. Use for compatibility questions. Supply empty strings for unknown details; do not infer missing details.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "make": {"type": "string"},
                "model": {"type": "string"},
                "year": {"type": "string"},
                "engine": {"type": "string"},
                "part_query": {"type": "string"},
            },
            "required": ["make", "model", "year", "engine", "part_query"],
            "additionalProperties": False,
        },
    },
]


def _tool_search(query):
    parts = search_catalogue(query, limit=8)
    products = [serialize_part(part) for part in parts]
    return {
        "source": "dumara_catalogue",
        "message": f"Found {len(products)} matching catalogue record(s). A catalogue match is not confirmation of vehicle compatibility or current stock.",
        "products": products,
    }


def _run_tool(name, arguments):
    if name == "search_dumara_catalogue":
        query = arguments.get("query", "")
        if not isinstance(query, str) or not query.strip() or len(query) > 300:
            return {"error": "A valid, shorter catalogue search query is required."}
        return _tool_search(query.strip())

    if name == "verify_dumara_fitment":
        values = {}
        for key in ("make", "model", "year", "engine", "part_query"):
            value = arguments.get(key, "")
            if not isinstance(value, str) or len(value) > 100:
                return {"error": "Invalid vehicle or part details."}
            values[key] = value.strip()
        return verify_fitment(**values)

    return {"error": "This tool is not available."}


def _extract_text(response_data):
    chunks = []
    for item in response_data.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text" and isinstance(content.get("text"), str):
                chunks.append(content["text"])
    return "\n".join(chunks).strip()


def _safe_tool_arguments(raw):
    try:
        value = json.loads(raw or "{}")
    except (TypeError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def run_dumara_ai(history, current_message):
    input_items = []
    for item in history:
        input_items.append({"role": item["role"], "content": item["content"]})
    input_items.append({"role": "user", "content": current_message})

    products_by_url = {}
    latest_fitment = None
    for _round in range(3):
        response_data = create_response({
            "model": OPENAI_MODEL,
            "instructions": SYSTEM_INSTRUCTIONS,
            "input": input_items,
            "tools": TOOLS,
            "tool_choice": "auto",
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "store": False,
        })
        output_items = response_data.get("output", [])
        calls = [item for item in output_items if item.get("type") == "function_call"]
        if not calls:
            message = _extract_text(response_data)
            if not message:
                message = "I couldn't complete that response. Please rephrase your question or contact the Dumara team."
            return {
                "message": message,
                "products": list(products_by_url.values())[:8],
                "fitment": latest_fitment,
            }

        # Preserve all output items, including reasoning items, when continuing a tool call.
        input_items.extend(output_items)
        for call in calls:
            call_id = call.get("call_id")
            name = call.get("name", "")
            arguments = _safe_tool_arguments(call.get("arguments", "{}"))
            result = _run_tool(name, arguments)
            if isinstance(result, dict):
                for product in result.get("products", []):
                    if product.get("url"):
                        products_by_url[product["url"]] = product
                if "status" in result:
                    latest_fitment = result
            input_items.append({
                "type": "function_call_output",
                "call_id": call_id,
                "output": json.dumps(result, ensure_ascii=False),
            })

    # A tool loop should terminate quickly; do not make unbounded provider calls.
    return {
        "message": "I found some information, but couldn't complete the answer in this turn. Please narrow the question or contact the Dumara team.",
        "products": list(products_by_url.values())[:8],
        "fitment": latest_fitment,
    }
