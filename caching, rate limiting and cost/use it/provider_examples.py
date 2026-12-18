"""Opt-in provider integrations. Pass configured SDK clients; nothing runs on import."""

import hashlib
import json
import math
from pathlib import Path
import uuid


def anthropic_cached_call(client, model, system_prompt, query, max_tokens=1024):
    """Make one Anthropic Messages call with an ephemeral system-prompt cache."""
    return client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=[
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": query}],
    )


def openai_chat_call(client, model, messages, **options):
    """Make a Chat Completions call; OpenAI prompt caching is provider-managed."""
    return client.chat.completions.create(
        model=model,
        messages=messages,
        **options,
    )


def openai_cached_input_tokens(response):
    """Return provider-reported cached prompt tokens, or zero when absent."""
    usage = getattr(response, "usage", None)
    prompt_details = getattr(usage, "prompt_tokens_details", None)
    return getattr(prompt_details, "cached_tokens", 0) or 0


def submit_openai_batch(client, model, queries, jsonl_path):
    """Write JSONL and submit an asynchronous Chat Completions batch."""
    path = Path(jsonl_path)
    with path.open("w", encoding="utf-8") as output_file:
        for index, query in enumerate(queries):
            request = {
                "custom_id": f"request-{index}",
                "method": "POST",
                "url": "/v1/chat/completions",
                "body": {
                    "model": model,
                    "messages": [{"role": "user", "content": query}],
                },
            }
            output_file.write(json.dumps(request) + "\n")
    with path.open("rb") as batch_input:
        uploaded = client.files.create(file=batch_input, purpose="batch")
    return client.batches.create(
        input_file_id=uploaded.id,
        endpoint="/v1/chat/completions",
        completion_window="24h",
    )


class RedisSemanticCache:
    """Small-cache Redis example; replace its scan with a vector index at scale."""

    def __init__(
        self,
        redis_client,
        embedding_client,
        tenant_id,
        prompt_version,
        similarity_threshold=0.95,
        ttl_seconds=3600,
        embedding_model="text-embedding-3-small",
    ):
        if not tenant_id or not prompt_version:
            raise ValueError("tenant_id and prompt_version are required cache boundaries")
        if not 0 <= similarity_threshold <= 1 or ttl_seconds <= 0:
            raise ValueError("Invalid similarity threshold or TTL")
        self.redis = redis_client
        self.embedding_client = embedding_client
        tenant_key = hashlib.sha256(tenant_id.encode("utf-8")).hexdigest()
        version_key = hashlib.sha256(prompt_version.encode("utf-8")).hexdigest()
        self.prefix = f"llm-cache:{tenant_key}:{version_key}:"
        self.threshold = similarity_threshold
        self.ttl_seconds = ttl_seconds
        self.embedding_model = embedding_model

    def _embed(self, text):
        response = self.embedding_client.embeddings.create(
            model=self.embedding_model,
            input=text,
        )
        return response.data[0].embedding

    @staticmethod
    def _cosine(a, b):
        if len(a) != len(b):
            return 0.0
        dot = sum(left * right for left, right in zip(a, b))
        norm_a = math.sqrt(sum(value * value for value in a))
        norm_b = math.sqrt(sum(value * value for value in b))
        if not norm_a or not norm_b:
            return 0.0
        return dot / (norm_a * norm_b)

    def get(self, query):
        query_embedding = self._embed(query)
        best_entry = None
        best_similarity = 0.0
        for key in self.redis.scan_iter(match=f"{self.prefix}*"):
            raw_entry = self.redis.get(key)
            if raw_entry is None:
                continue
            entry = json.loads(raw_entry)
            similarity = self._cosine(query_embedding, entry["embedding"])
            if similarity > best_similarity:
                best_similarity = similarity
                best_entry = entry
        if best_entry is None or best_similarity < self.threshold:
            return None
        return {
            "response": best_entry["response"],
            "similarity": round(best_similarity, 4),
            "original_query": best_entry["query"],
        }

    def put(self, query, response):
        entry = {
            "query": query,
            "embedding": self._embed(query),
            "response": response,
        }
        key = f"{self.prefix}{uuid.uuid4().hex}"
        self.redis.set(
            key,
            json.dumps(entry),
            ex=self.ttl_seconds,
        )
