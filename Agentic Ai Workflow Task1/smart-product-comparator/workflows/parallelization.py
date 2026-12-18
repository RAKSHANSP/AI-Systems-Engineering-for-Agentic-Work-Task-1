"""Workflow 3: Parallelization via concurrent.futures.ThreadPoolExecutor + Result Aggregator."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from agents.feature_comparison import run_parallel_feature_quality_agent
from agents.performance_agent import run_parallel_performance_agent
from agents.price_analysis import run_parallel_price_agent
from engine.comparison_engine import build_dynamic_comparison_matrix
from engine.scoring_engine import score_products_weighted
from utils.validators import validate_and_normalize_weights


def aggregate_parallel_results(
    products: list[dict[str, Any]],
    price_result: dict[str, Any],
    performance_result: dict[str, Any],
    feature_result: dict[str, Any],
    weights: dict[str, float],
    budget: float | None = None,
) -> dict[str, Any]:
    """
    Separate Result Aggregator:
    Collects independent outputs from all 3 concurrent agents, merges them using
    validated user preference weights, and generates the final recommendation.
    """
    matrix = build_dynamic_comparison_matrix(products)
    scoring = score_products_weighted(matrix, weights=weights, budget=budget)

    price_by_name = {r["product_name"]: r for r in price_result["product_prices"]}
    perf_by_name = {r["product_name"]: r for r in performance_result["product_performance"]}
    feat_by_name = {r["product_name"]: r for r in feature_result["assessments"]}

    combined_table: list[dict[str, Any]] = []
    for r in scoring["ranked_products"]:
        name = r["product_name"]
        combined_table.append(
            {
                "rank": r["rank"],
                "product_name": name,
                "overall_score": r["overall_score"],
                "price_formatted": price_by_name[name]["price_formatted"],
                "budget_status": r["budget_status"],
                "price_score": price_by_name[name]["price_score"],
                "performance_score": perf_by_name[name]["performance_score"],
                "feature_quality_score": feat_by_name[name]["feature_quality_score"],
                "tier": perf_by_name[name]["tier"],
                "advantages": feat_by_name[name]["advantages"][:3],
                "disadvantages": feat_by_name[name]["disadvantages"][:2],
            }
        )

    winner = combined_table[0]
    reasoning = (
        f"**{winner['product_name']}** achieved the highest aggregated score (**{winner['overall_score']}/100**) "
        f"under weights Price {weights['price']}%, Performance {weights['performance']}%, Features {weights['features']}%. "
        f"Across the 3 concurrent agents: Lowest price = {price_result['lowest_priced_product']}, "
        f"Top performance = {performance_result['best_performance_product']}, "
        f"Best features/quality = {feature_result['best_feature_quality_product']}."
    )

    return {
        "aggregator_name": "Parallel Result Aggregator",
        "weights_applied": weights,
        "recommended_product": winner["product_name"],
        "overall_score": winner["overall_score"],
        "aggregated_ranking": combined_table,
        "comparison_matrix": matrix,
        "reasoning": reasoning,
        "scoring_explanation": scoring["scoring_explanation"],
    }


def execute_parallelization_workflow(
    products: list[dict[str, Any]],
    weights: dict[str, float] | None = None,
    budget: float | None = None,
) -> dict[str, Any]:
    """
    Execute Price, Performance, and Feature & Quality agents concurrently using
    concurrent.futures.ThreadPoolExecutor on the identical original product dataset.
    """
    normalized_weights = validate_and_normalize_weights(weights)
    prefs = {"weights": normalized_weights, "budget": budget}

    wall_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=3, thread_name_prefix="parallel-agent") as executor:
        # Submit all 3 independent agents simultaneously with deep-ish copies/shared read-only dataset
        future_price = executor.submit(run_parallel_price_agent, list(products), prefs)
        future_perf = executor.submit(run_parallel_performance_agent, list(products), prefs)
        future_feat = executor.submit(run_parallel_feature_quality_agent, list(products), prefs)

        price_out = future_price.result()
        perf_out = future_perf.result()
        feat_out = future_feat.result()

    total_wall_seconds = round(time.perf_counter() - wall_start, 4)
    sum_agent_seconds = round(
        price_out["duration_seconds"] + perf_out["duration_seconds"] + feat_out["duration_seconds"],
        4,
    )

    aggregated = aggregate_parallel_results(
        products=products,
        price_result=price_out,
        performance_result=perf_out,
        feature_result=feat_out,
        weights=normalized_weights,
        budget=budget,
    )

    return {
        "workflow": "Parallelization",
        "execution_mode": "concurrent.futures.ThreadPoolExecutor (3 workers)",
        "total_wall_seconds": total_wall_seconds,
        "sum_of_agent_seconds": sum_agent_seconds,
        "worker_threads": [
            price_out["thread_name"],
            perf_out["thread_name"],
            feat_out["thread_name"],
        ],
        "agents": {
            "price_analysis": price_out,
            "performance_analysis": perf_out,
            "feature_quality_analysis": feat_out,
        },
        "aggregated_result": aggregated,
    }
