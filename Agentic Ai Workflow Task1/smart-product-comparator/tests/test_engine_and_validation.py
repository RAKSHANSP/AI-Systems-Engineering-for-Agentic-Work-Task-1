"""Edge-case tests for dynamic comparison engine, scoring, units, and validators."""

from __future__ import annotations

import pytest

from engine.comparison_engine import build_dynamic_comparison_matrix
from engine.scoring_engine import score_products_weighted
from utils.validators import (
    ValidationError,
    resolve_products_for_comparison,
    validate_and_normalize_weights,
    validate_manual_product_payload,
)


def test_missing_price_and_missing_specs_not_fabricated():
    products = [
        {
            "id": "p1",
            "name": "Phone Alpha",
            "brand": "BrandA",
            "category": "Smartphones",
            "price": None,
            "specifications": {"RAM": "8 GB", "Battery": ""},
            "features": ["5G"],
        },
        {
            "id": "p2",
            "name": "Phone Beta",
            "brand": "BrandB",
            "category": "Smartphones",
            "price": 24999,
            "specifications": {"RAM": "12 GB", "Battery": "5000 mAh"},
            "features": ["5G", "OIS"],
        },
    ]
    matrix = build_dynamic_comparison_matrix(products)
    scoring = score_products_weighted(matrix, {"price": 40, "performance": 30, "features": 30})

    price_row = next(r for r in matrix["rows"] if r["field"] == "Price")
    assert price_row["values"]["Phone Alpha"] == "Not provided"

    alpha_score = next(r for r in scoring["ranked_products"] if r["product_name"] == "Phone Alpha")
    assert alpha_score["price_score"] == "Not provided"
    assert alpha_score["budget_status"] == "Price not provided"


def test_incompatible_specification_units_flagged():
    products = [
        {
            "id": "u1",
            "name": "Device A",
            "category": "Custom",
            "price": 10000,
            "specifications": {"Battery": "50 Wh"},
            "features": ["Compact"],
        },
        {
            "id": "u2",
            "name": "Device B",
            "category": "Custom",
            "price": 12000,
            "specifications": {"Battery": "5000 mAh"},
            "features": ["Fast Charge"],
        },
    ]
    matrix = build_dynamic_comparison_matrix(products)
    bat_row = next(r for r in matrix["rows"] if r["field"] == "Battery")
    assert bat_row["comparable"] is False
    assert bat_row["leader"] == "Incompatible units"
    assert matrix["unit_warnings"]


def test_validation_edge_cases():
    # Empty manual product form
    with pytest.raises(ValidationError):
        validate_manual_product_payload({})

    # Invalid category (blank)
    with pytest.raises(ValidationError):
        validate_manual_product_payload({"name": "Item X", "category": "", "specifications": {"RAM": "8 GB"}})

    # Invalid numerical values (negative price / bad rating)
    with pytest.raises(ValidationError):
        validate_manual_product_payload({"name": "Item X", "category": "Laptops", "price": "abc", "specifications": {"RAM": "8 GB"}})
    with pytest.raises(ValidationError):
        validate_manual_product_payload({"name": "Item X", "category": "Laptops", "price": -500, "specifications": {"RAM": "8 GB"}})
    with pytest.raises(ValidationError):
        validate_manual_product_payload({"name": "Item X", "category": "Laptops", "rating": 7, "specifications": {"RAM": "8 GB"}})

    # Duplicate products
    with pytest.raises(ValidationError):
        resolve_products_for_comparison({"product_ids": ["sm-iphone-15", "sm-iphone-15"]})

    # Only one selected product
    with pytest.raises(ValidationError):
        resolve_products_for_comparison({"product_ids": ["sm-iphone-15"]})

    # More than four products
    with pytest.raises(ValidationError):
        resolve_products_for_comparison({
            "product_ids": [
                "lp-dell-inspiron-15",
                "lp-hp-pavilion-15",
                "lp-lenovo-ideapad-slim5",
                "lp-asus-tuf-f15",
                "lp-macbook-air-m2",
            ]
        })

    # Invalid preference weights
    with pytest.raises(ValidationError):
        validate_and_normalize_weights({"price": -10, "performance": 60, "features": 50})
    with pytest.raises(ValidationError):
        validate_and_normalize_weights({"price": 0, "performance": 0, "features": 0})

    # Weight normalization
    norm = validate_and_normalize_weights({"price": 20, "performance": 20, "features": 10})
    assert round(sum(norm.values()), 2) == 100.0
    assert norm == {"price": 40.0, "performance": 40.0, "features": 20.0}
