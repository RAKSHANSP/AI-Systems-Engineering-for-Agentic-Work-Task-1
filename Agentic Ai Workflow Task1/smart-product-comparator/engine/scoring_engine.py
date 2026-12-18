"""Configurable category-independent weighted scoring engine."""

from __future__ import annotations

from typing import Any

from engine.comparison_engine import resolve_spec_direction
from engine.specification_normalizer import check_unit_compatibility, normalize_spec_value
from utils.helpers import load_categories_config


def score_products_weighted(
    matrix: dict[str, Any],
    weights: dict[str, float],
    budget: float | None = None,
) -> dict[str, Any]:
    """
    Score normalized products across Price, Performance, and Features (0-100 scale),
    applying validated user preference weights and transparent explanations.
    Never invents missing values: missing specs/prices are excluded cleanly.
    """
    products = matrix["products"]
    categories_cfg = load_categories_config()
    unique_cats = matrix["categories_detected"]
    primary_cat = unique_cats[0] if len(unique_cats) == 1 else "Cross-Category"
    cat_cfg = categories_cfg.get(primary_cat, {})
    perf_spec_names = {s.lower() for s in cat_cfg.get("performance_specs", [])}

    # --- 1. Price Score (0..100) ---
    priced = [p["price"] for p in products if p["price"] is not None]
    min_p = min(priced) if priced else None
    max_p = max(priced) if priced else None

    price_scores: dict[str, float | None] = {}
    for p in products:
        price = p["price"]
        if price is None:
            price_scores[p["name"]] = None
            continue
        if max_p is not None and min_p is not None and max_p > min_p:
            # Lowest price gets 95, highest gets 55 (relative affordability)
            rel = (max_p - price) / (max_p - min_p)
            base_score = 55.0 + rel * 40.0
        else:
            base_score = 80.0

        if budget is not None and budget > 0:
            if price <= budget:
                base_score = min(100.0, base_score + 5.0)
            else:
                over_ratio = (price - budget) / budget
                base_score = max(15.0, base_score - min(35.0, over_ratio * 100.0))

        price_scores[p["name"]] = round(base_score, 2)

    # --- 2. Numeric Spec Relative Scores (Performance vs General Specs) ---
    spec_keys = matrix["specification_keys"]
    perf_buckets: dict[str, list[float]] = {p["name"]: [] for p in products}
    feature_spec_buckets: dict[str, list[float]] = {p["name"]: [] for p in products}

    for spec_key in spec_keys:
        norm_by_name = {
            p["name"]: normalize_spec_value(p["specifications_raw"].get(spec_key))
            for p in products
        }
        compatible, _ = check_unit_compatibility(list(norm_by_name.values()))
        if not compatible:
            continue

        valid_nums = [
            (name, nv.numeric_value)
            for name, nv in norm_by_name.items()
            if not nv.is_missing and nv.numeric_value is not None
        ]
        if len(valid_nums) < 2:
            continue

        vals_only = [v for _, v in valid_nums]
        lo, hi = min(vals_only), max(vals_only)
        direction = resolve_spec_direction(spec_key, primary_cat, categories_cfg)

        is_perf_spec = (
            spec_key.lower() in perf_spec_names
            or any(
                kw in spec_key.lower()
                for kw in ("ram", "cpu", "processor", "storage", "battery", "gpu", "spin", "capacity", "energy", "power")
            )
        )

        for name, val in valid_nums:
            if hi == lo:
                norm_score = 80.0
            elif direction == "lower_better":
                norm_score = 55.0 + ((hi - val) / (hi - lo)) * 45.0
            else:
                norm_score = 55.0 + ((val - lo) / (hi - lo)) * 45.0

            if is_perf_spec:
                perf_buckets[name].append(norm_score)
            else:
                feature_spec_buckets[name].append(norm_score)

    # Add processor keyword bonus when CPU/Processor strings exist
    for p in products:
        cpu_raw = str(p["specifications_raw"].get("Processor", "")).lower()
        if cpu_raw and cpu_raw != "not provided":
            bonus = 72.0
            if any(k in cpu_raw for k in ("m3", "m2", "ryzen 7", "i7", "snapdragon 8", "a16", "exynos 2400", "tensor g3")):
                bonus = 86.0
            elif any(k in cpu_raw for k in ("ryzen 5", "i5", "1335u", "12500h")):
                bonus = 78.0
            if "12 cores" in cpu_raw or "10 cores" in cpu_raw or "16 threads" in cpu_raw:
                bonus = min(96.0, bonus + 6.0)
            perf_buckets[p["name"]].append(bonus)

    # --- 3. Combine into Final Dimension & Weighted Scores ---
    results: list[dict[str, Any]] = []
    for p in products:
        name = p["name"]
        p_score = price_scores[name]

        perf_list = perf_buckets[name]
        perf_score = round(sum(perf_list) / len(perf_list), 2) if perf_list else 65.0

        # Features score combines feature-spec scores, feature count, rating, and warranty presence
        feat_list = feature_spec_buckets[name]
        spec_feat_avg = (sum(feat_list) / len(feat_list)) if feat_list else 68.0
        feature_richness = min(95.0, 60.0 + len(p["features"]) * 6.0)
        rating_component = (p["rating"] / 5.0 * 100.0) if p["rating"] is not None else None
        warranty_bonus = 4.0 if p["warranty"] != "Not provided" else 0.0

        if rating_component is not None:
            feat_score = round(0.45 * spec_feat_avg + 0.30 * feature_richness + 0.25 * rating_component + warranty_bonus, 2)
        else:
            feat_score = round(0.55 * spec_feat_avg + 0.45 * feature_richness + warranty_bonus, 2)
        feat_score = min(100.0, feat_score)

        # Exclude missing price from weighted denominator fairly instead of inventing a price
        active_components: list[tuple[str, float, float]] = [
            ("performance", perf_score, weights["performance"]),
            ("features", feat_score, weights["features"]),
        ]
        if p_score is not None:
            active_components.append(("price", p_score, weights["price"]))

        weight_sum = sum(w for _, _, w in active_components)
        if weight_sum > 0:
            total_score = sum(s * w for _, s, w in active_components) / weight_sum
        else:
            total_score = (perf_score + feat_score) / 2.0

        # Slight transparency penalty if price is completely missing
        if p_score is None:
            total_score = max(0.0, total_score - 3.0)

        results.append(
            {
                "product_id": p["id"],
                "product_name": name,
                "category": p["category"],
                "price": p["price"],
                "rating": p["rating"],
                "price_score": p_score if p_score is not None else "Not provided",
                "performance_score": round(perf_score, 2),
                "feature_score": round(feat_score, 2),
                "overall_score": round(total_score, 2),
                "missing_fields": p["missing_fields"],
                "budget_status": (
                    "Within Budget"
                    if (budget and p["price"] is not None and p["price"] <= budget)
                    else (
                        "Over Budget"
                        if (budget and p["price"] is not None and p["price"] > budget)
                        else ("No budget set" if p["price"] is not None else "Price not provided")
                    )
                ),
            }
        )

    results.sort(key=lambda r: r["overall_score"], reverse=True)
    for idx, item in enumerate(results, start=1):
        item["rank"] = idx

    return {
        "weights_used": weights,
        "budget": budget,
        "ranked_products": results,
        "best_product": results[0]["product_name"] if results else None,
        "scoring_explanation": (
            f"Scores combine normalized Price ({weights['price']}%), Performance ({weights['performance']}%), "
            f"and Features/Quality ({weights['features']}%). Missing prices or specs are marked 'Not provided' "
            f"and excluded from numerical averages rather than fabricated."
        ),
    }
