"""Specialized Routing Agent 5: General Product Comparison Agent."""

from __future__ import annotations

from typing import Any

from engine.comparison_engine import build_dynamic_comparison_matrix
from engine.scoring_engine import score_products_weighted
from utils.helpers import format_inr


def run_general_agent(
    decision: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    """Category-independent comparison agent for Furniture, general items, or cross-category queries."""
    lower_q = decision["user_query"].lower()
    budget = decision.get("detected_budget")

    # Normalize simple plural tokens (e.g., "chairs" -> "chair") when matching dataset products
    tokens = []
    for raw_tok in lower_q.replace(".", "").replace(",", "").split():
        if len(raw_tok) >= 4:
            tokens.append(raw_tok)
            if raw_tok.endswith("s") and len(raw_tok) > 4:
                tokens.append(raw_tok[:-1])

    matched = [
        p
        for p in candidates
        if any(
            tok in (p.get("name", "") + " " + p.get("category", "") + " " + p.get("brand", "")).lower()
            for tok in tokens
        )
    ]
    pool = matched if len(matched) >= 2 else candidates[:4]

    if budget:
        in_budget = [p for p in pool if p.get("price") and p["price"] <= budget]
        if in_budget:
            pool = in_budget

    weights = (
        {"price": 55.0, "performance": 25.0, "features": 20.0}
        if "budget_value" in decision["detected_intents"]
        else {"price": 35.0, "performance": 35.0, "features": 30.0}
    )

    matrix = build_dynamic_comparison_matrix(pool)
    scoring = score_products_weighted(matrix, weights=weights, budget=budget)

    ranking = [
        {
            "product_name": r["product_name"],
            "price": format_inr(r["price"]),
            "score": r["overall_score"],
            "highlights": [f"Category: {r['category']}", f"Budget: {r['budget_status']}"],
        }
        for r in scoring["ranked_products"]
    ]
    top = ranking[0]

    answer = (
        f"General dynamic comparison across {len(ranking)} products identifies **{top['product_name']}** "
        f"({top['price']}) as #1 with weighted score {top['score']}/100."
    )
    if decision.get("needs_clarification"):
        answer += f" Note: {decision['clarification_message']}"

    return {
        "agent_name": "General Product Comparison Agent",
        "evaluated_count": len(ranking),
        "recommended_product": top["product_name"],
        "ranking": ranking,
        "answer": answer,
    }
