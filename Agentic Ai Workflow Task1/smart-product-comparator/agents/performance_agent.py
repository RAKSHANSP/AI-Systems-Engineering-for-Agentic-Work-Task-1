"""Parallelization Worker 2: Performance Analysis Agent."""

from __future__ import annotations

import threading
import time
from typing import Any

from engine.comparison_engine import build_dynamic_comparison_matrix
from engine.scoring_engine import score_products_weighted


def run_parallel_performance_agent(
    products: list[dict[str, Any]],
    preferences: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Parallelization Worker 2:
    Executes independently on the original product dataset & user preferences.
    Compares CPU/SoC, RAM, storage, battery, speed/efficiency, and identifies the top performer.
    """
    _ = preferences
    start_ts = time.perf_counter()
    thread_name = threading.current_thread().name
    time.sleep(0.03)

    matrix = build_dynamic_comparison_matrix(products)
    scoring = score_products_weighted(matrix, {"price": 0.0, "performance": 100.0, "features": 0.0})
    perf_scores = {r["product_name"]: r["performance_score"] for r in scoring["ranked_products"]}

    evaluations: list[dict[str, Any]] = []
    for prod in matrix["products"]:
        name = prod["name"]
        raw = prod["specifications_raw"]
        highlights: list[str] = []
        for k in ("Processor", "RAM", "Storage", "GPU", "Battery", "Battery Life", "Power Consumption", "Energy Rating", "Spin Speed", "Max Load Capacity"):
            if k in raw and str(raw[k]).strip():
                highlights.append(f"{k}: {raw[k]}")

        evaluations.append(
            {
                "product_name": name,
                "performance_score": perf_scores[name],
                "key_performance_specs": highlights or [f"{k}: {v}" for k, v in list(raw.items())[:4]],
                "tier": (
                    "High Performance"
                    if perf_scores[name] >= 80
                    else ("Balanced Performance" if perf_scores[name] >= 65 else "Entry Performance")
                ),
            }
        )

    best_perf = max(evaluations, key=lambda x: x["performance_score"])["product_name"]
    duration = round(time.perf_counter() - start_ts, 4)

    return {
        "agent_name": "Performance Analysis Agent",
        "thread_name": thread_name,
        "duration_seconds": duration,
        "best_performance_product": best_perf,
        "product_performance": evaluations,
        "summary": f"Strongest technical performance product: {best_perf} ({perf_scores[best_perf]}/100).",
    }
