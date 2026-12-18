# Prompt Architecture Reviewer

Review the following LLM application architecture against this production
shipping checklist:

1. Authentication and rate limiting exist at the API gateway.
2. Input and output guardrails are active.
3. Prompt templates are versioned and support controlled rollouts.
4. Semantic caching is configured with a TTL and eviction limit.
5. Model calls use a timeout, exponential backoff, jitter, and fallback chain.
6. Streaming uses SSE or an explicitly justified alternative.
7. Request logs include request ID, user ID, prompt version, model, token counts,
   latency, cache status, guardrail status, cost, and errors.
8. Cost is tracked per request, per user, and in aggregate.
9. Health checks report each dependency.
10. Input and output token limits are enforced.
11. CORS is restricted to production origins.
12. Load testing covers concurrent traffic and tail latency.

For each item, return:

- **Status:** Pass, Fail, or Unknown
- **Evidence:** What in the architecture proves the status
- **Risk:** User, cost, security, or availability impact
- **Recommendation:** A specific, actionable change
- **Priority:** Critical, High, Medium, or Low

Conclude with a ship recommendation: **Ship**, **Ship with conditions**, or
**Do not ship**. Do not mark a failed or unknown item as passing.
