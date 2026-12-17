# Skill: Choose and Run an LLM Evaluation

## Workflow

1. Identify the application task, risk of failure, expected output, and
   available evaluation budget.
2. Build separate golden, adversarial, and representative test sets. Keep
   evaluation examples out of prompts and training data.
3. Choose deterministic assertions for exact requirements such as JSON
   validity, required strings, safety refusals, and schema compliance.
4. Use ROUGE or BLEU only when wording overlap is meaningful. Use semantic
   metrics or a calibrated LLM judge for meaning-sensitive quality. Use human
   review to calibrate judges and resolve high-impact uncertainty.
5. Define anchored rubrics, test judge agreement, and track model, prompt,
   dataset, and judge versions.
6. Compare every candidate against a known-good baseline on the same cases.
   Report overall and per-category results with confidence intervals.
7. Set explicit regression thresholds and a ship/block rule before reviewing
   candidate results.
8. Track judge calls, token usage, latency, and cost. Keep estimates distinct
   from measured provider usage.

## Method selection

| Need | Starting method | Limitation to report |
|---|---|---|
| Exact format or required phrase | Deterministic assertion | Does not establish semantic correctness |
| Text overlap for a reference-based task | ROUGE-L or BLEU | Paraphrases can score poorly; wrong text can overlap |
| Semantic quality at scale | Calibrated LLM-as-judge | Judge bias, variance, and API cost |
| Compare two candidate outputs | Pairwise judge | Position and verbosity bias; randomize order |
| High-impact or ambiguous cases | Expert human review | Slow and costly; sample intentionally |

## Regression checklist

- Is the same versioned dataset used for baseline and candidate?
- Are critical categories reported separately from the aggregate?
- Are confidence intervals and sample counts shown?
- Are regressions evaluated against predeclared thresholds?
- Are judge scores calibrated against a human-reviewed sample?
- Are cost, latency, and safety tracked alongside quality?

Never describe a metric as proof of quality without stating its limits and
showing the evaluation data and procedure.
