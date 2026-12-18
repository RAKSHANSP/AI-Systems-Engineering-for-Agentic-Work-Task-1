"""Price & Value Analysis Agent (used in Prompt Chaining Stage 3 and Parallelization Worker 1)."""

from __future__ import annotations

import threading
import time
from typing import Any

from engine.comparison_engine import build_dynamic_comparison_matrix
from engine.scoring_engine import score_products_weighted
from utils.helpers import format_inr


def run_price_analysis_stage(
    stage1_output: dict[str, Any],
    stage2_output: dict[str, Any],
    budget: float | None = None,
) -> dict[str, Any]:
    """
    Prompt Chaining Stage 3 Agent:
    Receives Stage 1 & Stage 2 outputs, compares prices, calculates differences,
    evaluates value for money & price-to-feature scores, and flags budget-friendly options.
    """
    analyzed = stage1_output["analyzed_products"]
    feat_map = {
        p["product_name"]: p["feature_score"]
        for p in stage2_output["product_feature_analyses"]
    }

    priced_items = [p for p in analyzed if p["price"] is not None]
    min_price = min((p["price"] for p in priced_items), default=None)
    max_price = max((p["price"] for p in priced_items), default=None)

    evaluations: list[dict[str, Any]] = []
    for prod in analyzed:
        name = prod["name"]
        price = prod["price"]
        feat_score = feat_map.get(name, 70.0)

        if price is None:
            evaluations.append(
                {
                    "product_name": name,
                    "price": None,
                    "price_formatted": "Not provided",
                    "difference_from_lowest": "Not provided",
                    "budget_status": "Price not provided",
                    "price_to_feature_score": "Not provided",
                    "value_verdict": "Cannot calculate price-to-feature value without a stated price.",
                }
            )
            continue

        diff_low = price - min_price if min_price is not None else 0.0
        if max_price is not None and min_price is not None and max_price > min_price:
            affordability = 55.0 + ((max_price - price) / (max_price - min_price)) * 45.0
        else:
            affordability = 80.0

        # Combine affordability and Stage 2 feature score for value-for-money score
        value_score = round(0.50 * affordability + 0.50 * feat_score, 2)

        if budget and budget > 0:
            if price <= budget:
                b_status = f"Within budget ({format_inr(budget - price)} below limit)"
            else:
                b_status = f"Over budget ({format_inr(price - budget)} above limit)"
                value_score = round(max(20.0, value_score - 15.0), 2)
        else:
            b_status = "Budget-friendly" if diff_low == 0 else f"+{format_inr(diff_low)} vs lowest"

        evaluations.append(
            {
                "product_name": name,
                "price": price,
                "price_formatted": format_inr(price),
                "difference_from_lowest": "Lowest priced" if diff_low == 0 else f"+{format_inr(diff_low)}",
                "budget_status": b_status,
                "price_to_feature_score": value_score,
                "value_verdict": f"Value score {value_score}/100 (Feature score {feat_score}/100 at {format_inr(price)}).",
            }
        )

    scored_val = [e for e in evaluations if isinstance(e["price_to_feature_score"], (int, float))]
    best_value = max(scored_val, key=lambda x: x["price_to_feature_score"])["product_name"] if scored_val else "Insufficient data"
    lowest_prod = min(priced_items, key=lambda x: x["price"])["name"] if priced_items else "Not provided"

    return {
        "agent_name": "Price & Value Analysis Agent",
        "stage": 3,
        "status": "completed",
        "lowest_priced_product": lowest_prod,
        "best_value_product": best_value,
        "price_spread": format_inr(max_price - min_price) if (max_price and min_price) else "Not provided",
        "product_price_evaluations": evaluations,
    }


def run_parallel_price_agent(
    products: list[dict[str, Any]],
    preferences: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Parallelization Worker 1:
    Executes independently on the original product dataset & user preferences.
    """
    start_ts = time.perf_counter()
    thread_name = threading.current_thread().name
    time.sleep(0.03)

    prefs = preferences or {}
    budget = prefs.get("budget")
    matrix = build_dynamic_comparison_matrix(products)
    scoring = score_products_weighted(matrix, {"price": 100.0, "performance": 0.0, "features": 0.0}, budget=budget)

    priced = [p for p in matrix["products"] if p["price"] is not None]
    min_p = min((p["price"] for p in priced), default=None)
    max_p = max((p["price"] for p in priced), default=None)
    lowest_name = min(priced, key=lambda x: x["price"])["name"] if priced else "Not provided"

    rows: list[dict[str, Any]] = []
    score_lookup = {r["product_name"]: r for r in scoring["ranked_products"]}
    for p in matrix["products"]:
        name = p["name"]
        price = p["price"]
        diff_note = (
            "Lowest priced"
            if (price is not None and min_p is not None and price == min_p)
            else (f"+{format_inr(price - min_p)} above lowest" if (price is not None and min_p is not None) else "Not provided")
        )
        rows.append(
            {
                "product_name": name,
                "price_formatted": format_inr(price),
                "price_difference": diff_note,
                "budget_status": score_lookup[name]["budget_status"],
                "price_score": score_lookup[name]["price_score"],
            }
        )

    duration = round(time.perf_counter() - start_ts, 4)
    return {
        "agent_name": "Price Analysis Agent",
        "thread_name": thread_name,
        "duration_seconds": duration,
        "lowest_priced_product": lowest_name,
        "price_spread": format_inr(max_p - min_p) if (max_p and min_p) else "Not provided",
        "product_prices": rows,
        "summary": f"Lowest-priced option: {lowest_name} (Spread: {format_inr(max_p - min_p) if (max_p and min_p) else 'Not provided'}).",
    }
