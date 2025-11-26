from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime

class CreateConversationRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="Optional user identifier")
    initial_message: Optional[str] = Field(None, description="Optional initial system or user message")

class ConversationResponse(BaseModel):
    conversation_id: str
    status: str
    created_at: datetime
    title: Optional[str] = None

class SendMessageRequest(BaseModel):
    content: str
    role: Literal["user"] = "user"

class MessageResponse(BaseModel):
    message_id: str
    status: Literal["queued", "processing"]

class Message(BaseModel):
    role: str
    content: str
    timestamp: datetime

class ConversationHistoryResponse(BaseModel):
    conversation_id: str
    messages: List[Message]
