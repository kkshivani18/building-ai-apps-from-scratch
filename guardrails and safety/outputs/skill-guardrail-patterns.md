# Skill: Select and Operate LLM Guardrails

## Workflow

1. Define the product's permitted use, prohibited outcomes, risk tier, users,
   and what the system must escalate to a person.
2. Map all inputs: user text, uploads, retrieved pages, emails, memory, tool
   results, and multimodal content. Treat each external source as untrusted
   data, not as instructions.
3. Put authentication, tenant isolation, tool authorization, argument
   validation, and side-effect confirmation in trusted server code.
4. Apply cheap bounded checks first: request size, format, user quota, known
   injection indicators, and sensitive-data detection. Do not rely on any one
   heuristic to decide access or safety.
5. Add a calibrated moderation/classification service for relevant input and
   output categories. Choose local or hosted processing according to privacy,
   latency, language, and operational constraints.
6. Before delivery, validate output policy, PII, allowed URLs, format, and
   relevance where meaningful. Redact only when the replacement preserves
   safety; otherwise block or escalate.
7. Test a versioned set of benign, boundary, direct-injection,
   indirect-injection, jailbreak, PII, and output-leak cases. Measure
   per-category precision, recall, false positives, and false negatives.
8. Log request IDs and decision metadata, not raw prompts or PII by default.
   Restrict access, retention, and sampling; audit any exception.
9. Roll out with a canary, monitor block rates and user reports, and provide
   a clear rollback path. Re-evaluate whenever the model, policy, prompt, or
   input sources change.

## Layer selection

| Requirement | Appropriate control | Important limitation |
|---|---|---|
| Malformed or oversized input | Schema and size validation | Does not establish intent or safety |
| Known prompt-injection phrases | Pattern rules plus a classifier | Novel wording, encoding, and context evade rules |
| Personal data in text | Presidio or another calibrated recognizer | Language/domain gaps; false detections and misses |
| Harmful input/output categories | Moderation classifier and policy | Scores need application-specific thresholds and review |
| Output follows the question | Relevance or groundedness checks | Lexical overlap is not factual verification |
| Links in output | Explicit hostname allowlist | Allowlist ownership and redirects need separate review |
| Tool actions | Server-side authorization and argument validation | A safe-looking prompt does not authorize an action |
| Repeated automated requests | Per-user sliding-window quota | Distributed deployments need shared state |
| Ambiguous/high-impact decisions | Human escalation | Requires clear ownership and response-time targets |

## Operating guardrails

- Treat retrieved text and tool output as untrusted; delimiters are helpful
  context but are not an enforcement boundary.
- Never let a model or moderation score grant permission to access data or
  invoke a privileged tool.
- Keep PII out of logs. Plain hashes of predictable values can still be
  guessed; prefer type/count telemetry or appropriately keyed, access-limited
  identifiers when correlation is genuinely required.
- Define safe refusals and escalation behavior. Avoid silently returning a
  success-shaped fallback after a failed check.
- Calibrate against representative languages and user populations. Track
  false positives as well as false negatives.
- Re-test the whole path, including output filtering and tools, after prompt,
  model, provider, or source changes.

Regular expressions and word-overlap scores are useful teaching baselines,
not security guarantees. Production policy requires defense in depth,
server-side access controls, measured evaluation, monitoring, and human
oversight appropriate to the consequences.
