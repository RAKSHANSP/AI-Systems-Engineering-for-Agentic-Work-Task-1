"""Prompt Chaining Stage 1: Product Information Analyzer Agent."""

from __future__ import annotations

from typing import Any

from engine.comparison_engine import build_dynamic_comparison_matrix
from engine.specification_normalizer import normalize_product_record
from utils.helpers import format_inr


def run_product_analyzer(products: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Stage 1 Agent:
    - Validates product info
    - Identifies categories
    - Extracts and normalizes specifications
    - Identifies missing information without fabricating values
    """
    normalized_records = [normalize_product_record(p) for p in products]
    matrix = build_dynamic_comparison_matrix(products)

    analyzed_products: list[dict[str, Any]] = []
    missing_summary: list[str] = []

    for rec in normalized_records:
        missing = list(rec["missing_fields"])
        if rec["rating"] is None:
            missing.append("Rating")
        if rec["warranty"] == "Not provided":
            missing.append("Warranty")

        if missing:
            missing_summary.append(f"{rec['name']}: missing {', '.join(missing)}")

        analyzed_products.append(
            {
                "id": rec["id"],
                "name": rec["name"],
                "brand": rec["brand"],
                "category": rec["category"],
                "price": rec["price"],
                "price_formatted": format_inr(rec["price"]),
                "rating": rec["rating"] if rec["rating"] is not None else "Not provided",
                "warranty": rec["warranty"],
                "features": rec["features"],
                "specifications_raw": rec["specifications_raw"],
                "normalized_specs": rec["normalized_specs"],
                "missing_fields": missing,
            }
        )

    return {
        "agent_name": "Product Information Analyzer",
        "stage": 1,
        "status": "completed",
        "categories_identified": matrix["categories_detected"],
        "is_cross_category": matrix["is_cross_category"],
        "analyzed_products": analyzed_products,
        "comparison_matrix": matrix,
        "missing_information": missing_summary or ["All core fields provided."],
        "unit_warnings": matrix["unit_warnings"],
    }
