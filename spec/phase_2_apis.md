# Phase 2: API Layer Specification

## 1. Overview
The API Layer is the entry point for the Temporal Conversational Agent. It exposes REST endpoints for conversation management and a WebSocket endpoint for real-time streaming of LLM responses. It acts as a bridge between the Client, the Temporal Workflow, and the Redis Pub/Sub system.

## 2. REST API Specification

### 2.1 Start Conversation
Initiates a new conversation session. This triggers the start of a new Temporal Workflow.

*   **Endpoint**: `POST /conversations`
*   **Request Body**: `CreateConversationRequest`
*   **Response**: `ConversationResponse`
*   **Status Codes**:
    *   `201 Created`: Conversation started successfully.
    *   `500 Internal Server Error`: Failed to start workflow.

### 2.2 Send Message
Sends a user message to an existing conversation. This sends a signal to the running Temporal Workflow.

*   **Endpoint**: `POST /conversations/{conversation_id}/messages`
*   **Request Body**: `SendMessageRequest`
*   **Response**: `MessageResponse`
*   **Status Codes**:
    *   `202 Accepted`: Message accepted and signal sent.
    *   `404 Not Found`: Conversation ID not found.

### 2.3 Get History
Retrieves the full message history of a conversation.

*   **Endpoint**: `GET /conversations/{conversation_id}/history`
*   **Response**: `ConversationHistoryResponse`
*   **Status Codes**:
    *   `200 OK`: History retrieved.
    *   `404 Not Found`: Conversation ID not found.

### 2.4 Health Check
Simple health check for the service.

*   **Endpoint**: `GET /health`
*   **Response**: `{"status": "ok"}`
*   **Status Codes**:
    *   `200 OK`

## 3. WebSocket Specification

### 3.1 Real-time Stream
Maintains a persistent connection to stream LLM tokens and other events to the client.

*   **Endpoint**: `WS /ws/{conversation_id}`
*   **Protocol**:
    1.  Client connects to `/ws/{conversation_id}`.
    2.  Server accepts connection and subscribes to Redis channel `conversation_{conversation_id}`.
    3.  Server forwards any messages received from Redis to the WebSocket.
    4.  Server handles disconnection and cleanup.

*   **Message Format (Server -> Client)**:
    All messages sent over the WebSocket will be JSON objects with a `type` and `payload`.

    *   **Token Stream**:
        ```json
        {
          "type": "token",
          "payload": {
            "content": "Hello",
            "index": 0
          }
        }
        ```
    *   **Tool Usage (Optional for Phase 2)**:
        ```json
        {
          "type": "tool_start",
          "payload": {
            "tool": "postgres_query"
          }
        }
        ```
    *   **Error**:
        ```json
        {
          "type": "error",
          "payload": {
            "message": "Connection lost"
          }
        }
        ```

## 4. Data Models (Pydantic)

```python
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
```

## 5. Integration Points

### 5.1 Temporal Client
*   The API layer must instantiate a Temporal Client.
*   **Start Workflow**: Uses `client.start_workflow("ConversationWorkflow", id=conversation_id, ...)`
*   **Signal Workflow**: Uses `handle.signal("NewMessage", message_data)`
*   **Query Workflow**: Uses `handle.query("GetHistory")`

### 5.2 Redis Client
*   The API layer must instantiate a Redis Client (async).
*   **Subscription**: Used in the WebSocket endpoint to subscribe to `conversation_{conversation_id}`.

## 6. Client Requirements
To successfully interact with this API, the client must:

1.  **Workflow Initiation**: Call `POST /conversations` to get a `conversation_id`.
2.  **Connection**: Immediately connect to `WS /ws/{conversation_id}` to start listening for events.
3.  **Messaging**: Send user input via `POST /conversations/{conversation_id}/messages`.
4.  **Display**:
    *   Append user messages immediately to the UI (optimistic update).
    *   Listen for `token` events on the WebSocket and append them to the current AI response bubble.
    *   Handle `error` events gracefully (e.g., show a toast notification).
5.  **Reconnection**: If the WebSocket disconnects, attempt to reconnect.

## 7. API Tests
*   **Objective**: Ensure all APIs (REST and WebSocket) are functioning correctly against the running Docker environment.
*   **Scope**:
    *   Test `POST /conversations` creates a workflow.
    *   Test `POST /conversations/{id}/messages` signals the workflow.
    *   Test `GET /conversations/{id}/history` retrieves history.
    *   Test WebSocket connection and token streaming (mocked or real).
*   **Implementation**:
    *   Use `pytest` with `httpx` for async REST calls.
    *   Use `websockets` library for testing WebSocket connections.
    *   Tests should run against the `localhost` endpoints exposed by Docker Compose.
