"""Concept 2: Standalone runnable demo of Workflow 2 (Intelligent Routing)."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from workflows.routing import execute_routing_workflow


def main() -> None:
    """Route sample natural-language queries to their specialized agents."""
    sample_queries = [
        "Compare two smartphones based on camera quality.",
        "Which laptop is better for software development?",
        "Compare headphone battery life.",
        "Which refrigerator consumes less electricity?",
        "Compare two office chairs.",
    ]

    print("=== WORKFLOW 2: INTELLIGENT ROUTING ===")
    for query in sample_queries:
        res = execute_routing_workflow(query)
        print(f"\nQuery: {res['user_query']}")
        print(f"Detected Category: {res['detected_category']} | Intents: {res['detected_intents']}")
        print(f"Selected Agent (Executed): {res['selected_agent']}")
        print(f"Matching Rules: {res['matching_rules']}")
        print(f"Answer: {res['agent_response']['answer']}")


if __name__ == "__main__":
    main()
