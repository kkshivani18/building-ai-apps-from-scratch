"""Compare oldest-first and LRU semantic-cache eviction on a fixed workload."""

from exercise_utils import SemanticCache


def run_workload(eviction_policy):
    now = [0.0]
    cache = SemanticCache(
        similarity_threshold=0.99,
        max_size=2,
        ttl_seconds=1000,
        eviction_policy=eviction_policy,
        clock=lambda: now[0],
    )
    hits = 0
    cache.put("alpha query", "A")
    now[0] += 1
    cache.put("beta query", "B")
    now[0] += 1
    hits += cache.get("alpha query") is not None
    now[0] += 1
    cache.put("gamma query", "C")
    now[0] += 1
    hits += cache.get("alpha query") is not None
    return hits, cache.stats()


def main():
    oldest_hits, oldest_stats = run_workload("oldest")
    lru_hits, lru_stats = run_workload("lru")
    assert lru_hits > oldest_hits
    print(f"Oldest-first: {oldest_hits} hits; {oldest_stats}")
    print(f"LRU:          {lru_hits} hits; {lru_stats}")
    print("LRU retains the recently accessed entry for this workload.")


if __name__ == "__main__":
    main()
