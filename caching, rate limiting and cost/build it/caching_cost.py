"""Offline building blocks for LLM caching, rate limiting, and cost control."""

from collections import Counter, OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import re
import time
from typing import Any, Callable


# Illustrative USD rates per million tokens; check provider pricing before use.
MODEL_PRICING = {
    "gpt-4o": {"input": 2.50, "output": 10.00, "cached_input": 1.25},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60, "cached_input": 0.075},
    "gpt-4.1": {"input": 2.00, "output": 8.00, "cached_input": 0.50},
    "gpt-4.1-mini": {"input": 0.40, "output": 1.60, "cached_input": 0.10},
    "gpt-4.1-nano": {"input": 0.10, "output": 0.40, "cached_input": 0.025},
    "o3": {"input": 2.00, "output": 8.00, "cached_input": 0.50},
    "o3-mini": {"input": 1.10, "output": 4.40, "cached_input": 0.55},
    "o4-mini": {"input": 1.10, "output": 4.40, "cached_input": 0.275},
    "claude-opus-4": {"input": 15.00, "output": 75.00, "cached_input": 1.50},
    "claude-sonnet-4": {"input": 3.00, "output": 15.00, "cached_input": 0.30},
    "claude-haiku-3.5": {"input": 0.80, "output": 4.00, "cached_input": 0.08},
    "gemini-2.5-pro": {"input": 1.25, "output": 10.00, "cached_input": 0.3125},
    "gemini-2.5-flash": {"input": 0.15, "output": 0.60, "cached_input": 0.0375},
}


def _validate_token_count(name: str, value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def calculate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cached_input_tokens: int = 0,
) -> dict[str, Any]:
    """Return an estimated USD breakdown using illustrative per-million rates."""
    if model not in MODEL_PRICING:
        raise ValueError(f"Unknown model: {model}")
    _validate_token_count("input_tokens", input_tokens)
    _validate_token_count("output_tokens", output_tokens)
    _validate_token_count("cached_input_tokens", cached_input_tokens)
    if cached_input_tokens > input_tokens:
        raise ValueError("cached_input_tokens cannot exceed input_tokens")

    pricing = MODEL_PRICING[model]
    non_cached_tokens = input_tokens - cached_input_tokens
    input_cost = non_cached_tokens * pricing["input"] / 1_000_000
    cached_cost = cached_input_tokens * pricing["cached_input"] / 1_000_000
    output_cost = output_tokens * pricing["output"] / 1_000_000
    return {
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cached_input_tokens": cached_input_tokens,
        "input_cost": round(input_cost, 8),
        "cached_input_cost": round(cached_cost, 8),
        "output_cost": round(output_cost, 8),
        "total_cost": round(input_cost + cached_cost + output_cost, 8),
    }


