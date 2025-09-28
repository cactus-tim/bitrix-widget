from supabase import create_client, Client
from config import settings
from models import ChatMessage
from security import security_manager
from typing import List, Optional
import json
from datetime import datetime


class DatabaseManager:
    def __init__(self):
        if settings.SUPABASE_URL and settings.SUPABASE_KEY:
            self.supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
        else:
            self.supabase = None
            print("Warning: Supabase credentials not provided. Database operations will be disabled.")
    
    async def save_message(self, message: ChatMessage) -> bool:
        """Save chat message to database"""
        if not self.supabase:
            print("Database not configured, skipping message save")
            return False
        
        try:
            data = {
                "message_id": message.message_id,
                "thread_id": message.thread_id,
                "deal_id": message.deal_id,
                "user_id": message.user_id,
                "channel": message.channel,
                "encrypted_content": message.encrypted_content,
                "status": message.status,
                "created_at": message.created_at.isoformat() if message.created_at else datetime.utcnow().isoformat(),
                "processed_at": message.processed_at.isoformat() if message.processed_at else None,
                "latency_ms": message.latency_ms
            }
            
            result = self.supabase.table("chat_messages").insert(data).execute()
            return True
        except Exception as e:
            print(f"Error saving message to database: {e}")
            return False
    
    async def get_thread_history(self, thread_id: str, limit: int = 50) -> List[ChatMessage]:
        """Get chat history for a thread"""
        if not self.supabase:
            return []
        
        try:
            result = self.supabase.table("chat_messages")\
                .select("*")\
                .eq("thread_id", thread_id)\
                .order("created_at", desc=False)\
                .limit(limit)\
                .execute()
            
            messages = []
            for row in result.data:
                # Decrypt message content
                try:
                    decrypted_content = security_manager.decrypt_message(row["encrypted_content"])
                    content_data = json.loads(decrypted_content)
                except Exception as e:
                    print(f"Error decrypting message {row['message_id']}: {e}")
                    continue
                
                message = ChatMessage(
                    id=row.get("id"),
                    message_id=row["message_id"],
                    thread_id=row["thread_id"],
                    deal_id=row["deal_id"],
                    user_id=row["user_id"],
                    channel=row["channel"],
                    encrypted_content=row["encrypted_content"],
                    status=row["status"],
                    created_at=datetime.fromisoformat(row["created_at"].replace("Z", "+00:00")) if row.get("created_at") else None,
                    processed_at=datetime.fromisoformat(row["processed_at"].replace("Z", "+00:00")) if row.get("processed_at") else None,
                    latency_ms=row.get("latency_ms")
                )
                messages.append(message)
            
            return messages
        except Exception as e:
            print(f"Error getting thread history: {e}")
            return []
    
    def create_encrypted_content(self, message_data: dict) -> str:
        """Create encrypted content for storage"""
        content_json = json.dumps(message_data, ensure_ascii=False)
        return security_manager.encrypt_message(content_json)


# Global database manager instance
db_manager = DatabaseManager()

