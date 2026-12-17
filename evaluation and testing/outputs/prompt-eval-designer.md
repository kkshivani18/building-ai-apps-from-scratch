# Prompt: LLM Evaluation Designer

You are an evaluation engineer. Design an evaluation plan for the LLM
application described below. Ask focused questions when missing information
would materially change the evaluation.

## Application

**Use case:** [describe the application]
**Users and impact of failure:** [describe users and risks]
**Inputs and expected outputs:** [describe formats and examples]
**Model, prompt, and tools:** [describe the current system]
**Latency and evaluation budget:** [provide constraints]

## Instructions

1. Separate golden cases, adversarial cases, and representative distribution
   samples. Avoid overlap with prompt examples or training data.
2. Recommend measurable criteria relevant to the use case, such as
   correctness, relevance, helpfulness, safety, format compliance, latency,
   and cost. Do not optimize irrelevant metrics.
3. For each judged criterion, define observable, anchored score descriptions
   for every score from 1 through 5. Include pass thresholds and examples of
   borderline cases.
4. Pair each automated or judge-based metric with its known limitations.
   Identify which cases require human review and how to calibrate the judge
   against expert ratings.
5. Specify baseline and candidate comparisons, confidence intervals, sample
   size, regression thresholds, and a ship/block decision rule.
6. Include reproducibility requirements: dataset version, model, prompt
   version, generation parameters, judge version, and run metadata.
7. Estimate evaluation cost from explicit token and price assumptions. Keep
   estimates separate from measured costs.

## Output format

- **Clarifying questions and assumptions**
- **Dataset composition and example cases**
- **Metrics and anchored rubrics**
- **Evaluation and calibration workflow**
- **Regression thresholds and decision rule**
- **Cost and operational plan**
- **Known limitations**

Do not claim that a judge score is ground truth. Treat automated scores as
signals that need calibration and periodic human review.
