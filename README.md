
# Smart Product Comparison & Recommendation System

> **100% Rule-Based Agentic Workflow Application** — Built completely with Python, Flask, HTML5/CSS3/JavaScript, and Chart.js **without** Gemini, OpenAI, Claude, or any external LLM/AI API.

---

## 1. Project Abstract
The **Smart Product Comparison & Recommendation System** is a locally runnable, category-independent web application that compares products, normalizes heterogeneous specifications, applies user-weighted multi-criteria scoring, and generates transparent recommendations using three deterministic agentic workflow patterns: **Prompt Chaining**, **Intelligent Routing**, and **Parallelization** (`concurrent.futures.ThreadPoolExecutor`).

## 2. Problem Statement
Online shoppers face fragmented specification sheets, inconsistent measurement units (e.g., `TB` vs `GB`, `kg` vs `g`), missing attributes, and rigid category-locked comparison tables. Relying on external LLM APIs adds latency, API key management, rate limits, and hallucination risks (invented prices or benchmarks). There is a need for an offline, transparent, rule-based agentic architecture that processes arbitrary product categories accurately using verifiable Python logic.

## 3. Objectives
- Support **any product category** (Smartphones, Laptops, Headphones, Home Appliances, Furniture, and custom user-entered categories) via a single reusable comparison engine.
- Allow both **predefined JSON dataset selection** and **manual dynamic product entry** (including cross-category or mixed predefined + manual comparisons).
- Demonstrate three real Python agentic workflows (**Prompt Chaining**, **Routing**, **Parallelization**) with full visibility in the web UI.
- Never fabricate missing specifications, prices, or ratings — label unavailable fields as `"Not provided"` and exclude them fairly from numerical calculations.

## 4. Existing System
Traditional comparison portals suffer from:
- Hardcoded category templates that fail when comparing new categories or custom entries.
- Opaque rankings that do not reflect user-specific weights (Price vs. Performance vs. Features).
- External LLM wrappers that require paid API keys and risk hallucinating specifications.

## 5. Proposed System
Our rule-based agentic system introduces:
1. A **Dynamic Specification Normalizer** and **Category-Independent Comparison Engine** (`engine/`).
2. **Weighted Scoring Engine** (`scoring_engine.py`) with normalized user preferences (`Price`, `Performance`, `Features`) and budget compliance.
3. **Three Independent Agentic Workflows**:
   - **Prompt Chaining** (4 sequential agents passing structured outputs stage-to-stage).
   - **Routing** (rule-based query router dispatching strictly to 1 of 5 specialized agents).
   - **Parallelization** (3 independent agents executing concurrently via `ThreadPoolExecutor` + a separate Result Aggregator).

## 6. Technology Stack
- **Backend:** Python 3, Flask, Flask-CORS (with header fallback), `concurrent.futures.ThreadPoolExecutor`
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Chart.js, LocalStorage (temporary compare tray)
- **Data Storage:** Local JSON files (`data/products.json`, `data/categories.json`, `data/manual_products.json`, `data/history.json`)
- **Testing:** `pytest` / Python `unittest`

## 7. System Architecture
```text
Browser (HTML5 / CSS3 / JS / Chart.js / LocalStorage Tray)
   │
   ▼  HTTP REST (JSON)
Flask App (app.py) & Input Validators (utils/validators.py)
   │
   ├──► Workflow 1: Prompt Chaining (workflows/prompt_chaining.py)
   │       Stage 1: ProductAnalyzer → Stage 2: FeatureComparison → Stage 3: PriceAnalysis → Stage 4: Recommendation
   │
   ├──► Workflow 2: Intelligent Routing (workflows/routing.py)
   │       RouterAgent ──► [Smartphone | Laptop | Audio | Appliance | General] Agent (only 1 runs)
   │
   ├──► Workflow 3: Parallelization (workflows/parallelization.py)
   │       ThreadPoolExecutor(3) ─┬─ PriceAnalysisAgent
   │                              ├─ PerformanceAnalysisAgent
   │                              └─ FeatureQualityAgent
   │                              └──► Result Aggregator
   │
   └──► Shared Core Engine (engine/) + Local JSON Store (data/)
           specification_normalizer.py • comparison_engine.py • scoring_engine.py
```

