"""Application configuration for the Smart Product Comparison & Recommendation System."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)


class Config:
    """Central settings loaded cleanly without any external LLM API keys."""

    APP_NAME = "Smart Product Comparison & Recommendation System"
    SECRET_KEY = os.getenv("SECRET_KEY", "local-rule-based-comparator-key")
    HOST = os.getenv("FLASK_HOST", "0.0.0.0")
    PORT = int(os.getenv("FLASK_PORT", "5000"))
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    DATA_DIR = BASE_DIR / "data"
    PRODUCTS_FILE = DATA_DIR / "products.json"
    CATEGORIES_FILE = DATA_DIR / "categories.json"
    HISTORY_FILE = DATA_DIR / "history.json"
    MANUAL_PRODUCTS_FILE = DATA_DIR / "manual_products.json"

    MIN_COMPARE_PRODUCTS = 2
    MAX_COMPARE_PRODUCTS = 4

    DEFAULT_WEIGHTS = {
        "price": 35.0,
        "performance": 35.0,
        "features": 30.0,
    }