class ExactCache:
    """Bounded TTL cache for deterministic requests (temperature zero only)."""

    def __init__(
        self,
        max_size: int = 1000,
        ttl_seconds: float = 3600,
        clock: Callable[[], float] = time.monotonic,
    ):
        if max_size < 1 or ttl_seconds <= 0:
            raise ValueError("max_size and ttl_seconds must be positive")
        self.cache: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self.max_size = max_size
        self.ttl = ttl_seconds
        self._clock = clock
        self.hits = 0
        self.misses = 0

    @staticmethod
    def _hash(model: str, messages: list[dict[str, Any]], temperature: float) -> str:
        key_data = json.dumps(
            {
                "model": model,
                "messages": messages,
                "temperature": float(temperature),
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(key_data.encode("utf-8")).hexdigest()

    def get(
        self,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float = 0.0,
    ) -> Any | None:
        if temperature != 0:
            self.misses += 1
            return None
        key = self._hash(model, messages, temperature)
        entry = self.cache.get(key)
        if entry is not None:
            stored_at, response = entry
            if self._clock() - stored_at < self.ttl:
                self.cache.move_to_end(key)
                self.hits += 1
                return response
            del self.cache[key]
        self.misses += 1
        return None

    def put(
        self,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float,
        response: Any,
    ) -> None:
        if temperature != 0:
            return
        key = self._hash(model, messages, temperature)
        self.cache.pop(key, None)
        self.cache[key] = (self._clock(), response)
        while len(self.cache) > self.max_size:
            self.cache.popitem(last=False)

    def stats(self) -> dict[str, int | float]:
        total = self.hits + self.misses
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": round(self.hits / total, 4) if total else 0.0,
            "cache_size": len(self.cache),
        }


def simple_embed(text: str) -> dict[str, float]:
    """Create a small lexical vector for teaching; not a production embedding."""
    counts = Counter(re.findall(r"[a-z0-9]+", text.lower()))
    norm = math.sqrt(sum(count * count for count in counts.values()))
    if norm == 0:
        return {}
    return {word: count / norm for word, count in counts.items()}


def cosine_similarity(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    return sum(value * b.get(word, 0.0) for word, value in a.items())


@dataclass
class SemanticCacheEntry:
    query: str
    embedding: dict[str, float]
    response: Any
    timestamp: float
    last_accessed: float
    access_count: int = 1


class SemanticCache:
    """Small in-memory semantic cache using lexical similarity as a toy embedder."""

    def __init__(
        self,
        similarity_threshold: float = 0.85,
        max_size: int = 500,
        ttl_seconds: float = 3600,
        eviction_policy: str = "oldest",
        clock: Callable[[], float] = time.monotonic,
    ):
        if not 0 <= similarity_threshold <= 1:
            raise ValueError("similarity_threshold must be between 0 and 1")
        if max_size < 1 or ttl_seconds <= 0:
            raise ValueError("max_size and ttl_seconds must be positive")
        if eviction_policy not in {"oldest", "lru"}:
            raise ValueError("eviction_policy must be 'oldest' or 'lru'")
        self.entries: list[SemanticCacheEntry] = []
        self.threshold = similarity_threshold
        self.max_size = max_size
        self.ttl = ttl_seconds
        self.eviction_policy = eviction_policy
        self._clock = clock
        self.hits = 0
        self.misses = 0

    def _remove_expired(self, now: float) -> None:
        self.entries = [entry for entry in self.entries if now - entry.timestamp < self.ttl]

    def find_best_match(self, query: str) -> tuple[SemanticCacheEntry, float] | None:
        now = self._clock()
        self._remove_expired(now)
        query_embedding = simple_embed(query)
        best: tuple[SemanticCacheEntry, float] | None = None
        for entry in self.entries:
            similarity = cosine_similarity(query_embedding, entry.embedding)
            if best is None or similarity > best[1]:
                best = (entry, similarity)
        return best

    def get(self, query: str) -> dict[str, Any] | None:
        best = self.find_best_match(query)
        if best is not None and best[1] >= self.threshold:
            entry, similarity = best
            self.record_hit(entry)
            return {
                "response": entry.response,
                "similarity": round(similarity, 4),
                "original_query": entry.query,
            }
        self.misses += 1
        return None

    def record_hit(self, entry: SemanticCacheEntry) -> None:
        entry.access_count += 1
        entry.last_accessed = self._clock()
        self.hits += 1

    def put(self, query: str, response: Any) -> None:
        now = self._clock()
        self._remove_expired(now)
        if len(self.entries) >= self.max_size:
            eviction_key = (
                (lambda entry: entry.timestamp)
                if self.eviction_policy == "oldest"
                else (lambda entry: entry.last_accessed)
            )
            self.entries.remove(min(self.entries, key=eviction_key))
        self.entries.append(
            SemanticCacheEntry(
                query=query,
                embedding=simple_embed(query),
                response=response,
                timestamp=now,
                last_accessed=now,
            )
        )

    def stats(self) -> dict[str, int | float]:
        total = self.hits + self.misses
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": round(self.hits / total, 4) if total else 0.0,
            "cache_size": len(self.entries),
        }


@dataclass
class _TokenBucket:
    tokens: int
    capacity: int
    refill_rate: int
    last_refill: float
    request_timestamps: list[float]
    max_rpm: int
    tier: str
    total_tokens_used: int = 0


class TokenBucketRateLimiter:
    """In-memory per-user token buckets with request-per-minute limits."""

    TIERS = {
        "free": {"capacity": 50_000, "refill_rate": 500, "max_rpm": 10},
        "pro": {"capacity": 500_000, "refill_rate": 5_000, "max_rpm": 60},
        "enterprise": {"capacity": 5_000_000, "refill_rate": 50_000, "max_rpm": 300},
    }

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self.buckets: dict[str, _TokenBucket] = {}
        self._clock = clock

    def _get_bucket(self, user_id: str, tier: str) -> _TokenBucket:
        if tier not in self.TIERS:
            raise ValueError(f"Unknown tier: {tier}")
        now = self._clock()
        config = self.TIERS[tier]
        bucket = self.buckets.get(user_id)
        if bucket is None:
            bucket = _TokenBucket(
                tokens=config["capacity"],
                capacity=config["capacity"],
                refill_rate=config["refill_rate"],
                last_refill=now,
                request_timestamps=[],
                max_rpm=config["max_rpm"],
                tier=tier,
            )
            self.buckets[user_id] = bucket
        elif bucket.tier != tier:
            self._refill(bucket, now)
            bucket.capacity = config["capacity"]
            bucket.tokens = min(bucket.tokens, bucket.capacity)
            bucket.refill_rate = config["refill_rate"]
            bucket.max_rpm = config["max_rpm"]
            bucket.tier = tier
        return bucket

    def _refill(self, bucket: _TokenBucket, now: float) -> None:
        elapsed = max(0.0, now - bucket.last_refill)
        refill = int(elapsed * bucket.refill_rate)
        if refill:
            bucket.tokens = min(bucket.capacity, bucket.tokens + refill)
            bucket.last_refill = now

    def check(self, user_id: str, tokens_needed: int, tier: str = "free") -> dict[str, Any]:
        _validate_token_count("tokens_needed", tokens_needed)
        bucket = self._get_bucket(user_id, tier)
        now = self._clock()
        self._refill(bucket, now)
        bucket.request_timestamps = [
            timestamp for timestamp in bucket.request_timestamps if now - timestamp < 60
        ]
        if tokens_needed > bucket.capacity:
            return {
                "allowed": False,
                "reason": "token_limit",
                "tokens_available": bucket.tokens,
                "retry_after_seconds": None,
            }
        if len(bucket.request_timestamps) >= bucket.max_rpm:
            retry_after = max(0.0, 60 - (now - bucket.request_timestamps[0]))
            return {
                "allowed": False,
                "reason": "rate_limit",
                "retry_after_seconds": round(retry_after, 1),
            }
        if bucket.tokens < tokens_needed:
            deficit = tokens_needed - bucket.tokens
            return {
                "allowed": False,
                "reason": "token_limit",
                "tokens_available": bucket.tokens,
                "retry_after_seconds": round(deficit / bucket.refill_rate, 1),
            }
        return {"allowed": True, "tokens_available": bucket.tokens}

    def consume(self, user_id: str, tokens_used: int, tier: str = "free") -> dict[str, Any]:
        """Check admission and account for a request in one method call."""
        check = self.check(user_id, tokens_used, tier)
        if not check["allowed"]:
            return check
        bucket = self.buckets[user_id]
        bucket.tokens -= tokens_used
        bucket.request_timestamps.append(self._clock())
        bucket.total_tokens_used += tokens_used
        return {"allowed": True, "tokens_available": bucket.tokens}

    def get_usage(self, user_id: str) -> dict[str, Any] | None:
        bucket = self.buckets.get(user_id)
        if bucket is None:
            return None
        return {
            "user_id": user_id,
            "tier": bucket.tier,
            "tokens_remaining": bucket.tokens,
            "capacity": bucket.capacity,
            "total_tokens_used": bucket.total_tokens_used,
            "utilization": round(bucket.total_tokens_used / bucket.capacity, 4),
        }


class CostTracker:
    """In-memory monthly call ledger with per-model totals and budget alerts."""

    ALERT_LEVELS = (("warning", 0.70), ("throttle", 0.85), ("stop", 0.95))

    def __init__(
        self,
        monthly_budget: float = 1000.0,
        clock: Callable[[], float] = time.time,
    ):
        if monthly_budget <= 0:
            raise ValueError("monthly_budget must be positive")
        self.logs: list[dict[str, Any]] = []
        self.monthly_budget = monthly_budget
        self.alerts: list[dict[str, Any]] = []
        self._clock = clock

    def _current_month_logs(self) -> list[dict[str, Any]]:
        now = datetime.fromtimestamp(self._clock(), tz=timezone.utc)
        return [
            entry
            for entry in self.logs
            if (stamp := datetime.fromtimestamp(entry["timestamp"], tz=timezone.utc)).year
            == now.year
            and stamp.month == now.month
        ]

    def log_call(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cached_input_tokens: int = 0,
        latency_ms: float = 0,
        user_id: str = "anonymous",
        cache_status: str = "miss",
    ) -> dict[str, Any]:
        if latency_ms < 0:
            raise ValueError("latency_ms must be non-negative")
        if cache_status not in {"hit", "miss"}:
            raise ValueError("cache_status must be 'hit' or 'miss'")
        cost = calculate_cost(model, input_tokens, output_tokens, cached_input_tokens)
        entry = {
            "timestamp": self._clock(),
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cached_input_tokens": cached_input_tokens,
            "latency_ms": latency_ms,
            "cost": 0.0 if cache_status == "hit" else cost["total_cost"],
            "user_id": user_id,
            "cache_status": cache_status,
        }
        self.logs.append(entry)
        self._check_budget()
        return entry

    def _check_budget(self) -> None:
        total = self.total_cost()
        now = datetime.fromtimestamp(self._clock(), tz=timezone.utc)
        period = (now.year, now.month)
        for level, threshold in self.ALERT_LEVELS:
            if (
                total / self.monthly_budget >= threshold
                and not any(
                    alert["level"] == level
                    and (alert["year"], alert["month"]) == period
                    for alert in self.alerts
                )
            ):
                self.alerts.append(
                    {
                        "level": level,
                        "year": now.year,
                        "month": now.month,
                        "message": (
                            f"Budget {threshold:.0%} consumed: "
                            f"${total:.2f}/${self.monthly_budget:.2f}"
                        ),
                        "timestamp": now.timestamp(),
                    }
                )

    def total_cost(self) -> float:
        return round(sum(entry["cost"] for entry in self._current_month_logs()), 8)

    def cost_by_model(self) -> dict[str, dict[str, int | float]]:
        by_model: dict[str, dict[str, int | float]] = {}
        for entry in self._current_month_logs():
            model = entry["model"]
            if model not in by_model:
                by_model[model] = {
                    "calls": 0,
                    "cost": 0.0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                }
            stats = by_model[model]
            stats["calls"] += 1
            stats["cost"] = round(stats["cost"] + entry["cost"], 8)
            stats["input_tokens"] += entry["input_tokens"]
            stats["output_tokens"] += entry["output_tokens"]
        return by_model

    def cache_savings(self) -> dict[str, int | float]:
        cache_hits = [
            entry
            for entry in self._current_month_logs()
            if entry["cache_status"] == "hit"
        ]
        saved = sum(
            calculate_cost(entry["model"], entry["input_tokens"], entry["output_tokens"])[
                "total_cost"
            ]
            for entry in cache_hits
        )
        return {"saved": round(saved, 8), "cache_hits": len(cache_hits)}

    def summary(self) -> dict[str, Any]:
        logs = self._current_month_logs()
        total = self.total_cost()
        calls = len(logs)
        hits = sum(entry["cache_status"] == "hit" for entry in logs)
        return {
            "total_calls": calls,
            "total_cost": total,
            "avg_cost_per_call": round(total / calls, 8) if calls else 0.0,
            "avg_latency_ms": (
                round(sum(entry["latency_ms"] for entry in logs) / calls, 1)
                if calls
                else 0.0
            ),
            "cache_hit_rate": round(hits / calls, 4) if calls else 0.0,
            "cost_by_model": self.cost_by_model(),
            "cache_savings": self.cache_savings(),
            "budget_remaining": round(self.monthly_budget - total, 8),
            "budget_utilization": round(total / self.monthly_budget, 4),
            "alerts": list(self.alerts),
        }


SIMPLE_KEYWORDS = (
    "what time", "hours", "address", "phone", "price", "return policy",
    "hello", "hi", "thanks", "yes", "no",
)
COMPLEX_KEYWORDS = (
    "analyze", "compare", "explain why", "write code", "debug", "architect",
    "design", "trade-off", "evaluate",
)
_ROUTING_TABLE = {
    "simple": {"free": "gpt-4.1-nano", "pro": "gpt-4o-mini", "enterprise": "gpt-4o-mini"},
    "medium": {"free": "gpt-4o-mini", "pro": "claude-sonnet-4", "enterprise": "claude-sonnet-4"},
    "complex": {"free": "gpt-4o-mini", "pro": "gpt-4o", "enterprise": "claude-opus-4"},
}


def classify_complexity(query: str) -> str:
    normalized = query.lower()
    if any(
        re.search(rf"(?<!\w){re.escape(word)}(?!\w)", normalized)
        for word in COMPLEX_KEYWORDS
    ):
        return "complex"
    if len(query.split()) <= 4 or any(
        re.search(rf"(?<!\w){re.escape(word)}(?!\w)", normalized)
        for word in SIMPLE_KEYWORDS
    ):
        return "simple"
    return "medium"


def route_model(query: str, tier: str = "pro") -> dict[str, str]:
    if tier not in {"free", "pro", "enterprise"}:
        raise ValueError(f"Unknown tier: {tier}")
    complexity = classify_complexity(query)
    return {
        "query": query,
        "complexity": complexity,
        "model": _ROUTING_TABLE[complexity][tier],
        "tier": tier,
    }
