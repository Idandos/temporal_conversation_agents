import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, status
from api.modules.models import (
    CreateConversationRequest,
    ConversationResponse,
    SendMessageRequest,
    MessageResponse,
    ConversationHistoryResponse,
    Message
)
from api.modules.temporal_client import get_temporal_client

router = APIRouter()

@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def start_conversation(request: CreateConversationRequest):
    conversation_id = str(uuid.uuid4())
    client = await get_temporal_client()
    
    # Start the workflow
    try:
        await client.start_workflow(
            "ConversationWorkflow",
            id=conversation_id,
            task_queue="conversation-task-queue",
            args=[request.user_id or "anonymous", request.initial_message or "Hello"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start workflow: {str(e)}")

    return ConversationResponse(
        conversation_id=conversation_id,
        status="active",
        created_at=datetime.now()
    )

@router.post("/conversations/{conversation_id}/messages", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
async def send_message(conversation_id: str, request: SendMessageRequest):
    client = await get_temporal_client()
    handle = client.get_workflow_handle(conversation_id)
    
    message_id = str(uuid.uuid4())
    
    try:
        await handle.signal("NewMessage", {
            "role": request.role,
            "content": request.content,
            "message_id": message_id
        })
    except Exception as e:
         # In a real app, check if it's a 'NotFound' error from Temporal
        raise HTTPException(status_code=404, detail=f"Conversation not found or error signaling: {str(e)}")

    return MessageResponse(message_id=message_id, status="queued")

@router.get("/conversations/{conversation_id}/history", response_model=ConversationHistoryResponse)
async def get_history(conversation_id: str):
    client = await get_temporal_client()
    handle = client.get_workflow_handle(conversation_id)
    
    try:
        history = await handle.query("GetHistory")
        # Convert history (list of dicts/objects) to Message models
        # Assuming history structure for now
        messages = [Message(**msg) for msg in history]
    except Exception as e:
        print(f"Error querying history for {conversation_id}: {e}")
        raise HTTPException(status_code=404, detail=f"Conversation not found or error querying: {str(e)}")

    return ConversationHistoryResponse(conversation_id=conversation_id, messages=messages)

@router.get("/health")
async def health_check():
    return {"status": "ok"}
