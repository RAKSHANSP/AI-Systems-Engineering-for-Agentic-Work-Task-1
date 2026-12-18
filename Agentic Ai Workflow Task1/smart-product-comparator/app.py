"""Flask REST API & Web Application for Smart Product Comparison & Recommendation System."""

from __future__ import annotations

from collections import Counter
from typing import Any

from flask import Flask, jsonify, render_template, request

from config import Config
from engine.comparison_engine import build_dynamic_comparison_matrix
from engine.scoring_engine import score_products_weighted
from utils.helpers import (
    delete_history_entry,
    get_product_by_id,
    load_all_products,
    load_categories_config,
    load_history,
    save_history_entry,
    save_manual_product,
)
from utils.validators import (
    ValidationError,
    resolve_products_for_comparison,
    validate_and_normalize_weights,
    validate_budget,
    validate_manual_product_payload,
)
from workflows.parallelization import execute_parallelization_workflow
from workflows.prompt_chaining import execute_prompt_chaining
from workflows.routing import execute_routing_workflow


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Enable CORS via Flask-CORS if available, else apply clean headers
    try:
        from flask_cors import CORS

        CORS(app)
    except ImportError:
        @app.after_request
        def _add_cors_headers(response):
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
            response.headers["Access-Control-Allow-Methods"] = "GET,POST,DELETE,OPTIONS"
            return response

    # =========================================================
    # Frontend Page Routes (8 Navigation Sections)
    # =========================================================
    @app.route("/")
    @app.route("/dashboard")
    def page_dashboard():
        return render_template("dashboard.html", active_page="dashboard")

    @app.route("/products")
    def page_products():
        return render_template("products.html", active_page="products")

    @app.route("/compare")
    def page_compare():
        return render_template("compare.html", active_page="compare")

    @app.route("/chaining")
    def page_chaining():
        return render_template("chaining.html", active_page="chaining")

    @app.route("/routing")
    def page_routing():
        return render_template("routing.html", active_page="routing")

    @app.route("/parallelization")
    def page_parallelization():
        return render_template("parallelization.html", active_page="parallelization")

    @app.route("/history")
    def page_history():
        return render_template("history.html", active_page="history")

    @app.route("/about")
    def page_about():
        return render_template("about.html", active_page="about")

    # =========================================================
    # REST API Endpoints
    # =========================================================
    @app.get("/api/dashboard")
    def api_dashboard():
        products = load_all_products(include_manual=True)
        history = load_history()
        cat_counts = Counter(p.get("category", "Other") for p in products)

        return jsonify(
            {
                "status": "ok",
                "total_products": len(products),
                "total_categories": len(cat_counts),
                "total_comparisons": len(history),
                "available_workflows": [
                    {
                        "name": "Prompt Chaining",
                        "description": "4 sequential stages passing structured outputs forward.",
                        "endpoint": "/api/workflows/prompt-chaining",
                    },
                    {
                        "name": "Intelligent Routing",
                        "description": "Rule-based query classifier dispatching to 1 of 5 specialized agents.",
                        "endpoint": "/api/workflows/routing",
                    },
                    {
                        "name": "Parallelization",
                        "description": "3 independent workers via ThreadPoolExecutor + Result Aggregator.",
                        "endpoint": "/api/workflows/parallelization",
                    },
                ],
                "category_distribution": dict(cat_counts),
                "recent_comparisons": history[:5],
            }
        )

    @app.get("/api/products")
    def api_products():
        category = (request.args.get("category") or "").strip()
        search = (request.args.get("search") or "").strip().lower()
        products = load_all_products(include_manual=True)

        if category and category.lower() != "all":
            cat_lower = category.lower()
            products = [p for p in products if str(p.get("category", "")).lower() == cat_lower]

        if search:
            products = [
                p
                for p in products
                if search in str(p.get("name", "")).lower()
                or search in str(p.get("brand", "")).lower()
                or search in str(p.get("category", "")).lower()
                or search in " ".join(str(f) for f in p.get("features", [])).lower()
            ]

        return jsonify(
            {
                "status": "ok",
                "count": len(products),
                "disclaimer": "Predefined sample product prices and ratings are illustrative only, not live market prices.",
                "products": products,
            }
        )

    @app.get("/api/products/categories")
    def api_categories():
        products = load_all_products(include_manual=True)
        cat_cfg = load_categories_config()
        counts = Counter(p.get("category", "Other") for p in products)

        categories: list[dict[str, Any]] = []
        for cat_name in sorted(set(cat_cfg.keys()) | set(counts.keys())):
            meta = cat_cfg.get(cat_name, {})
            categories.append(
                {
                    "name": cat_name,
                    "product_count": counts.get(cat_name, 0),
                    "description": meta.get("description", "Custom user-defined product category."),
                    "key_specs": meta.get("key_specs", []),
                }
            )
        return jsonify({"status": "ok", "categories": categories})

    @app.get("/api/products/<product_id>")
    def api_product_detail(product_id: str):
        product = get_product_by_id(product_id)
        if product is None:
            return jsonify({"status": "error", "error": f"Product '{product_id}' not found."}), 404
        return jsonify({"status": "ok", "product": product})

    @app.post("/api/products/manual")
    def api_manual_product():
        payload = request.get_json(silent=True)
        if payload is None:
            return jsonify({"status": "error", "error": "Invalid or missing JSON payload."}), 400
        try:
            validated = validate_manual_product_payload(payload)
            saved = save_manual_product(validated)
            return jsonify({"status": "ok", "product": saved}), 201
        except ValidationError as exc:
            return jsonify({"status": "error", "error": str(exc)}), 400

    @app.post("/api/compare")
    def api_compare():
        payload = request.get_json(silent=True)
        if payload is None:
            return jsonify({"status": "error", "error": "Invalid or missing JSON payload."}), 400
        try:
            products = resolve_products_for_comparison(payload)
            weights = validate_and_normalize_weights(payload.get("weights"))
            budget = validate_budget(payload.get("budget"))

            matrix = build_dynamic_comparison_matrix(products)
            scoring = score_products_weighted(matrix, weights=weights, budget=budget)

            history_record = save_history_entry(
                {
                    "workflow": "Dynamic Comparison",
                    "product_names": [p["name"] for p in products],
                    "categories": matrix["categories_detected"],
                    "weights": weights,
                    "budget": budget,
                    "recommended_product": scoring["best_product"],
                    "ranked_products": scoring["ranked_products"],
                }
            )

            return jsonify(
                {
                    "status": "ok",
                    "comparison_id": history_record["id"],
                    "comparison_matrix": matrix,
                    "scoring": scoring,
                }
            )
        except ValidationError as exc:
            return jsonify({"status": "error", "error": str(exc)}), 400

    @app.post("/api/workflows/prompt-chaining")
    def api_prompt_chaining():
        payload = request.get_json(silent=True)
        if payload is None:
            return jsonify({"status": "error", "error": "Invalid or missing JSON payload."}), 400
        try:
            products = resolve_products_for_comparison(payload)
            weights = validate_and_normalize_weights(payload.get("weights"))
            budget = validate_budget(payload.get("budget"))

            result = execute_prompt_chaining(products, weights=weights, budget=budget)
            rec = result["final_recommendation"]
            history_record = save_history_entry(
                {
                    "workflow": "Prompt Chaining",
                    "product_names": [p["name"] for p in products],
                    "categories": result["comparison_matrix"]["categories_detected"],
                    "weights": weights,
                    "budget": budget,
                    "recommended_product": rec["recommended_product"],
                    "ranked_products": rec["ranked_products"],
                }
            )
            result["comparison_id"] = history_record["id"]
            return jsonify({"status": "ok", **result})
        except ValidationError as exc:
            return jsonify({"status": "error", "error": str(exc)}), 400

    @app.post("/api/workflows/routing")
    def api_routing():
        payload = request.get_json(silent=True)
        if payload is None:
            return jsonify({"status": "error", "error": "Invalid or missing JSON payload."}), 400
        try:
            query = str(payload.get("query", "")).strip()
            custom_products = payload.get("products")
            result = execute_routing_workflow(query=query, products=custom_products)
            return jsonify({"status": "ok", **result})
        except ValidationError as exc:
            return jsonify({"status": "error", "error": str(exc)}), 400

    @app.post("/api/workflows/parallelization")
    def api_parallelization():
        payload = request.get_json(silent=True)
        if payload is None:
            return jsonify({"status": "error", "error": "Invalid or missing JSON payload."}), 400
        try:
            products = resolve_products_for_comparison(payload)
            weights = validate_and_normalize_weights(payload.get("weights"))
            budget = validate_budget(payload.get("budget"))

            result = execute_parallelization_workflow(products, weights=weights, budget=budget)
            agg = result["aggregated_result"]
            history_record = save_history_entry(
                {
                    "workflow": "Parallelization",
                    "product_names": [p["name"] for p in products],
                    "categories": agg["comparison_matrix"]["categories_detected"],
                    "weights": weights,
                    "budget": budget,
                    "recommended_product": agg["recommended_product"],
                    "ranked_products": agg["aggregated_ranking"],
                }
            )
            result["comparison_id"] = history_record["id"]
            return jsonify({"status": "ok", **result})
        except ValidationError as exc:
            return jsonify({"status": "error", "error": str(exc)}), 400

    @app.get("/api/history")
    def api_get_history():
        return jsonify({"status": "ok", "history": load_history()})

    @app.delete("/api/history/<comparison_id>")
    def api_delete_history(comparison_id: str):
        deleted = delete_history_entry(comparison_id)
        if not deleted:
            return jsonify({"status": "error", "error": f"Comparison '{comparison_id}' not found."}), 404
        return jsonify({"status": "ok", "deleted_id": comparison_id})

    @app.errorhandler(404)
    def handle_404(_err):
        if request.path.startswith("/api/"):
            return jsonify({"status": "error", "error": "API endpoint not found."}), 404
        return render_template("dashboard.html", active_page="dashboard"), 404

    @app.errorhandler(500)
    def handle_500(_err):
        return jsonify({"status": "error", "error": "An internal server error occurred."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
