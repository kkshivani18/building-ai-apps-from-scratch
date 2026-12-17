# Use It: RAG with OpenAI

Run commands from the repository root in PowerShell. The local mode uses the
Build It TF-IDF pipeline and makes no network calls:

```powershell
.\ai-course\Scripts\python.exe "rag generation\use it\rag_with_openai.py"
```

It prints retrieved chunks with similarity scores, the augmented prompt, and a
simulated answer. Try another question with `--question`.

The optional OpenAI mode swaps in OpenAI embeddings and generation while
keeping the same chunking, cosine retrieval, and prompt-construction steps.
Install the optional client and set your API key in the current PowerShell
session (do not put the key in source control):

```powershell
.\ai-course\Scripts\python.exe -m pip install openai
$env:OPENAI_API_KEY = "<your-api-key>"
.\ai-course\Scripts\python.exe "rag generation\use it\rag_with_openai.py" --openai
```

The OpenAI mode uses `text-embedding-3-small` and `gpt-4o-mini`, so it makes
billable API calls.
