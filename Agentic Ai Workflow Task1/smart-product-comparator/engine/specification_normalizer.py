"""Dynamic specification parser and unit normalizer supporting any product category."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Canonical unit dimensions & multipliers to a common base unit per dimension
UNIT_DIMENSIONS: dict[str, tuple[str, float]] = {
    # Storage / Memory
    "tb": ("data_gb", 1024.0),
    "gb": ("data_gb", 1.0),
    "mb": ("data_gb", 1.0 / 1024.0),
    # Mass / Weight
    "kg": ("mass_g", 1000.0),
    "g": ("mass_g", 1.0),
    "grams": ("mass_g", 1.0),
    # Frequency
    "ghz": ("freq_mhz", 1000.0),
    "mhz": ("freq_mhz", 1.0),
    "hz": ("refresh_hz", 1.0),
    # Energy / Battery
    "wh": ("energy_wh", 1.0),
    "kwh": ("energy_kwh", 1.0),
    "mah": ("charge_mah", 1.0),
    "w": ("power_w", 1.0),
    # Time / Battery Hours
    "hours": ("time_hr", 1.0),
    "hour": ("time_hr", 1.0),
    "hrs": ("time_hr", 1.0),
    "hr": ("time_hr", 1.0),
    "h": ("time_hr", 1.0),
    # Volume
    "l": ("volume_l", 1.0),
    "liter": ("volume_l", 1.0),
    "liters": ("volume_l", 1.0),
    "litre": ("volume_l", 1.0),
    "litres": ("volume_l", 1.0),
    # Display / Length
    "inch": ("length_in", 1.0),
    "inches": ("length_in", 1.0),
    '"': ("length_in", 1.0),
    "mm": ("length_mm", 1.0),
    # Camera / Resolution / Speed / Rating / Noise
    "mp": ("megapixels", 1.0),
    "rpm": ("speed_rpm", 1.0),
    "db": ("sound_db", 1.0),
    "star": ("stars", 1.0),
    "stars": ("stars", 1.0),
    "nits": ("brightness_nits", 1.0),
    "degrees": ("angle_deg", 1.0),
    "degree": ("angle_deg", 1.0),
}


@dataclass(frozen=True)
class NormalizedSpecValue:
    """Normalized representation of a product specification value."""

    raw_text: str
    is_missing: bool
    numeric_value: float | None
    base_unit_dimension: str | None
    unit_label: str | None
    categorical_text: str


_UNIT_REGEX = re.compile(
    r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*"
    r"(tb|gb|mb|kg|grams|g|ghz|mhz|hz|wh|kwh|mah|w|hours|hour|hrs|hr|h|liters|litres|liter|litre|l|inches|inch|mm|mp|rpm|db|stars|star|nits|degrees|degree)?\b",
    flags=re.IGNORECASE,
)


def normalize_spec_value(raw_value: Any) -> NormalizedSpecValue:
    """
    Parse a raw specification value into a comparable numeric + canonical unit dimension.
    Never invents missing values; marks empty or unknown entries as is_missing=True.
    """
    if raw_value is None:
        return NormalizedSpecValue("Not provided", True, None, None, None, "Not provided")

    text = str(raw_value).strip()
    if not text or text.lower() in {"unknown", "not provided", "n/a", "na", "none", "-", "tbd"}:
        return NormalizedSpecValue("Not provided", True, None, None, None, "Not provided")

    matches = list(_UNIT_REGEX.finditer(text))
    best_num: float | None = None
    best_dim: str | None = None
    best_unit: str | None = None

    for m in matches:
        num_str = m.group(1).replace(",", "")
        unit_raw = (m.group(2) or "").lower()
        try:
            raw_num = float(num_str)
        except ValueError:
            continue

        if unit_raw and unit_raw in UNIT_DIMENSIONS:
            dim, mult = UNIT_DIMENSIONS[unit_raw]
            best_num = round(raw_num * mult, 4)
            best_dim = dim
            best_unit = unit_raw
            break
        elif best_num is None:
            best_num = raw_num
            best_dim = "unitless"
            best_unit = None

    return NormalizedSpecValue(
        raw_text=text,
        is_missing=False,
        numeric_value=best_num,
        base_unit_dimension=best_dim,
        unit_label=best_unit,
        categorical_text=text,
    )


def check_unit_compatibility(values: list[NormalizedSpecValue]) -> tuple[bool, str | None]:
    """
    Verify that numeric values for the same specification share compatible unit dimensions.
    Returns (is_compatible, warning_message_or_none).
    """
    dims = {
        v.base_unit_dimension
        for v in values
        if not v.is_missing and v.numeric_value is not None and v.base_unit_dimension not in (None, "unitless")
    }
    if len(dims) > 1:
        return False, f"Incompatible measurement units detected across products ({', '.join(sorted(dims))})."
    return True, None


def normalize_product_record(product: dict[str, Any]) -> dict[str, Any]:
    """Normalize a product dictionary's specifications, price, rating, and warranty."""
    raw_specs = product.get("specifications") or {}
    normalized_specs: dict[str, dict[str, Any]] = {}
    missing_fields: list[str] = []

    for key, val in raw_specs.items():
        norm = normalize_spec_value(val)
        if norm.is_missing:
            missing_fields.append(key)
        normalized_specs[key] = {
            "raw_text": norm.raw_text,
            "is_missing": norm.is_missing,
            "numeric_value": norm.numeric_value,
            "base_unit_dimension": norm.base_unit_dimension,
            "unit_label": norm.unit_label,
        }

    raw_price = product.get("price")
    price_num: float | None = None
    if raw_price not in (None, "", "Not provided", "Unknown"):
        try:
            p = float(raw_price)
            if p > 0:
                price_num = p
        except (TypeError, ValueError):
            price_num = None
    if price_num is None:
        missing_fields.append("Price")

    raw_rating = product.get("rating")
    rating_num: float | None = None
    if raw_rating not in (None, "", "Not provided"):
        try:
            r = float(raw_rating)
            if 0 <= r <= 5:
                rating_num = round(r, 2)
        except (TypeError, ValueError):
            rating_num = None

    return {
        "id": product.get("id", ""),
        "name": product.get("name", "Unnamed Product"),
        "brand": product.get("brand", "Unspecified"),
        "category": product.get("category", "General"),
        "price": price_num,
        "rating": rating_num,
        "warranty": product.get("warranty") or "Not provided",
        "features": list(product.get("features") or []),
        "specifications_raw": dict(raw_specs),
        "normalized_specs": normalized_specs,
        "missing_fields": missing_fields,
        "is_sample": bool(product.get("is_sample", False)),
    }
