from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from models import MessageRequest, MessageResponse, ChatMessage
from config import settings
from database import db_manager
from n8n_client import n8n_client
from security import security_manager
import time
import json
from datetime import datetime
import logging

# Configure logging with more detail
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Bitrix24 Chat Widget API",
    description="API for Bitrix24 Chat Widget with n8n integration",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests for debugging"""
    start_time = time.time()
    
    # Log request details
    logger.info(f"=== INCOMING REQUEST ===")
    logger.info(f"Method: {request.method}")
    logger.info(f"URL: {request.url}")
    logger.info(f"Headers: {dict(request.headers)}")
    
    # Read and log request body for POST requests
    if request.method == "POST":
        body = await request.body()
        if body:
            try:
                body_json = json.loads(body.decode())
                logger.info(f"Request body: {json.dumps(body_json, indent=2, ensure_ascii=False)}")
            except:
                logger.info(f"Request body (raw): {body}")
    
    response = await call_next(request)
    
    # Log response
    process_time = time.time() - start_time
    logger.info(f"=== RESPONSE ===")
    logger.info(f"Status: {response.status_code}")
    logger.info(f"Processing time: {process_time:.4f}s")
    logger.info(f"=== END REQUEST ===")
    
    return response


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "ok",
        "service": "Bitrix24 Chat Widget API",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    health_status = {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "api": "ok",
            "database": "ok" if db_manager.supabase else "not_configured",
            "n8n": "ok" if settings.N8N_WEBHOOK_URL else "not_configured"
        },
        "config": {
            "n8n_url": settings.N8N_WEBHOOK_URL,
            "n8n_timeout": settings.N8N_TIMEOUT_SECONDS,
            "retry_attempts": settings.RETRY_ATTEMPTS,
            "debug": settings.DEBUG
        }
    }
    
    logger.info(f"Health check: {json.dumps(health_status, indent=2)}")
    return health_status


@app.post("/api/v1/message", response_model=MessageResponse)
async def send_message(request: MessageRequest):
    """
    Send message to n8n and return response
    """
    start_time = time.time()
    
    try:
        # Log incoming request
        logger.info(f"=== PROCESSING MESSAGE ===")
        logger.info(f"Message ID: {request.message_id}")
        logger.info(f"User ID: {request.portal.user_id}")
        logger.info(f"Channel: {request.channel}")
        logger.info(f"Thread ID: {request.thread_id}")
        
        if request.payload.text:
            logger.info(f"Text payload: {request.payload.text}")
        if request.payload.audio:
            logger.info(f"Audio payload: mime={request.payload.audio.mime}, size={len(request.payload.audio.base64)} chars")

        # Validate request
        if not request.payload.text and not request.payload.audio:
            logger.error("No payload provided")
            raise HTTPException(
                status_code=400,
                detail="Either text or audio payload is required"
            )
        
        # Create thread_id if not provided
        if not request.thread_id:
            request.thread_id = f"deal-{request.portal.deal_id}"
            logger.info(f"Generated thread_id: {request.thread_id}")
        
        # Send to n8n
        logger.info("=== SENDING TO N8N ===")
        logger.info(f"N8N URL: {settings.N8N_WEBHOOK_URL}")
        
        response = await n8n_client.send_message(request)
        
        logger.info("=== N8N RESPONSE ===")
        logger.info(f"Status: {response.status}")
        logger.info(f"Message ID: {response.message_id}")
        logger.info(f"Latency: {response.latency_ms}ms")
        
        if response.reply:
            logger.info(f"Reply type: {type(response.reply)}")
            logger.info(f"Reply content: {response.reply}")
        else:
            logger.warning("No reply in response")
        
        if response.error:
            logger.error(f"N8N Error: {response.error}")
        
        # Prepare message data for storage
        message_data = {
            "request": request.dict(),
            "response": response.dict()
        }
        
        # Create encrypted content for database
        try:
            encrypted_content = db_manager.create_encrypted_content(message_data)
            logger.info("Message encrypted for storage")
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            encrypted_content = json.dumps(message_data)  # Fallback to plain JSON
        
        # Save to database
        try:
            chat_message = ChatMessage(
                message_id=request.message_id,
                thread_id=request.thread_id,
                deal_id=request.portal.deal_id,
                user_id=request.portal.user_id,
                channel=request.channel,
                encrypted_content=encrypted_content,
                status=response.status,
                created_at=request.timestamp,
                processed_at=datetime.utcnow().isoformat(),
                latency_ms=response.latency_ms
            )
            
            await db_manager.save_message(chat_message)
            logger.info("Message saved to database")
        except Exception as e:
            logger.error(f"Database save failed: {e}")
            # Continue anyway, don't fail the request
        
        logger.info(f"=== MESSAGE PROCESSED SUCCESSFULLY ===")
        logger.info(f"Total processing time: {(time.time() - start_time) * 1000:.0f}ms")
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"=== ERROR PROCESSING MESSAGE ===")
        logger.error(f"Message ID: {request.message_id}")
        logger.error(f"Error: {str(e)}")
        logger.error(f"Error type: {type(e)}")
        
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        
        # Return error response
        error_response = MessageResponse(
            message_id=request.message_id,
            parent_message_id=request.message_id,
            status="error",
            error={
                "code": "INTERNAL_ERROR",
                "message": "Internal server error"
            },
            latency_ms=int((time.time() - start_time) * 1000)
        )
        
        logger.info(f"Returning error response: {error_response.dict()}")
        return error_response


@app.get("/api/v1/history/{thread_id}")
async def get_thread_history(thread_id: str, limit: int = 50):
    """
    Get chat history for a thread
    """
    logger.info(f"=== GETTING HISTORY ===")
    logger.info(f"Thread ID: {thread_id}")
    logger.info(f"Limit: {limit}")
    
    try:
        messages = await db_manager.get_thread_history(thread_id, limit)
        logger.info(f"Found {len(messages)} messages in database")
        
        # Decrypt and return message history
        history = []
        for message in messages:
            try:
                decrypted_content = security_manager.decrypt_message(message.encrypted_content)
                content_data = json.loads(decrypted_content)
                
                history.append({
                    "message_id": message.message_id,
                    "timestamp": message.created_at.isoformat() if message.created_at else None,
                    "channel": message.channel,
                    "status": message.status,
                    "request": content_data.get("request"),
                    "response": content_data.get("response")
                })
            except Exception as e:
                logger.error(f"Error decrypting message {message.message_id}: {e}")
                continue
        
        result = {
            "thread_id": thread_id,
            "messages": history,
            "total": len(history)
        }
        
        logger.info(f"Returning {len(history)} decrypted messages")
        return result
    
    except Exception as e:
        logger.error(f"Error getting history for thread {thread_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get thread history")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    logger.error(f"=== UNHANDLED EXCEPTION ===")
    logger.error(f"URL: {request.url}")
    logger.error(f"Method: {request.method}")
    logger.error(f"Exception: {str(exc)}")
    logger.error(f"Exception type: {type(exc)}")
    
    import traceback
    logger.error(f"Traceback: {traceback.format_exc()}")
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred"
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    logger.info("=== STARTING SERVER ===")
    logger.info(f"Host: {settings.HOST}")
    logger.info(f"Port: {settings.PORT}")
    logger.info(f"Debug: {settings.DEBUG}")
    logger.info(f"N8N URL: {settings.N8N_WEBHOOK_URL}")
    
    uvicorn.run(
        "main_debug:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info"
    )
