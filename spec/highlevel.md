# High-Level Design: Temporal Conversational Agent

## 1. Executive Summary
This document outlines the architecture for a conversational agent system that preserves context across interactions using **Temporal** workflows. The system leverages **CrewAI** for agent orchestration, **LangChain** for LLM interactions, and **Postgres** for data retrieval tools. It supports **Real-time Streaming** via WebSockets and Redis Pub/Sub. It is designed to be stateful, scalable, and observable, built with **Python**, **FastAPI**, and **Pydantic**.

## 2. System Architecture

The core of the system is a **Temporal Workflow** that acts as the state machine for a single conversation session.

### 2.1 Core Components

1.  **Temporal Workflow (`ConversationWorkflow`)**:
    *   **Responsibility**: Manages the lifecycle of a conversation. It holds the "Source of Truth" for the conversation history.
    *   **State**: Maintains a list of messages (User, AI, System, Tool outputs).
    *   **Signals**: Accepts `NewMessage` signals to trigger processing.
    *   **Queries**: Exposes `GetHistory` to retrieve current context.

2.  **LLM Gateway Service (Internal API)**:
    *   **Responsibility**: A dedicated **Internal API Service** that encapsulates ALL model interactions.
    *   **Implementation**: Built using **LangServe** (FastAPI). It exposes LangChain runnables as REST endpoints.
    *   **Features**: Centralized API key management, model configuration, and observability hooks (**LangFuse**).

3.  **Temporal Activities**:
    *   **`LLMCallActivity`**: **Client**. Connects to the LLM Gateway using **LangChain's `RemoteRunnable`**.
    *   **Streaming Responsibility**: This activity subscribes to the LLM stream (from Gateway) and **Publishes** tokens to **Redis Pub/Sub** for real-time client updates.
    *   **`ToolCallActivity`**: Executes specific tools. Initially, a "Postgres Query" tool.
    *   **`PlanningActivity`**: Uses CrewAI to determine the next set of actions.

4.  **API Layer (FastAPI)**:
    *   **REST Endpoints**: To start conversations and send messages (Signal Workflow).
    *   **WebSocket Endpoint**: Maintains a persistent connection with the Client.
    *   **Streaming Responsibility**: Subscribes to **Redis Pub/Sub** (topic: `conversation_id`) and forwards messages to the connected WebSocket.

5.  **Message Broker (Redis)**:
    *   Acts as the glue between the background Temporal Activity and the frontend-facing WebSocket.

6.  **Debug Client**:
    *   A simple HTML/JS frontend with WebSocket support.

### 2.2 Data Flow (Streaming)

1.  **User** connects via **WebSocket** to API Layer.
2.  **User** sends a message via REST (or WS).
3.  **FastAPI** signals the **Workflow**.
4.  **Workflow** executes `LLMCallActivity`.
5.  **Activity** calls **LLM Gateway** (streamed).
6.  **Activity** receives token chunks.
7.  **Activity** publishes chunks to **Redis** channel `conversation_{id}`.
8.  **FastAPI** (listening on `conversation_{id}`) receives chunks.
9.  **FastAPI** forwards chunks to **WebSocket**.
10. **Client** renders text in real-time.

## 3. Technology Stack

*   **Language**: Python 3.10+
*   **Web Framework**: FastAPI (REST + WebSockets)
*   **LLM Serving**: **LangServe**
*   **Message Broker**: **Redis** (Pub/Sub)
*   **Orchestration**: Temporal (Python SDK)
*   **Agent Framework**: CrewAI
*   **LLM Framework**: LangChain
*   **Database**: Postgres
*   **Monitoring**: **LangFuse**
*   **Infrastructure**: Docker Compose

## 4. Detailed Component Design

### 4.1 Streaming Architecture

**API Layer (WebSocket)**
```python
@app.websocket("/ws/{conversation_id}")
async def websocket_endpoint(websocket: WebSocket, conversation_id: str):
    await websocket.accept()
    pubsub = redis_client.pubsub()
    await pubsub.subscribe(f"conversation_{conversation_id}")
    
    async for message in pubsub.listen():
        if message['type'] == 'message':
            await websocket.send_text(message['data'])
```

**LLM Call Activity**
```python
@activity.defn
async def llm_call_activity(messages: list, conversation_id: str):
    llm = RemoteRunnable("http://llm-gateway:8001/openai/")
    full_response = ""
    
    # Stream from Gateway
    async for chunk in llm.astream(messages):
        content = chunk.content
        full_response += content
        # Publish to Redis
        await redis_client.publish(f"conversation_{conversation_id}", content)
        
    return full_response
```

## 5. Execution Plan

### Phase 0: Tooling & Environment
1.  **Mise Setup**: Configure `mise.toml` for task management and consistent environment scripts.

### Phase 1: Foundation & Local Setup
1.  **Docker Compose**: Add `redis` service.
2.  **Project Skeleton**: Setup FastAPI with Redis client.
3.  **LLM Gateway**: LangServe setup.

### Phase 2: Basic Workflow & Streaming
4.  **Temporal Setup**: Connect App to Temporal.
5.  **Streaming Pipeline**: Implement WebSocket -> Redis -> Activity loop.
6.  **Echo Workflow**: Verify streaming with a dummy "slow echo" activity.

### Phase 3: Agent & Planning
7.  **Integrate CrewAI**: Create `PlanningActivity`.
8.  **Context Loop**: Implement the Plan -> Act -> Update loop.

### Phase 4: Tools & Monitoring
9.  **Postgres Tool**: Implement `PostgresQueryActivity`.
10. **Observability**: Verify traces in LangFuse.

## 6. Next Steps
*   Approve this refined design.
*   Start Phase 1: Docker Compose & Project Skeleton.
