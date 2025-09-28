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

# Configure logging
logging.basicConfig(level=logging.INFO)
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
    
    # Log request
    logger.info(f"Request: {request.method} {request.url}")
    
    response = await call_next(request)
    
    # Log response
    process_time = time.time() - start_time
    logger.info(f"Response: {response.status_code} in {process_time:.4f}s")
    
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
        }
    }
    
    return health_status


@app.post("/api/v1/message", response_model=MessageResponse)
async def send_message(request: MessageRequest):
    """
    Send message to n8n and return response
    """
    start_time = time.time()
    
    try:
        # Log incoming request
        logger.info(f"Received message: {request.message_id} from user {request.portal.user_id}")

        # request.timestamp = request.timestamp.isoformat()
        
        # Validate request
        if not request.payload.text and not request.payload.audio:
            raise HTTPException(
                status_code=400,
                detail="Either text or audio payload is required"
            )
        
        # Create thread_id if not provided
        if not request.thread_id:
            request.thread_id = f"deal-{request.portal.deal_id}"
        
        # Send to n8n
        response = await n8n_client.send_message(request)
        
        # Prepare message data for storage
        message_data = {
            "request": request.dict(),
            "response": response.dict()
        }
        
        # Create encrypted content for database
        encrypted_content = db_manager.create_encrypted_content(message_data)
        
        # Save to database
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
        
        logger.info(f"Processed message: {request.message_id} with status {response.status}")
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing message {request.message_id}: {str(e)}")
        
        # Return error response
        return MessageResponse(
            message_id=request.message_id,
            parent_message_id=request.message_id,
            status="error",
            error={
                "code": "INTERNAL_ERROR",
                "message": "Internal server error"
            },
            latency_ms=int((time.time() - start_time) * 1000)
        )


@app.get("/api/v1/history/{thread_id}")
async def get_thread_history(thread_id: str, limit: int = 50):
    """
    Get chat history for a thread
    """
    try:
        messages = await db_manager.get_thread_history(thread_id, limit)
        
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
        
        return {
            "thread_id": thread_id,
            "messages": history,
            "total": len(history)
        }
    
    except Exception as e:
        logger.error(f"Error getting history for thread {thread_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get thread history")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )

