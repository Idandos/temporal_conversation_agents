# High-Level Design: Temporal Conversational Agent

## 1. Executive Summary
This document outlines the architecture for a conversational agent system that preserves context across interactions using **Temporal** workflows. The system leverages **CrewAI** for agent orchestration, **LangChain** for LLM interactions, and **Postgres** for data retrieval tools. It is designed to be stateful, scalable, and observable, built with **Python**, **FastAPI**, and **Pydantic**.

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
    *   **`LLMCallActivity`**: **Client**. Connects to the LLM Gateway using **LangChain's `RemoteRunnable`**. This provides a native LangChain client experience over HTTP.
    *   **`ToolCallActivity`**: Executes specific tools. Initially, a "Postgres Query" tool.
    *   **`PlanningActivity`**: Uses CrewAI to determine the next set of actions. It also uses `RemoteRunnable` to consult the LLM Gateway.

4.  **API Layer (FastAPI)**:
    *   Exposes endpoints to start conversations and send messages.
    *   Acts as the Temporal Client.

5.  **Debug Client**:
    *   A simple HTML/JS frontend to interact with the FastAPI endpoints for testing and debugging.

### 2.2 Data Flow

1.  **User** sends a message via the **Debug Client** -> **FastAPI**.
2.  **FastAPI** sends a **Signal** (`add_message`) to the running `ConversationWorkflow`.
3.  **Workflow** updates its internal state with the new message.
4.  **Workflow** executes `PlanningActivity`.
    *   *Internal*: Planning Activity uses `RemoteRunnable` to call **LLM Gateway** for reasoning.
5.  **Planning** returns an action: e.g., "Execute Postgres Query" or "Reply to User".
6.  **Workflow** executes the requested **Activity**:
    *   If `TOOL_USE`: Calls `ToolCallActivity` (Postgres).
    *   If `RESPOND`: Calls `LLMCallActivity`.
        *   *Internal*: `LLMCallActivity` uses `RemoteRunnable` to call **LLM Gateway** to generate the final response.
7.  **Activity** result is returned to Workflow and added to history.
8.  Loop continues until a final response is generated.

## 3. Technology Stack

*   **Language**: Python 3.10+
*   **Web Framework**: FastAPI (for Main API and Gateway)
*   **LLM Serving**: **LangServe** (part of LangChain ecosystem)
*   **Data Validation**: Pydantic
*   **Orchestration**: Temporal (Python SDK)
*   **Agent Framework**: CrewAI
*   **LLM Framework**: LangChain
*   **Database**: Postgres
*   **Monitoring**: **LangFuse** (Self-hosted or Cloud)
*   **Infrastructure**: Docker Compose (Local Development)

## 4. Detailed Component Design

### 4.1 LLM Gateway (LangServe)

This is a standalone service (or a separate app in the repository) running on its own port (e.g., 8001).

```python
# gateway/app.py
from fastapi import FastAPI
from langchain.prompts import ChatPromptTemplate
from langchain.chat_models import ChatOpenAI
from langserve import add_routes
from langfuse.callback import CallbackHandler

app = FastAPI(title="LLM Gateway")

# Initialize LangFuse Callback
langfuse_handler = CallbackHandler()

model = ChatOpenAI(
    model="gpt-4", 
    callbacks=[langfuse_handler] # Centralized monitoring
)

# Expose the model as a REST API
add_routes(
    app,
    model,
    path="/openai",
)
```

### 4.2 Temporal Activity Client (`RemoteRunnable`)

The activities use `RemoteRunnable` to talk to the Gateway. This avoids writing a custom HTTP client.

```python
# activities.py
from langserve import RemoteRunnable
from temporalio import activity

@activity.defn
async def llm_call_activity(messages: list):
    # Connect to the Gateway
    llm = RemoteRunnable("http://llm-gateway:8001/openai/")
    
    # Use it exactly like a local LangChain model
    response = await llm.ainvoke(messages)
    return response.content
```

## 5. Execution Plan

### Phase 1: Foundation & Local Setup
1.  **Docker Compose**: Define services: `temporal`, `postgres`, `llm-gateway`, `app`, `langfuse`.
2.  **LLM Gateway**: Create a simple LangServe app exposing `ChatOpenAI` with `LangFuse` callbacks.
3.  **Debug Client**: Create `static/index.html`.

### Phase 2: Basic Workflow
4.  **Temporal Setup**: Connect FastAPI App to Temporal.
5.  **Echo Workflow**: Create a workflow that uses `LLMCallActivity`.
6.  **Activity Implementation**: Implement `LLMCallActivity` using `RemoteRunnable`.

### Phase 3: Agent & Planning
7.  **Integrate CrewAI**: Create `PlanningActivity`.
8.  **Context Loop**: Implement the Plan -> Act -> Update loop.

### Phase 4: Tools & Monitoring
9.  **Postgres Tool**: Implement `PostgresQueryActivity`.
10. **Observability**: Verify traces in LangFuse.

## 6. Next Steps
*   Approve this refined design.
*   Start Phase 1: Docker Compose & LLM Gateway.
