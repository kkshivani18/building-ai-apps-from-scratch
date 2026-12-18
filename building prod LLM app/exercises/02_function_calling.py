import sys
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent.parent / "build it"
sys.path.insert(0, str(MODULE_DIR))

TOOLS = {
    "weather": {"keywords": ("weather", "temperature", "forecast")},
    "calculator": {"keywords": ("calculate", "add", "subtract", "multiply", "divide")},
    "search": {"keywords": ("search", "find", "look up")},
}


def execute_tool(name, query):
    if name == "weather":
        return "Weather tool result: 22 C and clear."
    if name == "calculator":
        return "Calculator tool result: 42."
    return f"Search tool result: local documents found for '{query}'."


def detect_tools(query):
    lowered = query.lower()
    return [
        name
        for name, metadata in TOOLS.items()
        if any(keyword in lowered for keyword in metadata["keywords"])
    ]


def run(query):
    tools_used = detect_tools(query)
    tool_results = {name: execute_tool(name, query) for name in tools_used}
    return {
        "query": query,
        "tools_used": tools_used,
        "tool_results": tool_results,
        "response": "Used external context" if tool_results else "Answered directly",
    }


def main():
    queries = [
        "What is the weather in Seattle?",
        "Calculate 21 multiplied by 2",
        "Search for the latest refund policy",
        "Explain why caching helps.",
    ]
    for query in queries:
        print(run(query))


if __name__ == "__main__":
    main()
