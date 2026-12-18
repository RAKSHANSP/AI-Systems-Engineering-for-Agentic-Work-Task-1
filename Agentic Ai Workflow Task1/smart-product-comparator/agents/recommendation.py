"""Prompt Chaining Stage 4: Final Recommendation Agent."""

from __future__ import annotations

from typing import Any

from engine.scoring_engine import score_products_weighted
from utils.helpers import format_inr


def run_recommendation_stage(
    stage1_output: dict[str, Any],
    stage2_output: dict[str, Any],
    stage3_output: dict[str, Any],
    weights: dict[str, float],
    budget: float | None = None,
) -> dict[str, Any]:
    """
    Stage 4 Agent:
    Receives Stage 1, Stage 2, and Stage 3 outputs plus user preference weights,
    computes the final recommendation, explains why it was chosen, and notes
    situations where an alternative product is preferable.
    """
    matrix = stage1_output["comparison_matrix"]
    scoring = score_products_weighted(matrix, weights=weights, budget=budget)
    ranked = scoring["ranked_products"]

    feat_map = {p["product_name"]: p for p in stage2_output["product_feature_analyses"]}
    price_map = {p["product_name"]: p for p in stage3_output["product_price_evaluations"]}

    winner = ranked[0]
    w_name = winner["product_name"]
    w_feat = feat_map.get(w_name, {})
    w_price = price_map.get(w_name, {})

    why_selected = (
        f"{w_name} ranked #1 with an overall weighted score of {winner['overall_score']}/100 "
        f"(Price: {w_price.get('price_formatted', 'Not provided')}, "
        f"Performance: {winner['performance_score']}/100, Features: {winner['feature_score']}/100). "
        f"Key advantages: {'; '.join(w_feat.get('strongest_features', [])[:3])}."
    )

    alternatives: list[str] = []
    for alt in ranked[1:]:
        a_name = alt["product_name"]
        a_price = price_map.get(a_name, {})
        a_feat = feat_map.get(a_name, {})
        if a_name == stage3_output.get("lowest_priced_product"):
            alternatives.append(
                f"Choose {a_name} if lowest upfront cost ({a_price.get('price_formatted')}) is your top priority."
            )
        elif a_name == stage2_output.get("strongest_feature_product"):
            alternatives.append(
                f"Choose {a_name} if maximum feature set ({a_feat.get('feature_score')}/100) outweighs price differences."
            )
        else:
            alternatives.append(
                f"Consider {a_name} (score {alt['overall_score']}/100) if its specific strengths ({'; '.join(a_feat.get('strongest_features', [])[:2])}) match your workflow."
            )

    return {
        "agent_name": "Final Recommendation Agent",
        "stage": 4,
        "status": "completed",
        "recommended_product": w_name,
        "overall_score": winner["overall_score"],
        "weights_applied": weights,
        "ranked_products": ranked,
        "why_selected": why_selected,
        "alternative_situations": alternatives or ["No other alternatives ranked closer under these weights."],
        "scoring_explanation": scoring["scoring_explanation"],
        "missing_information_warnings": stage1_output["missing_information"],
    }
