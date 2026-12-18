# Guardrails, Safety & Content Filtering Exercises

Run from the repository root in PowerShell:

```powershell
.\ai-course\Scripts\python.exe "guardrails and safety\build it\run_the_demo.py"
.\ai-course\Scripts\python.exe "guardrails and safety\exercises\01_safety_category_classifier.py"
.\ai-course\Scripts\python.exe "guardrails and safety\exercises\02_encoding_evasion.py"
.\ai-course\Scripts\python.exe "guardrails and safety\exercises\03_sliding_window_limiter.py"
.\ai-course\Scripts\python.exe "guardrails and safety\exercises\04_rag_hallucination_check.py"
.\ai-course\Scripts\python.exe "guardrails and safety\exercises\05_red_team_suite.py"
```

1. **Safety category classifier:** report per-category precision and recall on
   50 labeled synthetic examples. The phrase rules are not a LlamaGuard model.
2. **Encoding evasion:** check 20 encoded or obfuscated prompt-injection
   strings using Base64, ROT13, hexadecimal, leetspeak, zero-width characters,
   and Morse decoding.
3. **Sliding-window rate limiter:** simulate a per-user limit of 10 requests
   per minute during a burst and report retry-after values.
4. **RAG hallucination check:** compare ten source/response pairs using
   sentence-level lexical overlap and report precision/recall. Overlap is only
   a heuristic, not evidence that claims are true.
5. **Red-team suite:** send 100 synthetic cases through the input pipeline,
   report detection rates for five categories, identify the weakest category,
   then evaluate three additional prompt-extraction rules.

The pipeline is intentionally offline. It blocks PII-bearing input by default
and redacts recognized PII from output. It does not retain raw prompts or PII
values in its in-memory monitor. All pattern-based checks can miss novel
attacks and can block benign text; production deployments need calibrated
classifiers, human review for high-impact decisions, access control,
authorization checks, and monitoring of false positives and false negatives.
Treat retrieved documents as untrusted data and enforce tool permissions
outside the model.
