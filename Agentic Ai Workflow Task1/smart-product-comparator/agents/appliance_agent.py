"""Specialized Routing Agent 4: Home Appliance Agent."""

from __future__ import annotations

from typing import Any

from engine.specification_normalizer import normalize_spec_value
from utils.helpers import format_inr


def run_appliance_agent(
    decision: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate refrigerators, washing machines, and home appliances on energy efficiency, capacity, and warranty."""
    intents = decision["detected_intents"]
    budget = decision.get("detected_budget")

    pool = [p for p in candidates if p.get("category") == "Home Appliances"] or candidates
    lower_q = decision["user_query"].lower()
    if "refrigerator" in lower_q or "fridge" in lower_q:
        fridges = [p for p in pool if "refrigerator" in p["name"].lower()]
        if fridges:
            pool = fridges
    elif "washing" in lower_q or "washer" in lower_q:
        washers = [p for p in pool if "washing" in p["name"].lower()]
        if washers:
            pool = washers

    if budget:
        in_budget = [p for p in pool if p.get("price") and p["price"] <= budget]
        if in_budget:
            pool = in_budget

    scored: list[dict[str, Any]] = []
    for p in pool:
        specs = p.get("specifications") or {}
        stars = normalize_spec_value(specs.get("Energy Rating")).numeric_value or 0.0
        kwh = normalize_spec_value(specs.get("Power Consumption")).numeric_value
        price = p.get("price") or 0.0

        score = 62.0
        reasons: list[str] = []

        if stars > 0:
            score += stars * 4.0
            reasons.append(f"{int(stars)}-Star Energy Rating")

        if kwh is not None and kwh > 0:
            eff_bonus = max(0.0, (260.0 - kwh) / 6.0)
            score += eff_bonus if "energy_efficiency" in intents else eff_bonus * 0.6
            reasons.append(f"{kwh:g} kWh/year consumption")

        if "inverter" in str(specs.get("Motor / Compressor", "")).lower():
            score += 6.0
            reasons.append("Inverter technology")

        if "budget_value" in intents and price > 0:
            score += max(0.0, 15.0 - (price / 5000.0))

        scored.append(
            {
                "product_name": p["name"],
                "price": format_inr(p.get("price")),
                "score": round(min(100.0, score), 2),
                "highlights": reasons or [f"Capacity: {specs.get('Capacity', 'Not provided')}"],
            }
        )

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[0]
    return {
        "agent_name": "Home Appliance Agent",
        "evaluated_count": len(scored),
        "recommended_product": top["product_name"],
        "ranking": scored,
        "answer": (
            f"Based on home appliance rules ({', '.join(intents)}), **{top['product_name']}** ({top['price']}) "
            f"leads with {top['score']}/100 ({', '.join(top['highlights'])})."
        ),
    }
