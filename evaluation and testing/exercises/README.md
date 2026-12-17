# Evaluation and Testing Exercises

Run all commands from the repository root in PowerShell:

```powershell
.\ai-course\Scripts\python.exe "evaluation and testing\exercises\01_bertscore_simulation.py"
.\ai-course\Scripts\python.exe "evaluation and testing\exercises\02_pairwise_comparison.py"
.\ai-course\Scripts\python.exe "evaluation and testing\exercises\03_stratified_analysis.py"
.\ai-course\Scripts\python.exe "evaluation and testing\exercises\04_interrater_reliability.py"
.\ai-course\Scripts\python.exe "evaluation and testing\exercises\05_eval_cost_tracker.py"
```

1. **BERTScore simulation:** compare precision, recall, and F1 for two
   reference/hypothesis pairs. The embeddings are seeded random vectors, not
   pretrained semantic embeddings.
2. **Pairwise comparison:** compare baseline-v1 and baseline-v2 using ROUGE-L
   as a deterministic preference proxy; inspect wins and its Wilson interval.
3. **Stratified analysis:** inspect paired ROUGE-L differences by category and
   bootstrap intervals. Categories with one example are marked as insufficient
   for an interval.
4. **Inter-rater reliability:** compute pairwise Cohen's kappa for three
   deterministic simulated raters. These are not independent judges; use real
   human or model ratings to measure actual agreement.
5. **Cost tracking:** estimate judge-call costs from the test count, criteria,
   token assumptions, and configurable illustrative rates. Provide your
   provider's current rates to avoid treating the defaults as a quote.

These are small, offline teaching examples. They do not prove the quality of
any hosted model or replace a larger, calibrated evaluation dataset.
