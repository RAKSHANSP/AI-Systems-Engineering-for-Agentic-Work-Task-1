# Three Agentic Workflow Concepts — Code Reference

This project implements three rule-based agentic workflows in pure Python (zero external LLMs):

1. **Prompt Chaining:** `workflows/prompt_chaining.py` (runnable demo: `concepts/1_prompt_chaining.py`)
2. **Intelligent Routing:** `workflows/routing.py` + `agents/router_agent.py` (runnable demo: `concepts/2_routing.py`)
3. **Parallelization:** `workflows/parallelization.py` (runnable demo: `concepts/3_parallelization.py`)

---

## Run Each Concept Individually
```bash
python3 concepts/1_prompt_chaining.py
python3 concepts/2_routing.py
python3 concepts/3_parallelization.py
```

---

## 1. Prompt Chaining (`workflows/prompt_chaining.py`)
- Stage 1: `agents/product_analyzer.py` (`run_product_analyzer`)
- Stage 2: `agents/feature_comparison.py` (`run_feature_comparison`)
- Stage 3: `agents/price_analysis.py` (`run_price_analysis_stage`)
- Stage 4: `agents/recommendation.py` (`run_recommendation_stage`)
- Flask Endpoint: `POST /api/workflows/prompt-chaining`

## 2. Routing (`workflows/routing.py` + `agents/router_agent.py`)
- Router: `agents/router_agent.py` (`route_user_query`)
- Specialist Agents: `smartphone_agent.py`, `laptop_agent.py`, `audio_agent.py`, `appliance_agent.py`, `general_agent.py`
- Flask Endpoint: `POST /api/workflows/routing`

## 3. Parallelization (`workflows/parallelization.py`)
- Concurrent Executor: `concurrent.futures.ThreadPoolExecutor(max_workers=3)`
- Parallel Workers: `run_parallel_price_agent`, `run_parallel_performance_agent`, `run_parallel_feature_quality_agent`
- Result Aggregator: `aggregate_parallel_results`
- Flask Endpoint: `POST /api/workflows/parallelization`
