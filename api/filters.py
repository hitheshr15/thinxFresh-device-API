from decimal import Decimal, InvalidOperation
from datetime import datetime

from django.db.models import Q
from rest_framework.exceptions import ValidationError


ALLOWED_QUERY_PARAMS = {
    "search",
    "device_type",
    "device_status",
    "movement_status",
    "location_type",
    "is_online",
    "is_charging",
    "battery_min",
    "battery_max",
    "temperature_min",
    "temperature_max",
    "reported_from",
    "reported_to",
    "ordering",
    "page",
    "page_size",
}


def filter_devices(qs, qp):

    # Repeated parameters
    keys = list(qp.keys())

    if any(len(qp.getlist(k)) != 1 for k in keys):
        raise ValidationError({
            "query": ["Repeated parameters are not allowed."]
        })

    # Unknown parameters
    unknown = set(keys) - ALLOWED_QUERY_PARAMS

    if unknown:
        raise ValidationError({
            "query": [
                f"Unknown parameter(s): {', '.join(sorted(unknown))}."
            ]
        })

    # Search
    if "search" in qp:
        term = qp["search"]

        qs = qs.filter(
            Q(device_id__icontains=term)
            | Q(device_name__icontains=term)
            | Q(serial_number__icontains=term)
        )

    # Choice filters
    choices = {
        "device_type": ["TF6", "TF6S"],
        "device_status": ["AVAILABLE", "IN_TRIP", "MAINTENANCE"],
        "movement_status": ["MOVING", "IDLE"],
        "location_type": ["GPS", "WIFI", "CELL"],
    }

    for field, valid in choices.items():
        if field in qp:
            if qp[field] not in valid:
                raise ValidationError({
                    field: ["Invalid value."]
                })

            qs = qs.filter(**{field: qp[field]})

    # Boolean filters
    for field in ("is_online", "is_charging"):
        if field in qp:
            if qp[field] not in ("true", "false"):
                raise ValidationError({
                    field: ["Must be lowercase true or false."]
                })

            qs = qs.filter(
                **{field: qp[field] == "true"}
            )

    # Numeric range filters
    range_filters = [
        ("battery_min", "battery_percentage", 0, 100, "gte"),
        ("battery_max", "battery_percentage", 0, 100, "lte"),
        ("temperature_min", "temperature", -80, 100, "gte"),
        ("temperature_max", "temperature", -80, 100, "lte"),
    ]

    values = {}

    for key, field, low, high, lookup in range_filters:
        if key in qp:
            try:
                value = Decimal(qp[key])
            except (InvalidOperation, ValueError):
                raise ValidationError({
                    key: ["Must be numeric."]
                })

            if not value.is_finite() or value < low or value > high:
                raise ValidationError({
                    key: [f"Must be between {low} and {high}."]
                })

            values[key] = value

            qs = qs.filter(
                **{f"{field}__{lookup}": value}
            )

    # Validate range order
    for minimum, maximum, error_key, message in [
        (
            "battery_min",
            "battery_max",
            "battery_range",
            "battery_min cannot exceed battery_max."
        ),
        (
            "temperature_min",
            "temperature_max",
            "temperature_range",
            "temperature_min cannot exceed temperature_max."
        ),
    ]:
        if minimum in values and maximum in values:
            if values[minimum] > values[maximum]:
                raise ValidationError({
                    error_key: [message]
                })

    # Reported date/time filters
    date_values = {}

    for key in ("reported_from", "reported_to"):
        if key in qp:
            try:
                dt = datetime.fromisoformat(
                    qp[key].replace("Z", "+00:00")
                )

                if dt.tzinfo is None or dt.utcoffset() is None:
                    raise ValueError

            except (ValueError, TypeError):
                raise ValidationError({
                    key: ["Use timezone-aware ISO 8601."]
                })

            date_values[key] = dt

            lookup = "gte" if key == "reported_from" else "lte"

            qs = qs.filter(
                **{f"last_reported_at__{lookup}": dt}
            )

    if (
        "reported_from" in date_values
        and "reported_to" in date_values
        and date_values["reported_from"] > date_values["reported_to"]
    ):
        raise ValidationError({
            "reported_range": [
                "reported_from cannot exceed reported_to."
            ]
        })

    # Ordering
    allowed_order = [
        "device_name",
        "battery_percentage",
        "last_reported_at",
        "created_at",
    ]

    ordering = qp.get("ordering", "-created_at")
    order = ordering.lstrip("-")

    if order not in allowed_order:
        raise ValidationError({
            "ordering": ["Unsupported ordering field."]
        })

    qs = qs.order_by(ordering, "id")

    return qs