# Phase 3: Temporal Implementation

## Goal
Implement the core Temporal components required to manage conversation state and execute LLM calls with streaming. This involves creating a new `worker` service that hosts the Workflow and Activities.

## 1. Directory Structure
We will create a new top-level directory `worker/` to house the Temporal worker code.

```
worker/
├── Dockerfile
├── requirements.txt
├── main.py              # Entry point to start the Worker
├── workflows/
│   ├── __init__.py
│   └── conversation_workflow.py
└── activities/
    ├── __init__.py
    ├── llm_activities.py
    ├── tool_activities.py
    └── planning_activities.py
```

## 2. Infrastructure Changes

### `docker-compose.yml`
*   Enable the `worker` service.
*   Point the build context to `./worker`.
*   Ensure it has access to `REDIS_URL` and `TEMPORAL_ADDRESS`.
*   Ensure it depends on `temporal`, `redis`, and `llm-gateway`.

### `mise.toml`
*   Add a `worker:dev` task to run the worker locally for development (similar to `api:dev`).
*   Add `install:worker` to install dependencies.

## 3. Component Design

### 3.1 Temporal Worker (`worker/main.py`)
*   Connects to the Temporal Server.
*   Registers `ConversationWorkflow`.
*   Registers `LLMCallActivity`.
*   Registers `ToolCallActivity` (Placeholder/Basic implementation).
*   Registers `PlanningActivity` (Placeholder/Basic implementation).
*   Starts listening on the task queue `conversation-task-queue`.

### 3.2 Conversation Workflow (`worker/workflows/conversation_workflow.py`)
*   **Responsibility**: Manages the lifecycle of a conversation. It holds the "Source of Truth" for the conversation history.
*   **State**: Maintains a list of messages (User, AI, System, Tool outputs).
*   **Signals**: Accepts `NewMessage` signals to trigger processing.
*   **Queries**: Exposes `GetHistory` to retrieve current context.
*   **Logic**:
    *   Uses `asyncio.Event` or `workflow.wait_condition` to wait for new messages.
    *   Loops indefinitely (or until a termination signal/timeout) processing messages.
    *   Upon receiving `NewMessage`:
        1.  Appends message to state.
        2.  (Optional/Future) Calls `PlanningActivity` to decide next steps.
        3.  Calls `LLMCallActivity` (or `ToolCallActivity` based on plan).
        4.  Appends results to state.

### 3.3 Temporal Activities

#### `LLMCallActivity` (`worker/activities/llm_activities.py`)
*   **Role**: Client. Connects to the LLM Gateway using **LangChain's `RemoteRunnable`**.
*   **Streaming Responsibility**: This activity subscribes to the LLM stream (from Gateway) and **Publishes** tokens to **Redis Pub/Sub** for real-time client updates.
*   **Logic**:
    *   Connects to `http://llm-gateway:8001/openai/`.
    *   Invokes LLM with message history.
    *   Streams chunks to Redis channel `conversation_{conversation_id}`.
    *   Returns full response.

#### `ToolCallActivity` (`worker/activities/tool_activities.py`)
*   **Role**: Executes specific tools. Initially, a "Postgres Query" tool.
*   **Logic**:
    *   Accepts tool name and arguments.
    *   Executes the tool (e.g., runs a query against the Postgres DB).
    *   Returns the tool output.

#### `PlanningActivity` (`worker/activities/planning_activities.py`)
*   **Role**: Uses CrewAI to determine the next set of actions.
*   **Logic**:
    *   Analyzes the conversation history.
    *   Decides whether to call the LLM directly, use a tool, or end the turn.
    *   (For Phase 3, this might be a simple pass-through or basic logic, setting the stage for full CrewAI integration).

## 4. Implementation Steps

1.  **Create Worker Skeleton**:
    *   Create `worker/` directory and files.
    *   Define `Dockerfile` and `requirements.txt` (needs `temporalio`, `langchain`, `redis`, `pydantic`, `crewai` if ready, else placeholder).

2.  **Implement Activities**:
    *   Implement `llm_call_activity` with Redis publishing.
    *   Implement basic `tool_call_activity` (stub or simple query).
    *   Implement basic `planning_activity` (stub).
    *   Ensure they can reach the `llm-gateway` service.

3.  **Implement Workflow**:
    *   Implement `ConversationWorkflow` matching the detailed responsibility/state/signal/query requirements.
    *   Ensure it handles the message loop correctly.

4.  **Configure Infrastructure**:
    *   Update `docker-compose.yml`.
    *   Update `mise.toml`.

5.  **Verification**:
    *   Start the stack (`docker-compose up`).
    *   Use the existing API to start a conversation and send a message.
    *   Verify the Worker picks up the task.
    *   Verify the Client (or `wscat`) receives streamed tokens via Redis -> API -> WebSocket.
    *   Verify `GetHistory` returns the full conversation.
