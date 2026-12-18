"""Workflow 1: Sequential 4-Agent Prompt Chaining Pipeline."""

from __future__ import annotations

import time
from typing import Any

from agents.feature_comparison import run_feature_comparison
from agents.price_analysis import run_price_analysis_stage
from agents.product_analyzer import run_product_analyzer
from agents.recommendation import run_recommendation_stage
from utils.validators import validate_and_normalize_weights


def execute_prompt_chaining(
    products: list[dict[str, Any]],
    weights: dict[str, float] | None = None,
    budget: float | None = None,
) -> dict[str, Any]:
    """
    Execute the 4-stage sequential Prompt Chaining workflow:
    User Input -> Product Analyzer -> Feature Comparison -> Price & Value -> Final Recommendation
    """
    normalized_weights = validate_and_normalize_weights(weights)
    stages_trace: list[dict[str, Any]] = []

    # Stage 1: Product Information Analyzer
    t0 = time.perf_counter()
    stage1_out = run_product_analyzer(products)
    stages_trace.append(
        {
            "sequence": 1,
            "agent_name": stage1_out["agent_name"],
            "status": stage1_out["status"],
            "duration_seconds": round(time.perf_counter() - t0, 4),
            "input_summary": f"{len(products)} raw product entries",
            "output": {
                "categories_identified": stage1_out["categories_identified"],
                "is_cross_category": stage1_out["is_cross_category"],
                "analyzed_products": stage1_out["analyzed_products"],
                "missing_information": stage1_out["missing_information"],
                "unit_warnings": stage1_out["unit_warnings"],
            },
        }
    )

    # Stage 2: Feature Comparison Agent (receives Stage 1 output)
    t1 = time.perf_counter()
    stage2_out = run_feature_comparison(stage1_out)
    stages_trace.append(
        {
            "sequence": 2,
            "agent_name": stage2_out["agent_name"],
            "status": stage2_out["status"],
            "duration_seconds": round(time.perf_counter() - t1, 4),
            "input_summary": f"Stage 1 output ({len(stage1_out['analyzed_products'])} normalized products)",
            "output": stage2_out,
        }
    )

    # Stage 3: Price & Value Analysis Agent (receives Stage 1 + Stage 2 outputs)
    t2 = time.perf_counter()
    stage3_out = run_price_analysis_stage(stage1_out, stage2_out, budget=budget)
    stages_trace.append(
        {
            "sequence": 3,
            "agent_name": stage3_out["agent_name"],
            "status": stage3_out["status"],
            "duration_seconds": round(time.perf_counter() - t2, 4),
            "input_summary": f"Stage 1 prices + Stage 2 feature scores (budget={budget})",
            "output": stage3_out,
        }
    )

    # Stage 4: Final Recommendation Agent (receives Stage 1 + Stage 2 + Stage 3 outputs)
    t3 = time.perf_counter()
    stage4_out = run_recommendation_stage(
        stage1_output=stage1_out,
        stage2_output=stage2_out,
        stage3_output=stage3_out,
        weights=normalized_weights,
        budget=budget,
    )
    stages_trace.append(
        {
            "sequence": 4,
            "agent_name": stage4_out["agent_name"],
            "status": stage4_out["status"],
            "duration_seconds": round(time.perf_counter() - t3, 4),
            "input_summary": f"Stage 1-3 outputs + weights {normalized_weights}",
            "output": stage4_out,
        }
    )

    return {
        "workflow": "Prompt Chaining",
        "stages": stages_trace,
        "comparison_matrix": stage1_out["comparison_matrix"],
        "final_recommendation": stage4_out,
    }
