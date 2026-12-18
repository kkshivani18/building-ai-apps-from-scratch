# Caching, Rate Limiting & Cost Exercises

Run from the repository root in PowerShell:

```powershell
.\ai-course\Scripts\python.exe "caching, rate limiting and cost\build it\run_the_demo.py"
.\ai-course\Scripts\python.exe "caching, rate limiting and cost\exercises\01_lru_semantic_cache.py"
.\ai-course\Scripts\python.exe "caching, rate limiting and cost\exercises\02_cost_projection.py"
.\ai-course\Scripts\python.exe "caching, rate limiting and cost\exercises\03_tiered_semantic_cache.py"
.\ai-course\Scripts\python.exe "caching, rate limiting and cost\exercises\04_embedding_model_router.py"
.\ai-course\Scripts\python.exe "caching, rate limiting and cost\exercises\05_budget_circuit_breaker.py"
```

1. **LRU eviction:** compare oldest-first and least-recently-used eviction on
   the same deterministic request sequence. The small workload makes the
   difference visible; it is not a universal hit-rate benchmark.
2. **Cost projection:** project month-end cost using trailing seven-day
   weekday/weekend averages and flag estimates more than 20% over budget.
   The command uses illustrative calls; use timestamped production logs for a
   useful forecast.
3. **Tiered semantic cache:** directly return high-confidence lexical matches,
   label medium matches with a disclaimer, and record satisfaction by tier.
4. **Model router:** classify a 20-query test set against 50 labeled examples.
   Its bag-of-words vectors are an offline baseline, not pretrained semantic
   embeddings; the printed accuracy is specific to this tiny dataset.
5. **Budget circuit breaker:** simulate 1,000 calls and verify warning,
   cheap-model, and cache-only modes at 70%, 85%, and 95% of budget.

All examples are offline and use illustrative pricing. The in-memory caches,
limiter, and tracker are single-process teaching implementations, not
distributed production services. Replace the toy embedder, validate cache
scope and freshness, use shared infrastructure for multi-instance limits, and
confirm current provider prices before making business decisions.
