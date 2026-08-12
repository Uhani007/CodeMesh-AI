import httpx
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/ai", tags=["AI"])

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen2.5-coder:7b"


class ChatRequest(BaseModel):
    message: str


@router.post("/chat")
async def chat(request: ChatRequest):

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": request.message
            }
        ],
        "stream": False
    }

    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            OLLAMA_URL,
            json=payload
        )

    response.raise_for_status()

    data = response.json()

    return {
        "message": data["message"]["content"]
    }
