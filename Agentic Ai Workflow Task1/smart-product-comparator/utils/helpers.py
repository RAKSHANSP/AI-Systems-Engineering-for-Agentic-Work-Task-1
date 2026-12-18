"""Helper functions for reading/writing JSON datasets, manual products, and comparison history."""

from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import Config

_FILE_LOCK = threading.Lock()


def read_json_file(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    """Read a JSON file safely, returning a copy of default if missing or malformed."""
    if not path.exists():
        return dict(default)
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return dict(default)


def write_json_file(path: Path, data: dict[str, Any]) -> None:
    """Write JSON data atomically with thread safety."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with _FILE_LOCK:
        with path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)


def load_all_products(include_manual: bool = True) -> list[dict[str, Any]]:
    """Load predefined dataset products plus optionally saved manual products."""
    base_data = read_json_file(Config.PRODUCTS_FILE, {"products": []})
    products = list(base_data.get("products", []))
    if include_manual:
        manual_data = read_json_file(Config.MANUAL_PRODUCTS_FILE, {"products": []})
        products.extend(manual_data.get("products", []))
    return products


def load_categories_config() -> dict[str, Any]:
    """Load category metadata and comparison rules from categories.json."""
    data = read_json_file(Config.CATEGORIES_FILE, {"categories": {}})
    return data.get("categories", {})


def get_product_by_id(product_id: str) -> dict[str, Any] | None:
    """Find a product by ID across predefined and manual products."""
    for prod in load_all_products(include_manual=True):
        if prod.get("id") == product_id:
            return prod
    return None


def save_manual_product(product: dict[str, Any]) -> dict[str, Any]:
    """Persist a user-created manual product to manual_products.json."""
    with _FILE_LOCK:
        data = read_json_file(Config.MANUAL_PRODUCTS_FILE, {"products": []})
        products = list(data.get("products", []))
        if not product.get("id"):
            product["id"] = f"manual-{uuid.uuid4().hex[:8]}"
        product["is_sample"] = False
        product["is_manual"] = True
        products.append(product)
        with Config.MANUAL_PRODUCTS_FILE.open("w", encoding="utf-8") as fh:
            json.dump({"products": products}, fh, indent=2, ensure_ascii=False)
    return product


def load_history() -> list[dict[str, Any]]:
    """Load saved comparison history entries (newest first)."""
    data = read_json_file(Config.HISTORY_FILE, {"history": []})
    return list(data.get("history", []))


def save_history_entry(entry: dict[str, Any]) -> dict[str, Any]:
    """Append a comparison result to local JSON history."""
    record = {
        "id": entry.get("id") or f"cmp-{uuid.uuid4().hex[:10]}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **entry,
    }
    with _FILE_LOCK:
        data = read_json_file(Config.HISTORY_FILE, {"history": []})
        history = list(data.get("history", []))
        history.insert(0, record)
        history = history[:50]  # keep latest 50 comparisons
        with Config.HISTORY_FILE.open("w", encoding="utf-8") as fh:
            json.dump({"history": history}, fh, indent=2, ensure_ascii=False)
    return record


def delete_history_entry(comparison_id: str) -> bool:
    """Delete a comparison record by ID; return True if found and deleted."""
    with _FILE_LOCK:
        data = read_json_file(Config.HISTORY_FILE, {"history": []})
        history = list(data.get("history", []))
        new_history = [item for item in history if item.get("id") != comparison_id]
        if len(new_history) == len(history):
            return False
        with Config.HISTORY_FILE.open("w", encoding="utf-8") as fh:
            json.dump({"history": new_history}, fh, indent=2, ensure_ascii=False)
    return True


def format_inr(amount: float | int | None) -> str:
    """Format a numeric price cleanly in INR, or return 'Not provided'."""
    if amount is None:
        return "Not provided"
    try:
        val = float(amount)
    except (TypeError, ValueError):
        return "Not provided"
    if val <= 0:
        return "Not provided"
    return f"₹{val:,.0f}"
