import time
from dataclasses import dataclass


@dataclass
class PromptVersion:
    version: str
    text: str
    timestamp: float
    errors: int = 0
    requests: int = 0


class PromptRegistry:
    def __init__(self):
        self.versions = {}
        self.active = None

    def publish(self, version, text):
        record = PromptVersion(version, text, time.time())
        self.versions[version] = record
        self.active = version

    def record(self, error=False):
        record = self.versions[self.active]
        record.requests += 1
        record.errors += int(error)

    def error_rate(self, version):
        record = self.versions[version]
        return record.errors / max(record.requests, 1)

    def check_rollback(self):
        if len(self.versions) < 2:
            return None
        ordered = sorted(self.versions.values(), key=lambda item: item.timestamp)
        previous = ordered[-2]
        active = self.versions[self.active]
        if active.requests >= 100:
            if active.errors / active.requests > 2 * (previous.errors / max(previous.requests, 1)):
                self.active = previous.version
                return previous.version
        return None


def main():
    registry = PromptRegistry()
    registry.publish("v1", "Answer accurately and concisely.")
    for _ in range(100):
        registry.record(error=False)

    registry.publish("v2", "Answer with extra detail.")
    for _ in range(100):
        registry.record(error=True)

    rolled_back = registry.check_rollback()
    print("Active before check:", "v2")
    print("Rollback target:", rolled_back)
    print("Active after check:", registry.active)
    print("Error rates:", {
        version: round(registry.error_rate(version), 3)
        for version in registry.versions
    })


if __name__ == "__main__":
    main()
