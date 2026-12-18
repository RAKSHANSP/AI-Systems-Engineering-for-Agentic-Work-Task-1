"""End-to-end Flask REST API endpoint tests."""

from __future__ import annotations

import json

import pytest

import config
from app import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    hist_file = tmp_path / "history.json"
    hist_file.write_text(json.dumps({"history": []}), encoding="utf-8")
    manual_file = tmp_path / "manual_products.json"
    manual_file.write_text(json.dumps({"products": []}), encoding="utf-8")

    monkeypatch.setattr(config.Config, "HISTORY_FILE", hist_file)
    monkeypatch.setattr(config.Config, "MANUAL_PRODUCTS_FILE", manual_file)

    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_dashboard_and_products_endpoints(client):
    r_dash = client.get("/api/dashboard")
    assert r_dash.status_code == 200
    assert r_dash.get_json()["total_products"] >= 15

    r_prods = client.get("/api/products?category=Laptops&search=Dell")
    assert r_prods.status_code == 200
    assert r_prods.get_json()["count"] >= 1

    r_cats = client.get("/api/products/categories")
    assert r_cats.status_code == 200
    assert len(r_cats.get_json()["categories"]) >= 4

    r_one = client.get("/api/products/sm-iphone-15")
    assert r_one.status_code == 200
    assert r_one.get_json()["product"]["brand"] == "Apple"

    r_missing = client.get("/api/products/does-not-exist")
    assert r_missing.status_code == 404


def test_manual_product_and_compare_and_history_lifecycle(client):
    # Create manual product
    r_man = client.post(
        "/api/products/manual",
        json={
            "name": "Custom CoderBook 14",
            "category": "Laptops",
            "brand": "CustomTech",
            "price": 52000,
            "specifications": {"Processor": "AMD Ryzen 5 7530U", "RAM": "16 GB", "Storage": "512 GB SSD", "Battery": "55 Wh"},
            "features": ["Backlit Keyboard", "USB-C PD"],
        },
    )
    assert r_man.status_code == 201
    manual_id = r_man.get_json()["product"]["id"]

    # Compare manual product with predefined dataset product
    r_cmp = client.post(
        "/api/compare",
        json={
            "product_ids": [manual_id, "lp-dell-inspiron-15"],
            "weights": {"price": 40, "performance": 35, "features": 25},
            "budget": 60000,
        },
    )
    assert r_cmp.status_code == 200
    cmp_data = r_cmp.get_json()
    cmp_id = cmp_data["comparison_id"]
    assert cmp_data["scoring"]["best_product"]

    # Verify history recorded and deletable
    r_hist = client.get("/api/history")
    assert r_hist.status_code == 200
    assert any(h["id"] == cmp_id for h in r_hist.get_json()["history"])

    r_del = client.delete(f"/api/history/{cmp_id}")
    assert r_del.status_code == 200

    r_del_again = client.delete(f"/api/history/{cmp_id}")
    assert r_del_again.status_code == 404


def test_workflow_endpoints_and_error_handling(client):
    r_chain = client.post(
        "/api/workflows/prompt-chaining",
        json={"product_ids": ["sm-galaxy-s24", "sm-pixel-8a"]},
    )
    assert r_chain.status_code == 200
    assert len(r_chain.get_json()["stages"]) == 4

    r_route = client.post(
        "/api/workflows/routing",
        json={"query": "Which laptop is best for programming?"},
    )
    assert r_route.status_code == 200
    assert r_route.get_json()["selected_agent"] == "Laptop Comparison Agent"

    r_par = client.post(
        "/api/workflows/parallelization",
        json={"product_ids": ["lp-dell-inspiron-15", "lp-lenovo-ideapad-slim5", "lp-asus-tuf-f15"]},
    )
    assert r_par.status_code == 200
    assert len(r_par.get_json()["worker_threads"]) == 3

    # Error handling returns clean 400 JSON
    r_bad = client.post("/api/compare", json={"product_ids": ["sm-iphone-15"]})
    assert r_bad.status_code == 400
    assert "error" in r_bad.get_json()
