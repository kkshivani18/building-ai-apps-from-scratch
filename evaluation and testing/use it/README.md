# Use It: Promptfoo

The Promptfoo config compares two prompt versions against simple factual
checks. It calls OpenAI and therefore requires an API key and incurs API
charges.

From the repository root in PowerShell:

```powershell
npm install -g promptfoo
$env:OPENAI_API_KEY = "<your-api-key>"
Push-Location "evaluation and testing\use it"
promptfoo eval
promptfoo view
Pop-Location
```

In the Promptfoo results, compare pass rates for the two prompts. The
`contains` assertions are deterministic checks; they do not measure semantic
quality. For a no-API local demo, run:

```powershell
.\ai-course\Scripts\python.exe "evaluation and testing\build it\run_the_demo.py"
```

That demo uses the repository's simulated model and judge; its scores are for
learning the evaluation workflow, not evidence about a real model.
