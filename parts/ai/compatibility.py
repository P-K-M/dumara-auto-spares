"""Conservative fitment checks against Dumara's recorded Vehicle/Fitment rows."""

import re
from datetime import date

from parts.models import Fitment, Vehicle
from .catalogue import serialize_part


def _normal(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


def _year_value(value):
    """Convert YYYY, YY or MM/YY into a four-digit year."""
    value = str(value or "").strip()
    if "/" in value:
        value = value.split("/")[-1]

    if not value.isdigit():
        return None

    number = int(value)

    if len(value) == 4:
        return number if 1900 <= number <= 2099 else None

    if len(value) == 2:
        # Automotive catalogue convention: 70-99 = 1970-1999;
        # 00-69 = 2000-2069.
        return 1900 + number if number >= 70 else 2000 + number

    return None


def _year_is_in_range(year_text, year_range):
    """Only confirm years when the stored range gives a usable boundary."""
    try:
        target = int(year_text)
    except (TypeError, ValueError):
        return False

    raw = str(year_range or "").strip()
    if not raw:
        return False

    if "-" not in raw:
        parsed = _year_value(raw)
        return parsed == target if parsed else False

    start_text, end_text = raw.split("-", 1)
    start_text = start_text.strip()
    end_text = end_text.strip()

    # An unknown starting boundary is too ambiguous to confirm.
    if not start_text:
        return False

    start_year = _year_value(start_text)
    if start_year is None:
        return False

    # An explicitly open end means the record continues to the present.
    end_year = _year_value(end_text) if end_text else date.today().year
    if end_year is None or end_year < start_year:
        return False

    return start_year <= target <= end_year


def _engine_codes(value):
    """Return exact engine-code variants from comma-separated catalogue data."""
    result = set()

    for item in re.split(r"[,;]", str(value or "")):
        item = item.strip()
        if not item:
            continue

        normal = _normal(item)
        if normal:
            result.add(normal)

        # KF(T/C) may also be supplied by a customer as KF.
        base = re.split(r"[\(\s]", item, maxsplit=1)[0]
        base = _normal(base)
        if base:
            result.add(base)

    return result


def _capacity_cc(value):
    """Normalise litre and cc-style engine capacities to cubic centimetres."""
    match = re.search(r"\d+(?:[.,]\d+)?", str(value or ""))
    if not match:
        return None

    try:
        number = float(match.group(0).replace(",", "."))
    except ValueError:
        return None

    if number <= 10:
        number *= 1000

    return round(number)


def _engine_matches(supplied, vehicle_engine, capacity, model_type):
    supplied = str(supplied or "").strip()
    if not supplied:
        return False

    supplied_codes = _engine_codes(supplied)
    recorded_codes = (
        _engine_codes(vehicle_engine)
        | _engine_codes(model_type)
    )

    if supplied_codes & recorded_codes:
        return True

    supplied_capacity = _capacity_cc(supplied)
    recorded_capacity = _capacity_cc(capacity)

    if supplied_capacity is not None and recorded_capacity is not None:
        return abs(supplied_capacity - recorded_capacity) <= 50

    return False


def verify_fitment(make, model, year="", engine="", part_query="", limit=8):
    make = str(make or "").strip()
    model = str(model or "").strip()

    if not make or not model:
        return {
            "status": "needs_vehicle",
            "message": "Please provide the vehicle make and model.",
            "matches": [],
        }

    vehicles = list(
        Vehicle.objects.filter(make__iexact=make, model__iexact=model)
    )

    if not vehicles:
        return {
            "status": "no_recorded_vehicle",
            "message": (
                "Dumara has no exact vehicle record for that make and model. "
                "Please check the spelling or provide the chassis/model code."
            ),
            "matches": [],
        }

    if not year:
        return {
            "status": "needs_year",
            "message": (
                "I found this vehicle in Dumara's records. "
                "Please provide its model year to narrow the recorded fitment."
            ),
            "year_ranges": sorted({v.year_range for v in vehicles if v.year_range})[:8],
            "matches": [],
        }

    if not str(year).isdigit() or len(str(year)) != 4:
        return {
            "status": "needs_year",
            "message": "Please provide the vehicle's four-digit model year.",
            "matches": [],
        }

    year_vehicles = [
        vehicle for vehicle in vehicles
        if _year_is_in_range(year, vehicle.year_range)
    ]

    if not year_vehicles:
        return {
            "status": "no_recorded_year_match",
            "message": (
                "I found the make and model, but Dumara's recorded year ranges "
                "do not confirm that model year."
            ),
            "year_ranges": sorted({v.year_range for v in vehicles if v.year_range})[:8],
            "matches": [],
        }

    fitments = Fitment.objects.filter(
        vehicle__in=year_vehicles,
        part__is_active=True,
    ).select_related(
        "part", "part__brand", "part__category", "vehicle"
    )

    if part_query:
        terms = re.findall(
            r"[A-Za-z0-9][A-Za-z0-9._/-]{1,}",
            str(part_query),
        )[:6]

        if terms:
            from django.db.models import Q

            part_filter = Q()
            for term in terms:
                part_filter |= (
                    Q(part__name__icontains=term)
                    | Q(part__part_number__icontains=term)
                    | Q(part__category__name__icontains=term)
                    | Q(part__brand__name__icontains=term)
                    | Q(part__oe_numbers__oe_number__icontains=term)
                )
            fitments = fitments.filter(part_filter)

    rows = list(fitments.distinct()[:200])

    if not rows:
        return {
            "status": "no_recorded_fitment",
            "message": (
                "Dumara's current fitment records do not show a matching part "
                "for that vehicle and year. This does not prove that no "
                "compatible part exists; the team can check further."
            ),
            "matches": [],
        }

    if not engine:
        engine_options = sorted({
            " / ".join(
                item for item in [
                    row.vehicle.engine, row.capacity, row.model_type
                ] if item
            )
            for row in rows
        })[:8]

        return {
            "status": "needs_engine",
            "message": (
                "Dumara has recorded fitments for this vehicle and year. "
                "Please provide the engine code or capacity before treating "
                "a match as confirmed."
            ),
            "engine_options": engine_options,
            "matches": [],
        }

    matched = [
        row for row in rows
        if _engine_matches(
            engine,
            row.vehicle.engine,
            row.capacity,
            row.model_type,
        )
    ]

    if not matched:
        engine_options = sorted({
            " / ".join(
                item for item in [
                    row.vehicle.engine, row.capacity, row.model_type
                ] if item
            )
            for row in rows
        })[:8]

        return {
            "status": "engine_not_confirmed",
            "message": (
                "The vehicle and year appear in Dumara's records, but the "
                "engine details supplied do not match a recorded engine or "
                "capacity. Please check the vehicle documents."
            ),
            "engine_options": engine_options,
            "matches": [],
        }

    unique_parts = {}
    for row in matched:
        unique_parts.setdefault(row.part_id, row)

    matches = []
    for row in list(unique_parts.values())[:max(1, min(int(limit), 20))]:
        product = serialize_part(row.part)
        product["fitment_record"] = {
            "vehicle": str(row.vehicle),
            "engine": row.vehicle.engine,
            "capacity": row.capacity,
            "model_type": row.model_type,
        }
        matches.append(product)

    return {
        "status": "recorded_fitment_match",
        "message": (
            "Dumara's database contains a matching recorded vehicle/year/"
            "engine fitment for these parts. This is a catalogue record, "
            "not a separate manufacturer guarantee. Confirm the part number "
            "before purchase."
        ),
        "matches": matches,
    }
