from fastapi import FastAPI
from pydantic import BaseModel
from typing import Any, Dict
import uvicorn
import uuid
import time
import asyncio

app = FastAPI(title="Mock N8N Server")

class MockResponse(BaseModel):
    message_id: str
    status: str = "ok"
    reply: Dict[str, Any]
    latency_ms: int

@app.post("/webhook/bitrix24-chat")
async def mock_webhook(request: Dict[str, Any]):
    """Mock n8n webhook endpoint"""
    
    # Simulate processing time
    await asyncio.sleep(1)
    
    # Extract message content
    message_text = request.get("payload", {}).get("text", "")
    channel = request.get("channel", "text")
    
    # Generate mock response
    if channel == "text":
        reply_text = f"Это ответ на ваше сообщение: '{message_text}'. Я ИИ-ассистент и готов помочь!"
    else:
        reply_text = "Спасибо за голосовое сообщение! Я обработал его и готов ответить."
    
    response = MockResponse(
        message_id=str(uuid.uuid4()),
        reply={"text": reply_text},
        latency_ms=1000
    )
    
    return response.dict()

@app.get("/health")
async def health():
    return {"status": "ok", "service": "Mock N8N"}

if __name__ == "__main__":
    import asyncio
    uvicorn.run(app, host="0.0.0.0", port=8001)

