# Use It: Provider Caching and Batch Calls

The examples in `provider_examples.py` accept already-configured SDK clients.
Importing the module makes no network calls. Install the provider SDK you need
in your own environment, configure credentials using that SDK's documented
environment-variable method, and pass the client to a function. Do not put
keys in source code.

## Anthropic prompt caching

```python
import anthropic
from provider_examples import anthropic_cached_call

client = anthropic.Anthropic()
response = anthropic_cached_call(
    client,
    model="YOUR_SUPPORTED_MODEL",
    system_prompt="Your stable system instructions go here.",
    query="What is the return policy?",
)
print(response.usage)
```

Inspect the returned usage fields for cache creation and cache-read tokens.
Cache eligibility, minimum prompt sizes, TTLs, and pricing depend on the
selected model and can change; confirm them in Anthropic's current docs.

## OpenAI automatic prompt caching

```python
from openai import OpenAI
from provider_examples import openai_cached_input_tokens, openai_chat_call

client = OpenAI()
response = openai_chat_call(
    client,
    model="YOUR_SUPPORTED_MODEL",
    messages=[
        {"role": "system", "content": "Your stable system instructions go here."},
        {"role": "user", "content": "What is the return policy?"},
    ],
)
print("Cached input tokens:", openai_cached_input_tokens(response))
```

## OpenAI Batch API

Use the batch helper only for work that can finish asynchronously. It writes a
JSONL request file at the path you supply and then uploads/submits that file.
The caller is responsible for polling the batch, retrieving results, and
deleting the local input file when it is no longer needed.

```python
from openai import OpenAI
from provider_examples import submit_openai_batch

client = OpenAI()
batch = submit_openai_batch(
    client,
    model="YOUR_SUPPORTED_MODEL",
    queries=["Summarize document A", "Classify document B"],
    jsonl_path="batch_input.jsonl",
)
print(batch.id, batch.status)
```

## Redis semantic cache

`RedisSemanticCache` demonstrates embedding lookup with a bounded namespace,
TTL, and `SCAN` rather than Redis `KEYS`. Supply a Redis client and an embedding
client explicitly. It linearly compares stored vectors and is only suitable
for a small teaching cache; use Redis vector search or another ANN index for
larger collections. The namespace must incorporate tenant and prompt version.
In production, also include model, locale, policy/data version, and any other
response-affecting inputs in the cache key; enforce authorization before
serving a hit and invalidate entries when source data changes.

All code samples make billable network calls only when invoked. The included
build demo and exercises are offline. Provider rates and cache behavior are
not constants; verify current official documentation before estimating costs.
