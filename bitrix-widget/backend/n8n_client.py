import httpx
import asyncio
from typing import Dict, Any, Optional
from config import settings
from models import MessageRequest, MessageResponse, ErrorInfo
import uuid
import time


class N8NClient:
    def __init__(self):
        self.webhook_url = settings.N8N_WEBHOOK_URL
        self.timeout = settings.N8N_TIMEOUT_SECONDS
        self.retry_attempts = settings.RETRY_ATTEMPTS
    
    async def send_message(self, request: MessageRequest) -> MessageResponse:
        """Send message to n8n webhook and return response"""
        start_time = time.time()
        
        if not self.webhook_url:
            return MessageResponse(
                message_id=str(uuid.uuid4()),
                parent_message_id=request.message_id,
                status="error",
                error=ErrorInfo(
                    code="CONFIG_ERROR",
                    message="N8N webhook URL not configured"
                ),
                latency_ms=int((time.time() - start_time) * 1000)
            )
        
        # Prepare payload for n8n
        payload = request.dict()
        
        # Try to send request with retries
        last_exception = None
        for attempt in range(self.retry_attempts):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.post(
                        self.webhook_url,
                        json=payload,
                        headers={
                            "Content-Type": "application/json",
                            "User-Agent": "Bitrix24-Widget/1.0"
                        }
                    )
                    
                    latency_ms = int((time.time() - start_time) * 1000)
                    
                    if response.status_code == 200:
                        try:
                            response_data = response.json()[0]
                            return MessageResponse(
                                message_id=response_data.get("message_id", str(uuid.uuid4())),
                                parent_message_id=request.message_id,
                                status=response_data.get("status", "ok"),
                                reply=response_data.get("reply"),
                                error=ErrorInfo(**response_data["error"]) if response_data.get("error") else None,
                                latency_ms=latency_ms
                            )
                        except Exception as e:
                            return MessageResponse(
                                message_id=str(uuid.uuid4()),
                                parent_message_id=request.message_id,
                                status="error",
                                error=ErrorInfo(
                                    code="PARSE_ERROR",
                                    message=f"Failed to parse n8n response: {str(e)}"
                                ),
                                latency_ms=latency_ms
                            )
                    
                    elif response.status_code == 429:
                        retry_after = response.headers.get("Retry-After", "60")
                        return MessageResponse(
                            message_id=str(uuid.uuid4()),
                            parent_message_id=request.message_id,
                            status="error",
                            error=ErrorInfo(
                                code="RATE_LIMIT",
                                message="Too many requests, please try again later",
                                retry_after_sec=int(retry_after)
                            ),
                            latency_ms=latency_ms
                        )
                    
                    elif response.status_code >= 500:
                        if attempt < self.retry_attempts - 1:
                            await asyncio.sleep(2 ** attempt)  # Exponential backoff
                            continue
                        
                        return MessageResponse(
                            message_id=str(uuid.uuid4()),
                            parent_message_id=request.message_id,
                            status="error",
                            error=ErrorInfo(
                                code="SERVER_ERROR",
                                message="Server error, please try again"
                            ),
                            latency_ms=latency_ms
                        )
                    
                    else:
                        return MessageResponse(
                            message_id=str(uuid.uuid4()),
                            parent_message_id=request.message_id,
                            status="error",
                            error=ErrorInfo(
                                code="HTTP_ERROR",
                                message=f"HTTP {response.status_code}: {response.text}"
                            ),
                            latency_ms=latency_ms
                        )
            
            except httpx.TimeoutException:
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
                
                return MessageResponse(
                    message_id=str(uuid.uuid4()),
                    parent_message_id=request.message_id,
                    status="error",
                    error=ErrorInfo(
                        code="TIMEOUT",
                        message="Request timeout, please try again"
                    ),
                    latency_ms=int((time.time() - start_time) * 1000)
                )
            
            except Exception as e:
                last_exception = e
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
        
        # If all retries failed
        return MessageResponse(
            message_id=str(uuid.uuid4()),
            parent_message_id=request.message_id,
            status="error",
            error=ErrorInfo(
                code="NETWORK_ERROR",
                message=f"Network error: {str(last_exception)}"
            ),
            latency_ms=int((time.time() - start_time) * 1000)
        )


# Global n8n client instance
n8n_client = N8NClient()

