# Use It: Production API

The build modules provide the reusable service. This folder adds the local
FastAPI deployment surface and demonstrates SSE streaming.

Install the optional server dependencies from the module directory:

```powershell
.\..\..\..\ai-course\Scripts\python.exe -m pip install -r requirements.txt
```

Run the API from the repository root:

```powershell
.\ai-course\Scripts\python.exe "building prod LLM app\use it\production_api.py"
```

Open `http://localhost:8000/docs` for interactive documentation.

Example requests:

```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/v1/chat" `
  -ContentType "application/json" `
  -Body '{"query":"How does RAG work?","user_id":"demo","template":"rag_answer"}'

Invoke-RestMethod -Uri "http://localhost:8000/health"
Invoke-RestMethod -Uri "http://localhost:8000/v1/costs"
Invoke-RestMethod -Uri "http://localhost:8000/v1/cache/stats"
```

The streamed endpoint is `POST /v1/chat/stream`. It returns Server-Sent Events
with one JSON token event per message and a final `[DONE]` event.
