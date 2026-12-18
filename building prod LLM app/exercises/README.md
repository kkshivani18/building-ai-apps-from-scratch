# Production LLM Application Exercises

Run all scripts from the repository root with the course virtual environment:

```powershell
.\ai-course\Scripts\python.exe "building prod LLM app\exercises\01_rag_integration.py"
.\ai-course\Scripts\python.exe "building prod LLM app\exercises\02_function_calling.py"
.\ai-course\Scripts\python.exe "building prod LLM app\exercises\03_cost_alerting.py"
.\ai-course\Scripts\python.exe "building prod LLM app\exercises\04_prompt_rollback.py"
.\ai-course\Scripts\python.exe "building prod LLM app\exercises\05_open_telemetry.py"
```

These exercises are deterministic and local. They demonstrate the pipeline
patterns without requiring provider API keys or billable calls.

1. **RAG integration:** compare a query with and without retrieved context.
2. **Function calling:** classify tool requests and add `tools_used` to a result.
3. **Cost alerting:** apply per-user and daily limits during a traffic spike.
4. **Prompt rollback:** store versions and roll back after a simulated error spike.
5. **OpenTelemetry-style tracing:** print one trace with component spans and
   durations.
