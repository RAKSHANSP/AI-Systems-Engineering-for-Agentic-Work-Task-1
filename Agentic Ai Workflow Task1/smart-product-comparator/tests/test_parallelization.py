"""Tests for Workflow 3: Concurrent Parallelization with ThreadPoolExecutor."""

from __future__ import annotations

import threading
import time

from utils.helpers import load_all_products
from workflows import parallelization


def test_parallelization_executes_concurrently_and_aggregates(monkeypatch):
    catalog = {p["id"]: p for p in load_all_products(include_manual=False)}
    products = [
        catalog["lp-dell-inspiron-15"],
        catalog["lp-lenovo-ideapad-slim5"],
        catalog["lp-asus-tuf-f15"],
    ]

    # Track concurrent overlap across the 3 worker threads using a Barrier
    barrier = threading.Barrier(3, timeout=3.0)
    orig_price = parallelization.run_parallel_price_agent
    orig_perf = parallelization.run_parallel_performance_agent
    orig_feat = parallelization.run_parallel_feature_quality_agent

    def wrapped_price(*args, **kwargs):
        barrier.wait()
        return orig_price(*args, **kwargs)

    def wrapped_perf(*args, **kwargs):
        barrier.wait()
        return orig_perf(*args, **kwargs)

    def wrapped_feat(*args, **kwargs):
        barrier.wait()
        return orig_feat(*args, **kwargs)

    monkeypatch.setattr(parallelization, "run_parallel_price_agent", wrapped_price)
    monkeypatch.setattr(parallelization, "run_parallel_performance_agent", wrapped_perf)
    monkeypatch.setattr(parallelization, "run_parallel_feature_quality_agent", wrapped_feat)

    res = parallelization.execute_parallelization_workflow(
        products,
        weights={"price": 40, "performance": 35, "features": 25},
        budget=65000,
    )

    # All 3 threads had to hit barrier simultaneously — proving true concurrent execution
    assert len(set(res["worker_threads"])) == 3
    assert "price_analysis" in res["agents"]
    assert "performance_analysis" in res["agents"]
    assert "feature_quality_analysis" in res["agents"]

    agg = res["aggregated_result"]
    assert agg["aggregator_name"] == "Parallel Result Aggregator"
    assert agg["recommended_product"] in {p["name"] for p in products}
    assert len(agg["aggregated_ranking"]) == 3
    assert agg["reasoning"]
