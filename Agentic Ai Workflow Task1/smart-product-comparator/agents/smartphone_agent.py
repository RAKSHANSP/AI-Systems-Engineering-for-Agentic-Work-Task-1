"""Specialized Routing Agent 1: Smartphone Comparison Agent."""

from __future__ import annotations

from typing import Any

from engine.specification_normalizer import normalize_spec_value
from utils.helpers import format_inr


def run_smartphone_agent(
    decision: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate smartphones using camera, OIS, chipset, battery, and budget rules."""
    intents = decision["detected_intents"]
    budget = decision.get("detected_budget")

    pool = [p for p in candidates if p.get("category") == "Smartphones"] or candidates
    if budget:
        in_budget = [p for p in pool if p.get("price") and p["price"] <= budget]
        if in_budget:
            pool = in_budget

    scored: list[dict[str, Any]] = []
    for p in pool:
        specs = p.get("specifications") or {}
        cam = str(specs.get("Camera", "")).lower()
        bat = normalize_spec_value(specs.get("Battery")).numeric_value or 0.0
        ram = normalize_spec_value(specs.get("RAM")).numeric_value or 0.0
        price = p.get("price") or 0.0

        score = 65.0
        reasons: list[str] = []

        if "camera_quality" in intents:
            if "ois" in cam:
                score += 15.0
                reasons.append("Optical Image Stabilization (OIS)")
            if "telephoto" in cam:
                score += 8.0
                reasons.append("Dedicated Telephoto lens")
            if "64 mp" in cam or "50 mp" in cam:
                score += 7.0
                reasons.append(f"High-res sensor ({specs.get('Camera')})")

        if "battery_endurance" in intents or bat >= 4500:
            score += min(15.0, (bat / 5500.0) * 15.0)
            reasons.append(f"Battery {specs.get('Battery', 'Not provided')}")

        if "budget_value" in intents and price > 0:
            score += max(0.0, 20.0 - (price / 5000.0))
            reasons.append(f"Price {format_inr(price)}")

        score += min(10.0, (ram / 16.0) * 10.0)
        scored.append(
            {
                "product_name": p["name"],
                "price": format_inr(p.get("price")),
                "score": round(min(100.0, score), 2),
                "highlights": reasons or [f"Processor: {specs.get('Processor', 'Not provided')}"],
            }
        )

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[0]
    return {
        "agent_name": "Smartphone Comparison Agent",
        "evaluated_count": len(scored),
        "recommended_product": top["product_name"],
        "ranking": scored,
        "answer": (
            f"Based on smartphone rules ({', '.join(intents)}), **{top['product_name']}** ({top['price']}) "
            f"leads with score {top['score']}/100 due to: {', '.join(top['highlights'])}."
        ),
    }
