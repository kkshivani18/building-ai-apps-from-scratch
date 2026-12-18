import json
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

BUILD_DIR = Path(__file__).resolve().parent.parent / "build it"
sys.path.insert(0, str(BUILD_DIR))

from llm_caller_with_retry_and_streaming import stream_response
from request_pipeline import ProductionLLMService


app = FastAPI(title="Production LLM Service")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8000"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)
service = ProductionLLMService()


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    user_id: str = Field(min_length=1, max_length=128)
    template: str = "general_chat"
    variables: dict | None = None


@app.post("/v1/chat")
async def chat(request: ChatRequest):
    return await service.handle_request(
        request.user_id,
        request.query,
        request.template,
        variables=request.variables,
    )


@app.post("/v1/chat/stream")
async def chat_stream(request: ChatRequest):
    result = await service.handle_request(
        request.user_id,
        request.query,
        request.template,
        variables=request.variables,
    )

    async def generate():
        if result.get("blocked"):
            yield f"data: {json.dumps({'error': result['reason']})}\n\n"
        else:
            async for token in stream_response(result["response"]):
                yield f"data: {json.dumps({'token': token})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@app.get("/health")
async def health():
    return service.health_check()


@app.get("/v1/costs")
async def costs():
    return service.cost_tracker.summary()


@app.get("/v1/cache/stats")
async def cache_stats():
    return service.cache.stats()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
