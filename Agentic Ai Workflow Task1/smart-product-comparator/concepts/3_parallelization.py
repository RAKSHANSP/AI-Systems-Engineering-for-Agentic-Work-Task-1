"""Concept 3: Standalone runnable demo of Workflow 3 (Parallelization with ThreadPoolExecutor)."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.helpers import load_all_products
from workflows.parallelization import execute_parallelization_workflow


def main() -> None:
    """Run Price, Performance, and Feature & Quality agents concurrently and aggregate results."""
    catalog = {p["id"]: p for p in load_all_products(include_manual=False)}
    selected_products = [
        catalog["lp-dell-inspiron-15"],
        catalog["lp-lenovo-ideapad-slim5"],
        catalog["lp-asus-tuf-f15"],
    ]

    res = execute_parallelization_workflow(
        products=selected_products,
        weights={"price": 35, "performance": 35, "features": 30},
        budget=65000,
    )

    print("=== WORKFLOW 3: PARALLELIZATION (ThreadPoolExecutor) ===")
    print(f"Mode: {res['execution_mode']}")
    print(f"Worker Threads: {res['worker_threads']}")
    print(f"Wall Time: {res['total_wall_seconds']}s | Sum of Agent Times: {res['sum_of_agent_seconds']}s")

    for key, agent_out in res["agents"].items():
        print(f"\n[{agent_out['agent_name']} | {agent_out['thread_name']} | {agent_out['duration_seconds']}s]")
        print(agent_out["summary"])

    agg = res["aggregated_result"]
    print("\n=== RESULT AGGREGATOR ===")
    print(f"Recommended: {agg['recommended_product']} ({agg['overall_score']}/100)")
    print(agg["reasoning"])


if __name__ == "__main__":
    main()
