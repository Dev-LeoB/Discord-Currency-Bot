from decimal import Decimal
from ..i18n import UserError


def convert(value, source, target, units):
    origin, destination = units[source], units[target]
    if origin["category"] != destination["category"]:
        raise UserError("unit_category")
    if source == target:
        return value
    # Apply the conversion through the base unit, preserving exact ratios.
    numerator = (value - Decimal(origin.get("offset", "0"))) * Decimal(origin["factor"])
    numerator *= Decimal(destination.get("divisor", "1"))
    denominator = Decimal(origin.get("divisor", "1")) * Decimal(destination["factor"])
    return numerator / denominator + Decimal(destination.get("offset", "0"))


def format_measurement(value):
    return f"{value:.8f}".rstrip("0").rstrip(".") if abs(value) >= Decimal("0.00000001") or not value else f"{value:.6g}"
