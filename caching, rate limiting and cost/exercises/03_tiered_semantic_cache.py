"""Serve high-confidence semantic hits directly and label weaker matches."""

from exercise_utils import SemanticCache


class TieredSemanticCache:
    def __init__(self, high_threshold=0.98, medium_threshold=0.90):
        if not 0 <= medium_threshold <= high_threshold <= 1:
            raise ValueError("Require 0 <= medium_threshold <= high_threshold <= 1")
        self.cache = SemanticCache(similarity_threshold=medium_threshold)
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold
        self.hit_counts = {"high": 0, "medium": 0}
        self.satisfaction = {"high": [], "medium": []}

    def put(self, query, response):
        self.cache.put(query, response)

    def get(self, query):
        match = self.cache.find_best_match(query)
        if match is None or match[1] < self.medium_threshold:
            self.cache.misses += 1
            return None
        entry, similarity = match
        tier = "high" if similarity >= self.high_threshold else "medium"
        self.cache.record_hit(entry)
        self.hit_counts[tier] += 1
        response = entry.response
        if tier == "medium":
            response = f"Based on a similar previous question: {response}"
        return {
            "response": response,
            "similarity": round(similarity, 4),
            "tier": tier,
            "original_query": entry.query,
        }

    def record_satisfaction(self, tier, satisfied):
        if tier not in self.satisfaction:
            raise ValueError("tier must be 'high' or 'medium'")
        self.satisfaction[tier].append(bool(satisfied))

    def stats(self):
        return {
            "hit_counts": dict(self.hit_counts),
            "satisfaction_rate": {
                tier: (
                    round(sum(results) / len(results), 4) if results else None
                )
                for tier, results in self.satisfaction.items()
            },
        }


def main():
    cache = TieredSemanticCache()
    cache.put("How do I return an item?", "Returns are accepted within 30 days.")
    results = [
        cache.get("How do I return an item?"),
        cache.get("How do I return an item please?"),
        cache.get("When is the store open?"),
    ]
    synthetic_satisfaction = [True, False]
    satisfaction_index = 0
    for result in results:
        if result:
            cache.record_satisfaction(
                result["tier"],
                synthetic_satisfaction[satisfaction_index],
            )
            satisfaction_index += 1
        print(result or "MISS")
    print("Tier metrics:", cache.stats())
    print("Satisfaction values are synthetic; the lexical toy embedder is not a confidence model.")


if __name__ == "__main__":
    main()
