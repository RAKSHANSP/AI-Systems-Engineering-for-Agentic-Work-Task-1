"""Category-independent dynamic product comparison engine."""

from __future__ import annotations

from typing import Any

from engine.specification_normalizer import (
    NormalizedSpecValue,
    check_unit_compatibility,
    normalize_product_record,
    normalize_spec_value,
)
from utils.helpers import format_inr, load_categories_config


def resolve_spec_direction(spec_name: str, category: str, categories_cfg: dict[str, Any]) -> str:
    """Determine whether higher or lower numeric value is better for a spec field."""
    lower_spec = spec_name.strip().lower()
    cat_cfg = categories_cfg.get(category, {})
    directions = cat_cfg.get("spec_directions", {})
    for key, direction in directions.items():
        if key.lower() == lower_spec or key.lower() in lower_spec:
            return direction

    # Category-independent fallback rules
    if any(w in lower_spec for w in ("price", "cost", "weight", "consumption", "power", "noise", "latency")):
        return "lower_better"
    return "higher_better"


def build_dynamic_comparison_matrix(products: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Build a dynamic comparison table across 2-4 products from the same or different categories.
    Handles missing values, unit normalization, incompatible units, and field differences.
    """
    categories_cfg = load_categories_config()
    normalized_products = [normalize_product_record(p) for p in products]

    # Collect union of all specification keys preserving order
    all_spec_keys: list[str] = []
    for prod in normalized_products:
        for key in prod["specifications_raw"]:
            if key not in all_spec_keys:
                all_spec_keys.append(key)

    # Identify compatible vs category-specific keys
    unique_categories = sorted({p["category"] for p in normalized_products})
    is_cross_category = len(unique_categories) > 1
    primary_category = unique_categories[0] if len(unique_categories) == 1 else "Cross-Category"

    rows: list[dict[str, Any]] = []
    unit_warnings: list[str] = []

    # Always include core universal rows first: Brand, Category, Price, Rating, Warranty
    rows.append(
        {
            "field": "Category",
            "type": "categorical",
            "values": {p["name"]: p["category"] for p in normalized_products},
            "leader": "N/A",
            "has_difference": len(unique_categories) > 1,
            "comparable": True,
            "note": "Cross-category comparison" if is_cross_category else "Same category",
        }
    )
    rows.append(
        {
            "field": "Brand",
            "type": "categorical",
            "values": {p["name"]: p["brand"] for p in normalized_products},
            "leader": "N/A",
            "has_difference": len({p["brand"] for p in normalized_products}) > 1,
            "comparable": True,
            "note": "",
        }
    )

    priced = [(p["name"], p["price"]) for p in normalized_products if p["price"] is not None]
    price_leader = "Insufficient data"
    if priced:
        min_price = min(priced, key=lambda x: x[1])[1]
        cheapest = [n for n, v in priced if v == min_price]
        price_leader = cheapest[0] if len(cheapest) == 1 else "Tie"
    rows.append(
        {
            "field": "Price",
            "type": "numeric",
            "values": {p["name"]: format_inr(p["price"]) for p in normalized_products},
            "leader": price_leader,
            "has_difference": len({p["price"] for p in normalized_products}) > 1,
            "comparable": True,
            "note": "Lowest price preferred",
        }
    )

    rated = [(p["name"], p["rating"]) for p in normalized_products if p["rating"] is not None]
    rating_leader = "Not provided"
    if rated:
        max_r = max(rated, key=lambda x: x[1])[1]
        top_r = [n for n, v in rated if v == max_r]
        rating_leader = top_r[0] if len(top_r) == 1 else "Tie"
    rows.append(
        {
            "field": "Rating",
            "type": "numeric",
            "values": {
                p["name"]: f"{p['rating']}/5" if p["rating"] is not None else "Not provided"
                for p in normalized_products
            },
            "leader": rating_leader,
            "has_difference": len({p["rating"] for p in normalized_products}) > 1,
            "comparable": True,
            "note": "Higher rating preferred",
        }
    )

    rows.append(
        {
            "field": "Warranty",
            "type": "categorical",
            "values": {p["name"]: p["warranty"] for p in normalized_products},
            "leader": "N/A",
            "has_difference": len({p["warranty"] for p in normalized_products}) > 1,
            "comparable": True,
            "note": "",
        }
    )

    # Dynamic specification rows
    for spec_key in all_spec_keys:
        raw_vals = {
            p["name"]: p["specifications_raw"].get(spec_key, "Not provided")
            for p in normalized_products
        }
        norm_objs: list[tuple[str, NormalizedSpecValue]] = [
            (name, normalize_spec_value(val)) for name, val in raw_vals.items()
        ]

        compatible, warning = check_unit_compatibility([n for _, n in norm_objs])
        if not compatible and warning:
            unit_warnings.append(f"{spec_key}: {warning}")

        numeric_candidates = [
            (name, n.numeric_value)
            for name, n in norm_objs
            if not n.is_missing and n.numeric_value is not None
        ]

        leader = "N/A"
        note = ""
        field_type = "categorical"

        if not compatible:
            leader = "Incompatible units"
            note = warning or "Units cannot be directly compared."
        elif len(numeric_candidates) >= 2:
            field_type = "numeric"
            direction = resolve_spec_direction(spec_key, primary_category, categories_cfg)
            if direction == "lower_better":
                best_val = min(numeric_candidates, key=lambda x: x[1])[1]
                note = "Lower is better"
            else:
                best_val = max(numeric_candidates, key=lambda x: x[1])[1]
                note = "Higher is better"
            winners = [n for n, v in numeric_candidates if v == best_val]
            leader = winners[0] if len(winners) == 1 else "Tie"
        elif all(n.is_missing for _, n in norm_objs):
            leader = "Not provided"

        display_vals = {
            name: (n.raw_text if not n.is_missing else "Not provided")
            for name, n in norm_objs
        }
        rows.append(
            {
                "field": spec_key,
                "type": field_type,
                "values": display_vals,
                "leader": leader,
                "has_difference": len(set(display_vals.values())) > 1,
                "comparable": compatible,
                "note": note,
            }
        )

    return {
        "products": normalized_products,
        "categories_detected": unique_categories,
        "is_cross_category": is_cross_category,
        "specification_keys": all_spec_keys,
        "rows": rows,
        "unit_warnings": unit_warnings,
    }
