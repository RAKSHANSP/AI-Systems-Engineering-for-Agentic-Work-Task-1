"""Workflow 2 Router Agent: Classifies user queries by intent, category, and matching rules."""

from __future__ import annotations

import re
from typing import Any

ROUTE_RULES: list[dict[str, Any]] = [
    {
        "route_key": "smartphone",
        "agent_name": "Smartphone Comparison Agent",
        "category": "Smartphones",
        "keywords": ("smartphone", "smartphones", "phone", "phones", "mobile", "mobiles", "iphone", "galaxy", "pixel", "oneplus", "ois", "5g", "camera phone"),
    },
    {
        "route_key": "laptop",
        "agent_name": "Laptop Comparison Agent",
        "category": "Laptops",
        "keywords": ("laptop", "laptops", "notebook", "notebooks", "macbook", "ultrabook", "programming", "software development", "coding", "rtx", "dell", "lenovo", "thinkpad", "ideapad"),
    },
    {
        "route_key": "audio",
        "agent_name": "Audio Product Agent",
        "category": "Headphones",
        "keywords": ("headphone", "headphones", "earphone", "earphones", "earbud", "earbuds", "audio", "anc", "noise cancellation", "sony wh", "bose", "jbl", "boat"),
    },
    {
        "route_key": "appliance",
        "agent_name": "Home Appliance Agent",
        "category": "Home Appliances",
        "keywords": ("refrigerator", "refrigerators", "fridge", "fridges", "washing machine", "washing machines", "washer", "appliance", "appliances", "electricity", "energy efficient", "kwh", "whirlpool", "lg 7kg", "inverter"),
    },
]

INTENT_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("camera_quality", ("camera", "photo", "photography", "ois", "megapixel", "mp", "low light")),
    ("software_development", ("programming", "software development", "coding", "developer", "multitasking", "compile")),
    ("battery_endurance", ("battery", "battery life", "backup", "charging", "hours")),
    ("energy_efficiency", ("electricity", "energy", "power consumption", "kwh", "star", "efficient")),
    ("budget_value", ("budget", "cheap", "affordable", "under", "lowest price", "limited budget", "value")),
    ("gaming_performance", ("gaming", "gpu", "rtx", "fps", "refresh rate")),
    ("noise_cancellation", ("anc", "noise cancellation", "calls", "mic", "meeting")),
]


def _keyword_matches(keyword: str, lower_q: str) -> bool:
    """Match a keyword with word boundaries so 'phone' never matches 'headphone'."""
    return re.search(rf"\b{re.escape(keyword)}\b", lower_q) is not None


def route_user_query(query: str, products: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """
    Analyze user query keywords, category signals, and intent to select ONE specialized agent.
    """
    cleaned = (query or "").strip()
    lower_q = cleaned.lower()

    # Extract optional budget figure from query (e.g., "under 60000" or "under ₹25,000")
    budget_match = re.search(r"(?:under|below|within|budget(?:\s+of)?)\s*₹?\s*([0-9][0-9,]*)", lower_q)
    detected_budget = float(budget_match.group(1).replace(",", "")) if budget_match else None

    # Score category routes with boundary-safe keyword matching
    best_route: dict[str, Any] | None = None
    best_hits: list[str] = []

    for rule in ROUTE_RULES:
        hits = [kw for kw in rule["keywords"] if _keyword_matches(kw, lower_q)]
        if len(hits) > len(best_hits):
            best_hits = hits
            best_route = rule

    # Only infer category from passed products if the caller provided a homogeneous single-category subset
    if best_route is None and products:
        cats = {p.get("category") for p in products if p.get("category")}
        if len(cats) == 1:
            only_cat = next(iter(cats))
            for rule in ROUTE_RULES:
                if rule["category"] == only_cat:
                    best_route = rule
                    best_hits = [f"dataset_category:{only_cat}"]
                    break

    # Detect user intent
    detected_intents: list[str] = []
    intent_keywords_matched: list[str] = []
    for intent_name, kws in INTENT_RULES:
        matched = [kw for kw in kws if _keyword_matches(kw, lower_q)]
        if matched:
            detected_intents.append(intent_name)
            intent_keywords_matched.extend(matched)

    if not detected_intents:
        detected_intents = ["general_comparison"]

    if best_route is None:
        # Route to General Product Comparison Agent; mark low confidence if query is very vague
        general_hits = [w for w in ("chair", "furniture", "table", "watch", "camera", "tv", "compare", "best", "budget") if w in lower_q]
        confidence = "medium" if general_hits else "low"
        clarification = (
            None
            if general_hits
            else "Query did not specify a product category; routed to General Product Comparison Agent. Specify a category or product names for deeper domain rules."
        )
        return {
            "user_query": cleaned,
            "route_key": "general",
            "selected_agent": "General Product Comparison Agent",
            "detected_category": "General / Multi-Category",
            "detected_intents": detected_intents,
            "detected_budget": detected_budget,
            "confidence": confidence,
            "needs_clarification": not bool(general_hits),
            "clarification_message": clarification,
            "matching_rules": general_hits or ["fallback:general_comparison_rule"],
        }

    matching_rules = [f"category_kw:{k}" for k in best_hits] + [f"intent_kw:{k}" for k in intent_keywords_matched]
    return {
        "user_query": cleaned,
        "route_key": best_route["route_key"],
        "selected_agent": best_route["agent_name"],
        "detected_category": best_route["category"],
        "detected_intents": detected_intents,
        "detected_budget": detected_budget,
        "confidence": "high",
        "needs_clarification": False,
        "clarification_message": None,
        "matching_rules": matching_rules,
    }