## 8. Explanation of Three Workflow Patterns
1. **Prompt Chaining (`workflows/prompt_chaining.py`):** Breaks comparison into 4 sequential stages where each stage consumes the structured dictionary emitted by the previous stage (`Product Information Analyzer` → `Feature Comparison Agent` → `Price & Value Analysis Agent` → `Final Recommendation Agent`).
2. **Routing (`workflows/routing.py`):** `RouterAgent` inspects word-boundary keywords, category hints, and intent signals (`camera_quality`, `software_development`, `battery_endurance`, `energy_efficiency`, `budget_value`, etc.) and invokes **only** the single most relevant specialist agent. Ambiguous queries route to `GeneralProductComparisonAgent` with a clarification flag.
3. **Parallelization (`workflows/parallelization.py`):** Submits three independent workers (`Price Analysis`, `Performance Analysis`, `Feature & Quality Analysis`) simultaneously on the original dataset using `concurrent.futures.ThreadPoolExecutor`, then merges their results in `aggregate_parallel_results`.

## 9. Agent Responsibilities
| Agent | File | Role |
| --- | --- | --- |
| Product Information Analyzer | `agents/product_analyzer.py` | Validates products, normalizes specs/units, flags missing fields |
| Feature Comparison Agent | `agents/feature_comparison.py` | Compares specs, finds leaders, ratings, warranties, pros/cons |
| Price & Value Analysis Agent | `agents/price_analysis.py` | Computes price differences, budget fit, and value-for-money |
| Final Recommendation Agent | `agents/recommendation.py` | Combines upstream outputs + weights into ranked recommendation |
| Performance Analysis Agent | `agents/performance_agent.py` | Parallel worker scoring CPU, RAM, storage, battery, efficiency |
| Router Agent | `agents/router_agent.py` | Classifies user query intent/category and selects 1 specialist |
| Smartphone / Laptop / Audio / Appliance / General Agents | `agents/*_agent.py` | Category-specific rule-based evaluation handlers |

## 10. Dataset Structure
- `data/products.json` contains **18 illustrative sample products** across Smartphones (`Apple`, `Samsung`, `Google`, `OnePlus`), Laptops (`Dell`, `HP`, `Lenovo`, `ASUS`, `Apple`), Headphones (`Sony`, `Bose`, `JBL`, `boAt`), Home Appliances (`Samsung`, `Whirlpool`, `LG`), and Furniture (`ErgoFlex`, `WorkMate`).
- Every sample record carries `"is_sample": true` and a dataset disclaimer: prices and ratings are **illustrative sample data, not live market prices**.
- `data/categories.json` defines category key specs and numeric scoring directions (`higher_better` / `lower_better`), allowing new categories to be added without changing Python engine code.

## 11. Folder Structure
```text
smart-product-comparator/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── agents/
│   ├── __init__.py
│   ├── appliance_agent.py
│   ├── audio_agent.py
│   ├── feature_comparison.py
│   ├── general_agent.py
│   ├── laptop_agent.py
│   ├── performance_agent.py
│   ├── price_analysis.py
│   ├── product_analyzer.py
│   ├── recommendation.py
│   ├── router_agent.py
│   └── smartphone_agent.py
├── workflows/
│   ├── __init__.py
│   ├── parallelization.py
│   ├── prompt_chaining.py
│   └── routing.py
├── engine/
│   ├── __init__.py
│   ├── comparison_engine.py
│   ├── scoring_engine.py
│   └── specification_normalizer.py
├── data/
│   ├── categories.json
│   ├── history.json
│   ├── manual_products.json
│   └── products.json
├── utils/
│   ├── __init__.py
│   ├── helpers.py
│   └── validators.py
├── templates/
│   ├── index.html
│   ├── dashboard.html
│   ├── products.html
│   ├── compare.html
│   ├── chaining.html
│   ├── routing.html
│   ├── parallelization.html
│   ├── history.html
│   └── about.html
├── static/
│   ├── css/style.css
│   └── js/
│       ├── app.js
│       ├── comparison.js
│       └── workflows.js
└── tests/
    ├── __init__.py
    ├── test_api.py
    ├── test_engine_and_validation.py
    ├── test_parallelization.py
    ├── test_prompt_chaining.py
    └── test_routing.py
```

