import httpx
import asyncio
from typing import Dict, Any, Optional
from config import settings
from models import MessageRequest, MessageResponse, ErrorInfo
import uuid
import time
import json
import logging

logger = logging.getLogger(__name__)

class N8NClientDebug:
    def __init__(self):
        self.webhook_url = settings.N8N_WEBHOOK_URL
        self.timeout = settings.N8N_TIMEOUT_SECONDS
        self.retry_attempts = settings.RETRY_ATTEMPTS
        
        logger.info(f"N8N Client initialized:")
        logger.info(f"  Webhook URL: {self.webhook_url}")
        logger.info(f"  Timeout: {self.timeout}s")
        logger.info(f"  Retry attempts: {self.retry_attempts}")
    
    async def send_message(self, request: MessageRequest) -> MessageResponse:
        """Send message to n8n webhook and return response"""
        start_time = time.time()
        
        logger.info(f"=== N8N CLIENT: SENDING MESSAGE ===")
        logger.info(f"Message ID: {request.message_id}")
        
        if not self.webhook_url:
            logger.error("N8N webhook URL not configured")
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
        logger.info(f"Payload for n8n: {json.dumps(payload, indent=2, ensure_ascii=False)}")
        
        # Try to send request with retries
        last_exception = None
        for attempt in range(self.retry_attempts):
            logger.info(f"=== ATTEMPT {attempt + 1}/{self.retry_attempts} ===")
            
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    logger.info(f"Sending POST to: {self.webhook_url}")
                    logger.info(f"Timeout: {self.timeout}s")
                    
                    response = await client.post(
                        self.webhook_url,
                        json=payload,
                        headers={
                            "Content-Type": "application/json",
                            "User-Agent": "Bitrix24-Widget/1.0"
                        }
                    )
                    
                    latency_ms = int((time.time() - start_time) * 1000)
                    
                    logger.info(f"=== N8N RESPONSE ===")
                    logger.info(f"Status code: {response.status_code}")
                    logger.info(f"Headers: {dict(response.headers)}")
                    logger.info(f"Latency: {latency_ms}ms")
                    
                    # Log raw response
                    raw_response = response.text
                    logger.info(f"Raw response: {raw_response}")
                    
                    if response.status_code == 200:
                        try:
                            response_data = response.json()
                            logger.info(f"Parsed JSON response: {json.dumps(response_data, indent=2, ensure_ascii=False)}")
                            
                            # Validate response structure
                            if not isinstance(response_data, dict):
                                logger.error(f"Response is not a dict: {type(response_data)}")
                                return MessageResponse(
                                    message_id=str(uuid.uuid4()),
                                    parent_message_id=request.message_id,
                                    status="error",
                                    error=ErrorInfo(
                                        code="INVALID_RESPONSE",
                                        message="N8N response is not a valid JSON object"
                                    ),
                                    latency_ms=latency_ms
                                )
                            
                            # Extract fields with logging
                            message_id = response_data.get("message_id", str(uuid.uuid4()))
                            status = response_data.get("status", "ok")
                            reply = response_data.get("reply")
                            error_data = response_data.get("error")
                            
                            logger.info(f"Extracted fields:")
                            logger.info(f"  message_id: {message_id}")
                            logger.info(f"  status: {status}")
                            logger.info(f"  reply: {reply} (type: {type(reply)})")
                            logger.info(f"  error: {error_data}")
                            
                            # Create response
                            result = MessageResponse(
                                message_id=message_id,
                                parent_message_id=request.message_id,
                                status=status,
                                reply=reply,
                                error=ErrorInfo(**error_data) if error_data else None,
                                latency_ms=latency_ms
                            )
                            
                            logger.info(f"=== SUCCESS ===")
                            logger.info(f"Final response: {result.dict()}")
                            return result
                            
                        except json.JSONDecodeError as e:
                            logger.error(f"JSON decode error: {e}")
                            logger.error(f"Raw response that failed to parse: {raw_response}")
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
                        except Exception as e:
                            logger.error(f"Error processing response: {e}")
                            return MessageResponse(
                                message_id=str(uuid.uuid4()),
                                parent_message_id=request.message_id,
                                status="error",
                                error=ErrorInfo(
                                    code="PROCESSING_ERROR",
                                    message=f"Error processing n8n response: {str(e)}"
                                ),
                                latency_ms=latency_ms
                            )
                    
                    elif response.status_code == 429:
                        retry_after = response.headers.get("Retry-After", "60")
                        logger.warning(f"Rate limited, retry after: {retry_after}s")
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
                        logger.error(f"Server error: {response.status_code}")
                        if attempt < self.retry_attempts - 1:
                            sleep_time = 2 ** attempt
                            logger.info(f"Retrying in {sleep_time}s...")
                            await asyncio.sleep(sleep_time)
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
                        logger.error(f"HTTP error: {response.status_code}")
                        logger.error(f"Response text: {response.text}")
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
            
            except httpx.TimeoutException as e:
                logger.error(f"Timeout exception: {e}")
                if attempt < self.retry_attempts - 1:
                    sleep_time = 2 ** attempt
                    logger.info(f"Retrying in {sleep_time}s...")
                    await asyncio.sleep(sleep_time)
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
            
            except httpx.ConnectError as e:
                logger.error(f"Connection error: {e}")
                last_exception = e
                if attempt < self.retry_attempts - 1:
                    sleep_time = 2 ** attempt
                    logger.info(f"Retrying in {sleep_time}s...")
                    await asyncio.sleep(sleep_time)
                    continue
            
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                logger.error(f"Error type: {type(e)}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
                last_exception = e
                if attempt < self.retry_attempts - 1:
                    sleep_time = 2 ** attempt
                    logger.info(f"Retrying in {sleep_time}s...")
                    await asyncio.sleep(sleep_time)
                    continue
        
        # If all retries failed
        logger.error(f"=== ALL RETRIES FAILED ===")
        logger.error(f"Last exception: {last_exception}")
        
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
n8n_client_debug = N8NClientDebug()
