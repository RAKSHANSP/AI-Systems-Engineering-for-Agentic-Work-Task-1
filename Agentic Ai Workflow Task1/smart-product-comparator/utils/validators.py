"""Input validation helpers for products, comparison requests, weights, and queries."""

from __future__ import annotations

from typing import Any

from config import Config
from utils.helpers import get_product_by_id


class ValidationError(ValueError):
    """Raised when API or workflow inputs fail validation."""


def validate_manual_product_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a manually entered product dictionary."""
    if not isinstance(payload, dict) or not payload:
        raise ValidationError("Manual product payload cannot be empty.")

    name = str(payload.get("name", "")).strip()
    if not name:
        raise ValidationError("Product name is required.")

    category = str(payload.get("category", "")).strip()
    if not category:
        raise ValidationError("Product category is required.")

    brand = str(payload.get("brand", "")).strip() or "Custom / Unspecified"

    raw_price = payload.get("price")
    price: float | None = None
    if raw_price not in (None, "", "Not provided", "Unknown"):
        try:
            price = float(str(raw_price).replace(",", "").replace("₹", "").replace("$", "").strip())
        except ValueError as exc:
            raise ValidationError(f"Invalid numerical price value: '{raw_price}'.") from exc
        if price < 0:
            raise ValidationError("Price cannot be negative.")
        if price == 0:
            price = None

    raw_specs = payload.get("specifications")
    if raw_specs is None:
        specs: dict[str, str] = {}
    elif isinstance(raw_specs, dict):
        specs = {
            str(k).strip(): str(v).strip()
            for k, v in raw_specs.items()
            if str(k).strip() and str(v).strip()
        }
    else:
        raise ValidationError("Specifications must be an object/dictionary of key-value pairs.")

    raw_features = payload.get("features") or []
    if isinstance(raw_features, str):
        features = [f.strip() for f in raw_features.split(",") if f.strip()]
    elif isinstance(raw_features, list):
        features = [str(f).strip() for f in raw_features if str(f).strip()]
    else:
        raise ValidationError("Features must be a list of strings.")

    if not specs and not features:
        raise ValidationError("Provide at least one specification or feature for the product.")

    raw_rating = payload.get("rating")
    rating: float | None = None
    if raw_rating not in (None, "", "Not provided"):
        try:
            rating = float(raw_rating)
        except (TypeError, ValueError) as exc:
            raise ValidationError(f"Invalid numerical rating value: '{raw_rating}'.") from exc
        if not (0.0 <= rating <= 5.0):
            raise ValidationError("Rating must be between 0 and 5.")

    warranty = str(payload.get("warranty", "")).strip() or "Not provided"

    return {
        "id": str(payload.get("id", "")).strip() or None,
        "name": name,
        "brand": brand,
        "category": category,
        "price": price,
        "rating": rating,
        "warranty": warranty,
        "specifications": specs,
        "features": features,
        "is_sample": bool(payload.get("is_sample", False)),
    }


def resolve_products_for_comparison(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Resolve 2-4 products from either product_ids, inline product dicts, or a mix of both.
    Rejects duplicates, <2 products, or >4 products.
    """
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")

    resolved: list[dict[str, Any]] = []
    seen_keys: set[str] = set()

    for pid in payload.get("product_ids") or []:
        prod = get_product_by_id(str(pid).strip())
        if prod is None:
            raise ValidationError(f"Product ID '{pid}' was not found in the dataset.")
        key = prod["id"].lower()
        if key in seen_keys:
            raise ValidationError(f"Duplicate product selected: '{prod['name']}'.")
        seen_keys.add(key)
        resolved.append(prod)

    for idx, raw_prod in enumerate(payload.get("products") or [], start=1):
        if isinstance(raw_prod, dict) and raw_prod.get("id") and not raw_prod.get("specifications"):
            prod = get_product_by_id(str(raw_prod["id"]))
            if prod is None:
                raise ValidationError(f"Product ID '{raw_prod['id']}' was not found.")
            key = prod["id"].lower()
        else:
            prod = validate_manual_product_payload(raw_prod)
            if not prod.get("id"):
                prod["id"] = f"inline-{idx}-{prod['name'].lower().replace(' ', '-')}"
            key = prod["name"].strip().lower()

        if key in seen_keys:
            raise ValidationError(f"Duplicate product detected: '{prod['name']}'.")
        seen_keys.add(key)
        resolved.append(prod)

    if len(resolved) < Config.MIN_COMPARE_PRODUCTS:
        raise ValidationError(
            f"Please select or enter at least {Config.MIN_COMPARE_PRODUCTS} products to compare."
        )
    if len(resolved) > Config.MAX_COMPARE_PRODUCTS:
        raise ValidationError(
            f"Please compare at most {Config.MAX_COMPARE_PRODUCTS} products at a time."
        )

    return resolved


def validate_and_normalize_weights(raw_weights: dict[str, Any] | None) -> dict[str, float]:
    """
    Validate non-negative preference weights and normalize them to sum to 100.0.
    Falls back to default weights if omitted.
    """
    if not raw_weights:
        return dict(Config.DEFAULT_WEIGHTS)

    if not isinstance(raw_weights, dict):
        raise ValidationError("Preference weights must be a JSON object.")

    parsed: dict[str, float] = {}
    for key in ("price", "performance", "features"):
        val = raw_weights.get(key, Config.DEFAULT_WEIGHTS[key])
        try:
            num = float(val)
        except (TypeError, ValueError) as exc:
            raise ValidationError(f"Invalid numerical weight for '{key}': '{val}'.") from exc
        if num < 0:
            raise ValidationError(f"Preference weight for '{key}' cannot be negative.")
        parsed[key] = num

    total = sum(parsed.values())
    if total <= 0:
        raise ValidationError("At least one preference weight must be greater than 0.")

    normalized = {k: round((v / total) * 100.0, 2) for k, v in parsed.items()}
    # Ensure exact 100.00 sum after rounding
    diff = round(100.0 - sum(normalized.values()), 2)
    if diff != 0:
        top_key = max(normalized, key=lambda k: normalized[k])
        normalized[top_key] = round(normalized[top_key] + diff, 2)
    return normalized


def validate_budget(raw_budget: Any) -> float | None:
    """Validate optional user budget limit."""
    if raw_budget in (None, "", 0, "0"):
        return None
    try:
        val = float(str(raw_budget).replace(",", "").replace("₹", "").strip())
    except ValueError as exc:
        raise ValidationError(f"Invalid budget value: '{raw_budget}'.") from exc
    if val < 0:
        raise ValidationError("Budget cannot be negative.")
    return val if val > 0 else None
