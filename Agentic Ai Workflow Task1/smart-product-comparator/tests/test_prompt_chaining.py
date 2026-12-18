"""Tests for Workflow 1: Sequential 4-Agent Prompt Chaining."""

from __future__ import annotations

from utils.helpers import load_all_products
from workflows.prompt_chaining import execute_prompt_chaining


def _pick(ids: list[str]) -> list[dict]:
    catalog = {p["id"]: p for p in load_all_products(include_manual=False)}
    return [catalog[pid] for pid in ids]


def test_prompt_chaining_two_smartphones():
    products = _pick(["sm-galaxy-s24", "sm-pixel-8a"])
    result = execute_prompt_chaining(products, weights={"price": 30, "performance": 35, "features": 35})

    assert result["workflow"] == "Prompt Chaining"
    assert len(result["stages"]) == 4
    assert [s["sequence"] for s in result["stages"]] == [1, 2, 3, 4]
    assert all(s["status"] == "completed" for s in result["stages"])

    rec = result["final_recommendation"]
    assert rec["recommended_product"] in {"Samsung Galaxy S24 (Sample)", "Google Pixel 8a (Sample)"}
    assert len(rec["ranked_products"]) == 2
    assert rec["alternative_situations"]


def test_prompt_chaining_three_laptops():
    products = _pick(["lp-dell-inspiron-15", "lp-lenovo-ideapad-slim5", "lp-asus-tuf-f15"])
    result = execute_prompt_chaining(products, weights={"price": 25, "performance": 45, "features": 30}, budget=65000)

    assert len(result["stages"]) == 4
    stage1 = result["stages"][0]["output"]
    assert stage1["categories_identified"] == ["Laptops"]
    assert stage1["is_cross_category"] is False

    stage3 = result["stages"][2]["output"]
    assert stage3["lowest_priced_product"] == "Dell Inspiron 15 3530 (Sample)"
    assert len(result["final_recommendation"]["ranked_products"]) == 3


def test_prompt_chaining_cross_category_compatible_fields():
    products = _pick(["sm-oneplus-12r", "au-jbl-tune-770nc"])
    result = execute_prompt_chaining(products)

    stage1 = result["stages"][0]["output"]
    assert stage1["is_cross_category"] is True
    assert set(stage1["categories_identified"]) == {"Smartphones", "Headphones"}

    matrix_fields = {r["field"] for r in result["comparison_matrix"]["rows"]}
    assert {"Category", "Brand", "Price", "Rating", "Warranty", "Weight"}.issubset(matrix_fields)
    assert result["final_recommendation"]["recommended_product"] in {
        "OnePlus 12R 5G (Sample)",
        "JBL Tune 770NC (Sample)",
    }
