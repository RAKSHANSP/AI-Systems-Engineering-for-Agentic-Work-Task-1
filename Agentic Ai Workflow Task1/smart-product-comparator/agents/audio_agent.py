"""Specialized Routing Agent 3: Audio Product Agent."""

from __future__ import annotations

from typing import Any

from engine.specification_normalizer import normalize_spec_value
from utils.helpers import format_inr


def run_audio_agent(
    decision: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate headphones/audio products using battery life, ANC, driver size, and budget rules."""
    intents = decision["detected_intents"]
    budget = decision.get("detected_budget")

    pool = [p for p in candidates if p.get("category") == "Headphones"] or candidates
    if budget:
        in_budget = [p for p in pool if p.get("price") and p["price"] <= budget]
        if in_budget:
            pool = in_budget

    scored: list[dict[str, Any]] = []
    for p in pool:
        specs = p.get("specifications") or {}
        bat_hrs = normalize_spec_value(specs.get("Battery Life")).numeric_value or 0.0
        anc = str(specs.get("Noise Cancellation", "")).lower()
        mic = str(specs.get("Microphone", "")).lower()
        price = p.get("price") or 0.0

        score = 62.0
        reasons: list[str] = []

        if "battery_endurance" in intents or bat_hrs > 0:
            bonus = min(22.0, (bat_hrs / 70.0) * 22.0)
            score += bonus if "battery_endurance" in intents else bonus * 0.6
            if bat_hrs > 0:
                reasons.append(f"{bat_hrs:g}h Battery")

        if "noise_cancellation" in intents or "anc" in anc:
            if "adaptive" in anc or "flagship" in anc or "hybrid" in anc:
                score += 14.0
                reasons.append(f"ANC: {specs.get('Noise Cancellation')}")
            if any(k in mic for k in ("beamforming", "enx", "noise")):
                score += 6.0
                reasons.append("Clear call microphone")

        if "budget_value" in intents and price > 0:
            score += max(0.0, 18.0 - (price / 2500.0))
            reasons.append(f"Price {format_inr(price)}")

        scored.append(
            {
                "product_name": p["name"],
                "price": format_inr(p.get("price")),
                "score": round(min(100.0, score), 2),
                "highlights": reasons or [f"Driver: {specs.get('Driver Size', 'Not provided')}"],
            }
        )

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[0]
    return {
        "agent_name": "Audio Product Agent",
        "evaluated_count": len(scored),
        "recommended_product": top["product_name"],
        "ranking": scored,
        "answer": (
            f"Based on audio product rules ({', '.join(intents)}), **{top['product_name']}** ({top['price']}) "
            f"scores {top['score']}/100 ({', '.join(top['highlights'])})."
        ),
    }
