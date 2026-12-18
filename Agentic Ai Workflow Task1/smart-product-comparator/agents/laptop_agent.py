"""Specialized Routing Agent 2: Laptop Comparison Agent."""

from __future__ import annotations

from typing import Any

from engine.specification_normalizer import normalize_spec_value
from utils.helpers import format_inr


def run_laptop_agent(
    decision: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate laptops for programming, gaming, portability, and budget rules."""
    intents = decision["detected_intents"]
    budget = decision.get("detected_budget")

    pool = [p for p in candidates if p.get("category") == "Laptops"] or candidates
    if budget:
        in_budget = [p for p in pool if p.get("price") and p["price"] <= budget]
        if in_budget:
            pool = in_budget

    scored: list[dict[str, Any]] = []
    for p in pool:
        specs = p.get("specifications") or {}
        cpu = str(specs.get("Processor", "")).lower()
        gpu = str(specs.get("GPU", "")).lower()
        ram_gb = normalize_spec_value(specs.get("RAM")).numeric_value or 0.0
        bat_wh = normalize_spec_value(specs.get("Battery")).numeric_value or 0.0
        price = p.get("price") or 0.0

        score = 60.0
        reasons: list[str] = []

        if ram_gb >= 16:
            score += 14.0
            reasons.append(f"{int(ram_gb)}GB RAM")
        elif ram_gb >= 8:
            score += 6.0

        if "software_development" in intents:
            if any(k in cpu for k in ("ryzen 7", "12500h", "1335u", "m2", "12 threads", "16 threads")):
                score += 14.0
                reasons.append(f"Strong multi-core CPU ({specs.get('Processor')})")
        if "gaming_performance" in intents:
            if "rtx" in gpu or "dedicated" in gpu:
                score += 20.0
                reasons.append(f"Dedicated GPU ({specs.get('GPU')})")
        if "battery_endurance" in intents and bat_wh > 0:
            score += min(15.0, (bat_wh / 90.0) * 15.0)
            reasons.append(f"{bat_wh:g}Wh Battery")
        if "budget_value" in intents and price > 0:
            score += max(0.0, 16.0 - (price / 8000.0))
            reasons.append(f"Price {format_inr(price)}")

        scored.append(
            {
                "product_name": p["name"],
                "price": format_inr(p.get("price")),
                "score": round(min(100.0, score), 2),
                "highlights": reasons or [f"CPU: {specs.get('Processor', 'Not provided')}"],
            }
        )

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[0]
    return {
        "agent_name": "Laptop Comparison Agent",
        "evaluated_count": len(scored),
        "recommended_product": top["product_name"],
        "ranking": scored,
        "answer": (
            f"Based on laptop rules ({', '.join(intents)}), **{top['product_name']}** ({top['price']}) "
            f"ranks #1 with {top['score']}/100 ({', '.join(top['highlights'])})."
        ),
    }