## 12. Installation Instructions (Kali Linux)
```bash
cd "/home/rakshan/Desktop/Agentic Ai Workflow Task1/smart-product-comparator"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
*(Note: No `.env` API keys are required.)*

## 13. Execution Instructions (Kali Linux)
```bash
cd "/home/rakshan/Desktop/Agentic Ai Workflow Task1/smart-product-comparator"
source .venv/bin/activate   # or use system python3 if Flask is installed globally
python3 app.py
```
Open **`http://127.0.0.1:5000`** in your browser.

## 14. API Documentation
| Method | Endpoint | Request Body / Query | Response |
| --- | --- | --- | --- |
| `GET` | `/api/dashboard` | — | Totals, category counts, workflows, recent history |
| `GET` | `/api/products` | `?category=&search=` | Filtered product list + disclaimer |
| `GET` | `/api/products/categories` | — | Category metadata and product counts |
| `GET` | `/api/products/<product_id>` | — | Single product (`200` or `404`) |
| `POST` | `/api/products/manual` | `{name, category, brand, price, specifications, features}` | Saved manual product (`201`) |
| `POST` | `/api/compare` | `{product_ids / products, weights, budget}` | Dynamic matrix + weighted ranking + `comparison_id` |
| `POST` | `/api/workflows/prompt-chaining` | `{product_ids / products, weights, budget}` | 4 sequential stage traces + recommendation |
| `POST` | `/api/workflows/routing` | `{query, products?}` | Router decision + specialist agent response |
| `POST` | `/api/workflows/parallelization` | `{product_ids / products, weights, budget}` | 3 concurrent worker outputs + thread telemetry + aggregator |
| `GET` | `/api/history` | — | Saved comparisons (`history.json`) |
| `DELETE` | `/api/history/<comparison_id>` | — | Deletes history record (`200` or `404`) |

## 15. Sample Inputs and Outputs
**Routing Request (`POST /api/workflows/routing`):**
```json
{ "query": "Which laptop is better for software development?" }
```
**Sample Response Summary:**
- `selected_agent`: `"Laptop Comparison Agent"`
- `detected_category`: `"Laptops"`
- `detected_intents`: `["software_development"]`
- `agent_response.recommended_product`: `"Lenovo IdeaPad Slim 5 (Sample)"` (or top-scoring multi-core 16GB RAM model)

## 16. Testing Instructions
```bash
cd "/home/rakshan/Desktop/Agentic Ai Workflow Task1/smart-product-comparator"
python3 -m pytest -v
```
Tests cover Prompt Chaining (smartphones, laptops, cross-category), Routing (all 5 agents + ambiguous query), Parallelization (concurrent `threading.Barrier` proof across 3 worker threads), dynamic engine unit compatibility, missing/invalid inputs, and all Flask REST API endpoints.

## 17. Limitations
- Rule-based scoring relies on provided or sample specifications rather than live e-commerce scraping.
- Free-form text specs without standard unit labels are treated as categorical strings rather than numerical metrics.
- Incompatible units (e.g., `Wh` vs `mAh`) are flagged rather than guessed.

## 18. Future Enhancements
- User-editable category weight presets in the UI.
- CSV / PDF export of comparison matrices and workflow traces.
- Automated unit-test CI workflow and optional SQLite storage backend for large catalogs.

## 19. Conclusion
This project demonstrates that sophisticated multi-agent comparison workflows—**Prompt Chaining**, **Intelligent Routing**, and **ThreadPool Parallelization**—can be built cleanly from scratch in pure Python and Flask with transparent scoring, zero external LLM dependencies, and zero hallucination risk.
