"""Feature Comparison & Quality Analysis Agent (used in Prompt Chaining Stage 2 and Parallelization Worker 3)."""

from __future__ import annotations

import threading
import time
from typing import Any

from engine.comparison_engine import build_dynamic_comparison_matrix
from engine.scoring_engine import score_products_weighted
from utils.helpers import load_categories_config


def run_feature_comparison(stage1_output: dict[str, Any]) -> dict[str, Any]:
    """
    Prompt Chaining Stage 2 Agent:
    Receives Stage 1's actual structured output, compares category-specific and general specs,
    and identifies strongest features, weaker specs, and meaningful differences.
    """
    matrix = stage1_output["comparison_matrix"]
    analyzed_products = stage1_output["analyzed_products"]
    categories_cfg = load_categories_config()
    categories = stage1_output["categories_identified"]
    primary_cat = categories[0] if len(categories) == 1 else "Cross-Category"
    cat_key_specs = categories_cfg.get(primary_cat, {}).get("key_specs", [])

    # Score features cleanly
    scoring = score_products_weighted(
        matrix=matrix,
        weights={"price": 0.0, "performance": 30.0, "features": 70.0},
    )
    score_by_name = {r["product_name"]: r for r in scoring["ranked_products"]}

    meaningful_diffs: list[dict[str, Any]] = []
    for row in matrix["rows"]:
        if row["field"] in ("Category", "Brand", "Price"):
            continue
        if row["has_difference"]:
            meaningful_diffs.append(
                {
                    "field": row["field"],
                    "values": row["values"],
                    "leader": row["leader"],
                    "note": row["note"],
                }
            )

    per_product_analysis: list[dict[str, Any]] = []
    for prod in analyzed_products:
        name = prod["name"]
        strongest: list[str] = []
        weaker: list[str] = []

        for row in matrix["rows"]:
            if row["leader"] == name and row["field"] not in ("Price",):
                strongest.append(f"Leads in {row['field']}: {row['values'].get(name)}")
            elif (
                row["leader"] not in ("N/A", "Tie", "Not provided", "Insufficient data", "Incompatible units", name)
                and row["field"] not in ("Price", "Category", "Brand")
            ):
                val = row["values"].get(name, "Not provided")
                if val != "Not provided":
                    weaker.append(f"Trails in {row['field']} ({val} vs leader {row['leader']})")

        if prod["features"]:
            strongest.extend([f"Feature: {f}" for f in prod["features"][:3]])

        per_product_analysis.append(
            {
                "product_name": name,
                "feature_score": score_by_name[name]["feature_score"],
                "strongest_features": strongest or ["Meets baseline provided specifications"],
                "weaker_specifications": weaker or ["No lagging numeric specifications detected"],
                "missing_specs": prod["missing_fields"],
            }
        )

    best_feat_prod = max(per_product_analysis, key=lambda x: x["feature_score"])["product_name"]

    return {
        "agent_name": "Feature Comparison Agent",
        "stage": 2,
        "status": "completed",
        "primary_category": primary_cat,
        "category_key_specs_checked": cat_key_specs or matrix["specification_keys"],
        "product_feature_analyses": per_product_analysis,
        "meaningful_differences": meaningful_diffs,
        "strongest_feature_product": best_feat_prod,
        "unit_warnings": matrix["unit_warnings"],
    }


def run_parallel_feature_quality_agent(
    products: list[dict[str, Any]],
    preferences: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Parallelization Worker 3:
    Executes independently on the original product dataset & preferences.
    Analyzes features, ratings, warranty, build quality indicators, and pros/cons.
    """
    _ = preferences
    start_ts = time.perf_counter()
    thread_name = threading.current_thread().name
    time.sleep(0.03)  # Realistic concurrent I/O/compute simulation

    matrix = build_dynamic_comparison_matrix(products)
    scoring = score_products_weighted(matrix, {"price": 0.0, "performance": 20.0, "features": 80.0})
    score_map = {r["product_name"]: r["feature_score"] for r in scoring["ranked_products"]}

    assessments: list[dict[str, Any]] = []
    for prod in matrix["products"]:
        name = prod["name"]
        pros: list[str] = [f"Includes: {f}" for f in prod["features"][:4]]
        cons: list[str] = []

        if prod["rating"] is not None:
            if prod["rating"] >= 4.5:
                pros.append(f"High user rating ({prod['rating']}/5)")
            elif prod["rating"] < 4.2:
                cons.append(f"Lower comparative rating ({prod['rating']}/5)")
        else:
            cons.append("Rating not provided")

        if prod["warranty"] != "Not provided":
            pros.append(f"Warranty: {prod['warranty']}")
        else:
            cons.append("Warranty not provided")

        material_or_build = (
            prod["specifications_raw"].get("Material")
            or prod["specifications_raw"].get("Type")
            or "Not explicitly specified"
        )
        if any("aluminum" in str(f).lower() or "mil-std" in str(f).lower() or "ip68" in str(f).lower() for f in prod["features"]):
            pros.append("Build quality / durability indicator verified in features")

        for row in matrix["rows"]:
            if row["leader"] == name and row["field"] not in ("Price",):
                pros.append(f"Leads in {row['field']} ({row['values'].get(name)})")

        if not pros:
            pros.append("Meets baseline product feature set")
        if not cons:
            cons.append("No major feature or quality omissions noted")

        assessments.append(
            {
                "product_name": name,
                "feature_quality_score": score_map[name],
                "rating": prod["rating"] if prod["rating"] is not None else "Not provided",
                "warranty": prod["warranty"],
                "build_indicator": material_or_build,
                "advantages": pros,
                "disadvantages": cons,
            }
        )

    best_quality = max(assessments, key=lambda x: x["feature_quality_score"])["product_name"]
    duration = round(time.perf_counter() - start_ts, 4)

    return {
        "agent_name": "Feature & Quality Analysis Agent",
        "thread_name": thread_name,
        "duration_seconds": duration,
        "assessments": assessments,
        "best_feature_quality_product": best_quality,
        "summary": f"Evaluated features, ratings, and warranties across {len(assessments)} products; leader: {best_quality}.",
    }
