"""Read-only catalogue search and safe product serialization."""

import re

from django.db.models import Q
from django.urls import reverse

from parts.models import Part, Fitment, OENumber


STOP_WORDS = {
    "a", "an", "and", "for", "find", "get", "i", "in", "is", "it",
    "me", "my", "need", "of", "on", "part", "please", "search", "the",
    "to", "with", "looking", "want", "do", "you", "have", "can", "show",
    "vehicle", "car",
}


def _tokens(query):
    words = re.findall(
        r"[A-Za-z0-9][A-Za-z0-9._/-]{1,}",
        str(query or ""),
    )
    result = []
    for word in words:
        if word.casefold() not in STOP_WORDS and word.casefold() not in result:
            result.append(word.casefold())
    return result[:10]


def search_catalogue(query, limit=8):
    """Find and rank catalogue candidates using batched related-record reads."""
    tokens = _tokens(query)
    if not tokens:
        return []

    candidate_filter = Q()

    for token in tokens:
        candidate_filter |= (
            Q(name__icontains=token)
            | Q(part_number__icontains=token)
            | Q(description__icontains=token)
            | Q(category__name__icontains=token)
            | Q(brand__name__icontains=token)
            | Q(oe_numbers__oe_number__icontains=token)
            | Q(oe_numbers__manufacturer__icontains=token)
            | Q(fitments__vehicle__make__icontains=token)
            | Q(fitments__vehicle__model__icontains=token)
            | Q(fitments__vehicle__year_range__icontains=token)
            | Q(fitments__vehicle__engine__icontains=token)
        )

    # Keep brake pad and brake shoe searches within their own categories.
    query_words = set(tokens)
    if "brake" in query_words and query_words.intersection({"shoe", "shoes"}):
        candidate_filter &= Q(category__name__icontains="shoe")
    elif "brake" in query_words and query_words.intersection({"pad", "pads"}):
        candidate_filter &= Q(category__name__icontains="pad")

    # Do not prefetch hundreds of related rows in one Django operation.
    candidates = list(
        Part.objects.filter(is_active=True)
        .filter(candidate_filter)
        .select_related("category", "brand")
        .distinct()[:300]
    )

    if not candidates:
        return []

    part_ids = [part.pk for part in candidates]
    fitment_text_by_part = {part_id: [] for part_id in part_ids}
    oe_text_by_part = {part_id: [] for part_id in part_ids}

    # Small batches avoid SQLite expression-tree limits during related lookups.
    batch_size = 80

    for start in range(0, len(part_ids), batch_size):
        batch_ids = part_ids[start:start + batch_size]

        fitment_rows = (
            Fitment.objects.filter(part_id__in=batch_ids)
            .values_list(
                "part_id",
                "vehicle__make",
                "vehicle__model",
                "vehicle__year_range",
                "vehicle__engine",
            )
        )

        for part_id, make, model, year_range, engine in fitment_rows:
            fitment_text_by_part[part_id].append(
                f"{make} {model} {year_range} {engine}"
            )

        oe_rows = (
            OENumber.objects.filter(part_id__in=batch_ids)
            .values_list("part_id", "oe_number", "manufacturer")
        )

        for part_id, oe_number, manufacturer in oe_rows:
            oe_text_by_part[part_id].append(
                f"{oe_number} {manufacturer}"
            )

    def score(part):
        name = (part.name or "").casefold()
        number = (part.part_number or "").casefold()
        description = (part.description or "").casefold()
        category = (
            part.category.name if part.category else ""
        ).casefold()
        brand = (
            part.brand.name if part.brand else ""
        ).casefold()

        fitment_text = " ".join(
            fitment_text_by_part[part.pk]
        ).casefold()

        oe_text = " ".join(
            oe_text_by_part[part.pk]
        ).casefold()

        total = 0

        for token in tokens:
            if token in number:
                total += 12
            if token in name:
                total += 8
            if token in category:
                total += 7
            if token in brand:
                total += 5
            if token in oe_text:
                total += 10
            if token in fitment_text:
                total += 3
            if token in description:
                total += 1

        return total

    ranked = sorted(
        ((score(part), part) for part in candidates),
        key=lambda item: (
            -item[0],
            (item[1].name or "").casefold(),
            item[1].part_number or "",
        ),
    )

    selected = [
        part for points, part in ranked
        if points > 0
    ][:max(1, min(int(limit), 20))]

    return selected


def serialize_part(part):
    try:
        image_url = part.image.url if part.image else ""
    except (ValueError, OSError):
        image_url = ""

    try:
        url = reverse("parts:part_detail", args=[part.part_number])
    except Exception:
        url = ""

    price = part.price
    quantity = part.quantity or 0

    return {
        "name": part.name,
        "part_number": part.part_number,
        "brand": part.brand.name if part.brand else "",
        "category": part.category.name if part.category else "",
        "image": image_url,
        "url": url,
        "price_label": (
            "Price on request"
            if price is None or price <= 0
            else f"KES {price:,.2f}"
        ),
        "stock_label": (
            "Availability to be confirmed"
            if quantity <= 0
            else f"{quantity} available"
        ),
    }
