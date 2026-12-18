# Skill: Choose LLM Caching, Rate Limiting, and Cost Controls

## Workflow

1. Establish the use case, quality and latency requirements, data sensitivity,
   request volume, and current provider pricing.
2. Collect per-request model, input/output/cached tokens, latency, retries,
   user/tier, feature, and cache status. Preserve privacy and retention limits.
3. Calculate a baseline from measured data. Separate provider spend from
   embeddings, vector storage, infrastructure, and one-time implementation.
4. Apply low-risk controls first: remove unused prompt/context tokens, use
   exact caching for deterministic calls, and verify provider-side prompt
   caching from usage metadata.
5. Add semantic caching only when repeated intents are common and the answer
   remains safe to reuse. Validate false hits on representative paraphrases
   and near misses; namespace by tenant, model, prompt/data version, and policy.
6. Route requests to the least expensive model that passes a held-out quality
   evaluation for that request category. Keep fallback and escalation rules.
7. Set per-user request/token quotas, concurrency controls, monthly budgets,
   and a circuit breaker with observable warning, throttle, and stop modes.
8. Batch only asynchronous workloads. Measure end-to-end delay, failure,
   retry, and storage costs as well as the provider discount.
9. Roll out behind a feature flag. Compare cost, quality, latency, cache
   correctness, and user impact against a baseline; retain a rollback path.
10. Recheck provider rates and cache behavior regularly. Refresh forecasts
    when traffic mix, model, prompt, or provider pricing changes.

## Choose a technique

| Workload or need | Starting choice | Validate before rollout |
|---|---|---|
| Identical deterministic input | Exact response cache | Model, full prompt, tools, temperature, locale, user/data scope, TTL |
| Stable long system prompt | Provider prompt caching | Provider-specific eligibility, cache metadata, write/read price, TTL |
| Paraphrased repeated questions | Semantic cache | False-hit rate, quality, freshness, privacy, tenant/version isolation |
| Simple FAQ vs. difficult reasoning | Model routing | Held-out quality by category and fallback behavior |
| Sudden usage spikes | Token bucket and request quota | Burst capacity, refill, concurrency, retry-after UX |
| Known monthly spend cap | Budget alert/circuit breaker | Warning, throttle, cached-only/stop thresholds and recovery |
| Offline bulk processing | Batch API | Completion window, partial failures, retries, and output reconciliation |

## Operational guardrails

- Cache only responses that are safe to reuse for the same authorization
  scope. Never allow one tenant's or user's private response to leak to another.
- Do not use a semantic similarity score as proof that two questions have the
  same intent. Evaluate confusing and high-impact examples explicitly.
- Include all response-affecting context in cache versioning or invalidation.
- Use a shared limiter for multi-instance deployments; an in-process map does
  not enforce a global quota.
- Reserve or account for estimated tokens before a provider call, then
  reconcile against actual usage. Handle retries and provider errors explicitly.
- Keep current price sources and effective dates with every cost estimate.
- Report quality, latency, error rate, and cache correctness next to savings.

Do not treat illustrative model prices, toy embeddings, or simulated traffic as
production measurements. Savings techniques compound only when their
assumptions hold; measure the combined system rather than summing each
technique's headline percentage.
