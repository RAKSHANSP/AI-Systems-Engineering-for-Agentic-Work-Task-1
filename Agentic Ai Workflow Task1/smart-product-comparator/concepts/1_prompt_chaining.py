"""Concept 1: Standalone runnable demo of Workflow 1 (Prompt Chaining)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.helpers import load_all_products
from workflows.prompt_chaining import execute_prompt_chaining


def main() -> None:
    """Run Prompt Chaining across 3 sample laptops and print all 4 sequential stages."""
    catalog = {p["id"]: p for p in load_all_products(include_manual=False)}
    selected_products = [
        catalog["lp-dell-inspiron-15"],
        catalog["lp-lenovo-ideapad-slim5"],
        catalog["lp-asus-tuf-f15"],
    ]

    result = execute_prompt_chaining(
        products=selected_products,
        weights={"price": 30, "performance": 40, "features": 30},
        budget=65000,
    )

    print("=== WORKFLOW 1: PROMPT CHAINING ===")
    for stage in result["stages"]:
        print(f"\n[Stage {stage['sequence']}] {stage['agent_name']} ({stage['duration_seconds']}s)")
        print(f"Input: {stage['input_summary']}")
        print(json.dumps(stage["output"], indent=2, ensure_ascii=False)[:600] + "\n...")

    rec = result["final_recommendation"]
    print("\n=== FINAL RECOMMENDATION ===")
    print(f"Winner: {rec['recommended_product']} ({rec['overall_score']}/100)")
    print(f"Reason: {rec['why_selected']}")


if __name__ == "__main__":
    main()
