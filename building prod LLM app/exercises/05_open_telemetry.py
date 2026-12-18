import time


class Trace:
    def __init__(self):
        self.spans = []
        self.started = time.perf_counter()

    def span(self, name, action):
        started = time.perf_counter()
        result = action()
        elapsed_ms = (time.perf_counter() - started) * 1000
        self.spans.append({"name": name, "duration_ms": round(elapsed_ms, 3)})
        return result

    def print(self):
        total_ms = (time.perf_counter() - self.started) * 1000
        print("Trace: production-request")
        for span in self.spans:
            print(f"  {span['name']}: {span['duration_ms']} ms")
        print(f"  total: {total_ms:.3f} ms")


def sleep_like(duration):
    time.sleep(duration)
    return True


def main():
    trace = Trace()
    trace.span("guardrail.input", lambda: sleep_like(0.002))
    trace.span("cache.lookup", lambda: sleep_like(0.004))
    trace.span("prompt.render", lambda: sleep_like(0.001))
    trace.span("llm.call", lambda: sleep_like(0.015))
    trace.span("guardrail.output", lambda: sleep_like(0.003))
    trace.span("cost.calculate", lambda: sleep_like(0.001))
    trace.print()


if __name__ == "__main__":
    main()
