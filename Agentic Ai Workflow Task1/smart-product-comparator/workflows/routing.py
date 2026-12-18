"""Workflow 2: Intelligent Rule-Based Query Routing."""

from __future__ import annotations

from typing import Any

from agents.appliance_agent import run_appliance_agent
from agents.audio_agent import run_audio_agent
from agents.general_agent import run_general_agent
from agents.laptop_agent import run_laptop_agent
from agents.router_agent import route_user_query
from agents.smartphone_agent import run_smartphone_agent
from utils.helpers import load_all_products
from utils.validators import ValidationError

SPECIALIZED_HANDLERS = {
    "smartphone": run_smartphone_agent,
    "laptop": run_laptop_agent,
    "audio": run_audio_agent,
    "appliance": run_appliance_agent,
    "general": run_general_agent,
}


def execute_routing_workflow(
    query: str,
    products: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Route a natural-language product question to exactly ONE specialized agent
    and execute only that agent.
    """
    cleaned = (query or "").strip()
    if not cleaned:
        raise ValidationError("Please enter a product question for the Router Agent.")

    pool = products if products else load_all_products(include_manual=True)
    decision = route_user_query(cleaned, products=pool)
    handler = SPECIALIZED_HANDLERS[decision["route_key"]]

    # Execute ONLY the selected specialized agent
    agent_response = handler(decision, pool)

    return {
        "workflow": "Intelligent Routing",
        "user_query": decision["user_query"],
        "detected_intents": decision["detected_intents"],
        "detected_category": decision["detected_category"],
        "selected_agent": decision["selected_agent"],
        "route_key": decision["route_key"],
        "confidence": decision["confidence"],
        "needs_clarification": decision["needs_clarification"],
        "clarification_message": decision["clarification_message"],
        "matching_rules": decision["matching_rules"],
        "executed_agents": [decision["selected_agent"]],
        "agent_response": agent_response,
    }
