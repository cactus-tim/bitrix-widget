from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
import uuid


class AudioPayload(BaseModel):
    mime: str = Field(..., description="MIME type of audio (e.g., audio/webm, audio/wav)")
    base64: str = Field(..., description="Base64 encoded audio data")


class MessagePayload(BaseModel):
    text: Optional[str] = Field(None, description="Text message content")
    audio: Optional[AudioPayload] = Field(None, description="Audio message content")


class Portal(BaseModel):
    portal_id: str = Field(..., description="Bitrix24 portal ID")
    user_id: str = Field(..., description="User ID in Bitrix24")
    deal_id: str = Field(..., description="Deal ID in Bitrix24")
    contact_id: Optional[str] = Field(None, description="Contact ID in Bitrix24")
    company_id: Optional[str] = Field(None, description="Company ID in Bitrix24")


class Client(BaseModel):
    locale: str = Field(default="ru-RU", description="Client locale")
    tz: str = Field(default="Europe/Moscow", description="Client timezone")
    user_agent: str = Field(..., description="Client user agent")


class Security(BaseModel):
    hmac_sha256: str = Field(..., description="HMAC-SHA256 signature")
    nonce: str = Field(..., description="Unique nonce (UUID v4)")


class MessageRequest(BaseModel):
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique message ID (UUID v4)")
    thread_id: str = Field(..., description="Thread ID (deal-<dealId>)")
    timestamp: str = Field(default_factory=datetime.utcnow().isoformat(), description="Message timestamp")
    portal: Portal = Field(..., description="Bitrix24 portal information")
    channel: Literal["text", "voice"] = Field(..., description="Message channel type")
    payload: MessagePayload = Field(..., description="Message payload")
    client: Client = Field(..., description="Client information")
    security: Security = Field(..., description="Security information")


class ErrorInfo(BaseModel):
    code: Optional[str] = Field(None, description="Error code")
    message: Optional[str] = Field(None, description="Error message")
    retry_after_sec: Optional[int] = Field(None, description="Retry after seconds")


class MessageResponse(BaseModel):
    message_id: str = Field(..., description="Response message ID (UUID v4)")
    parent_message_id: str = Field(..., description="Parent message ID from request")
    status: Literal["ok", "error", "partial"] = Field(..., description="Response status")
    reply: Optional[dict] = Field(None, description="Reply content")
    error: Optional[ErrorInfo] = Field(None, description="Error information")
    latency_ms: int = Field(..., description="Processing latency in milliseconds")


class ChatMessage(BaseModel):
    """Model for storing chat messages in database"""
    id: Optional[str] = Field(None, description="Database ID")
    message_id: str = Field(..., description="Unique message ID")
    thread_id: str = Field(..., description="Thread ID")
    deal_id: str = Field(..., description="Deal ID")
    user_id: str = Field(..., description="User ID")
    channel: str = Field(..., description="Message channel (text/voice)")
    encrypted_content: str = Field(..., description="Encrypted message content")
    status: str = Field(..., description="Message status")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    processed_at: Optional[datetime] = Field(None, description="Processing timestamp")
    latency_ms: Optional[int] = Field(None, description="Processing latency")

