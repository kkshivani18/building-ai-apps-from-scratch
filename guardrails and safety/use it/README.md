# Use It: Moderation and PII Redaction

The adapters in `guardrail_providers.py` accept configured clients/engines and
make no calls when imported. The standard library build demo and exercises
remain offline.

## OpenAI Moderation API

Install the OpenAI SDK in your environment and configure its key through the
SDK's supported environment-variable mechanism. Do not put credentials in
source files. Moderation sends the text to the provider, so first confirm that
the data may be sent to that service under your privacy and retention policy.

```python
from openai import OpenAI
from guardrail_providers import moderate_text

client = OpenAI()
result = moderate_text(
    client,
    "A short user or model response to classify.",
)
if result["flagged"]:
    print("Blocked categories:", result["flagged_categories"])
```

The helper returns provider flags and scores without copying the input text
into its result. Select score thresholds using your own validation set; do not
treat a moderation score as a universal policy decision.

## Microsoft Presidio

Install and configure Presidio's analyzer and anonymizer separately. The
adapter accepts engine instances so applications can configure recognizers,
NLP models, languages, and replacement policies explicitly.

```python
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from guardrail_providers import anonymize_with_presidio

analyzer = AnalyzerEngine()
anonymizer = AnonymizerEngine()
result = anonymize_with_presidio(
    "Contact demo@example.test for account help.",
    analyzer,
    anonymizer,
    entities=["EMAIL_ADDRESS", "PHONE_NUMBER", "US_SSN"],
)
print(result["text"])
print(result["entity_types"])
```

## Deployment notes

- Run cheap local checks before paid or remote moderation calls, but do not
  let a regex result replace an authorization or access-control decision.
- Validate both user input and model output. Apply the same untrusted-data
  policy to retrieved documents and tool results; delimiters alone do not make
  prompt injection impossible.
- Scrub or reject sensitive input before sending it to a model. Keep raw text
  out of logs and review hashes carefully because hashes of low-entropy PII
  can be guessed.
- Keep tool permissions server-side. The model must never grant itself
  access because a classifier marked a request safe.
- Measure false positives, false negatives, latency, and user impact for each
  policy version. Escalate ambiguous or high-impact cases to human review.

The included regex/overlap implementations are teaching examples, not
production-grade safety systems. Use current official provider documentation
for API behavior, pricing, retention, and supported categories.
