# Production LLM Shipping Checklist

Use this decision framework before enabling production traffic.

| Area | Pass condition | Fail condition |
|---|---|---|
| Security | API keys are environment-only; CORS is restricted | Secrets in code or wildcard production CORS |
| Protection | Rate limits are enforced per user | No limit or only global limit |
| Input safety | Injection and PII checks run before model calls | Unchecked user text reaches the provider |
| Output safety | Unsafe content and format are validated | Raw model output is returned unchecked |
| Cache | TTL, size limit, and hit metrics are configured | Unbounded cache or no eviction |
| Streaming | SSE or WebSocket is responsive and terminal events are defined | Spinner-only or missing stream termination |
| Reliability | Timeout, 3 retries, jitter, and fallback chain exist | Unbounded retry or no fallback |
| Observability | Structured logs include request ID and key latency/cost fields | Console-only logs |
| Cost | Per-user, per-model, and aggregate limits are visible | Only provider bill is available |
| Operations | Health check covers service and dependencies | Static process-only health check |
| Capacity | P50 < 2 seconds, P99 < 10 seconds | Target thresholds are exceeded |
| Economics | Cache hit rate > 30%; cost per request < $0.01 | Target thresholds are exceeded |
| Safety rate | Guardrail block rate < 5% | Block rate is 5% or higher |
| Load test | 100 concurrent requests complete without crashes | Tail failures or resource exhaustion |

## Decision

- **Ship:** every Critical item passes and all thresholds have evidence.
- **Ship with conditions:** no Critical item fails, and named owners own all
  remaining failures with deadlines.
- **Do not ship:** any security, reliability, data-safety, or capacity
  Critical item fails.
