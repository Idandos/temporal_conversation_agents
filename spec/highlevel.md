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

2.  **LLM Gateway (The "Single Place")**:
    *   **Responsibility**: A dedicated module/service that encapsulates ALL model interactions. No other part of the system calls LLM APIs directly.
    *   **Features**: Centralized API key management, model configuration, and observability hooks (LangFuse/LangSmith).
    *   **Implementation**: A Python class/module `LLMGateway` that wraps LangChain models.

3.  **Temporal Activities**:
    *   **`LLMCallActivity`**: **MUST** call the `LLMGateway`. It does not instantiate LangChain models directly.
    *   **`ToolCallActivity`**: Executes specific tools. Initially, a "Postgres Query" tool.
    *   **`PlanningActivity`**: Uses CrewAI to determine the next set of actions. It also uses the `LLMGateway` for its internal reasoning.

4.  **API Layer (FastAPI)**:
    *   Exposes endpoints to start conversations and send messages.
    *   Acts as the Temporal Client.

5.  **Debug Client**:
    *   A simple HTML/JS frontend to interact with the FastAPI endpoints for testing and debugging.

### 2.2 Data Flow

1.  **User** sends a message via the **Debug Client** -> **FastAPI**.
2.  **FastAPI** sends a **Signal** (`add_message`) to the running `ConversationWorkflow`.
3.  **Workflow** updates its internal state with the new message.
4.  **Workflow** executes `PlanningActivity` (CrewAI via LLM Gateway) to decide next steps.
5.  **Planning** returns an action: e.g., "Execute Postgres Query" or "Reply to User".
6.  **Workflow** executes the requested **Activity**:
    *   If `TOOL_USE`: Calls `ToolCallActivity` (Postgres).
    *   If `RESPOND`: Calls `LLMCallActivity` -> `LLMGateway`.
7.  **Activity** result is returned to Workflow and added to history.
8.  Loop continues until a final response is generated.

## 3. Technology Stack

*   **Language**: Python 3.10+
*   **Web Framework**: FastAPI
*   **Data Validation**: Pydantic
*   **Orchestration**: Temporal (Python SDK)
*   **Agent Framework**: CrewAI
*   **LLM Framework**: LangChain (wrapped by LLM Gateway)
*   **Database**: Postgres (for application data and vector store if needed)
*   **Infrastructure**: Docker Compose (Local Development)

## 4. Detailed Component Design

### 4.1 LLM Gateway

```python
class LLMGateway:
    def get_chat_model(self, model_name: str = "gpt-4"):
        # Centralized configuration, callbacks, and monitoring
        return ChatOpenAI(model_name=model_name, callbacks=[...])
    
    def generate_response(self, messages):
        model = self.get_chat_model()
        return model.invoke(messages)
```

### 4.2 Temporal Workflow: `ConversationWorkflow`

```python
@workflow.defn
class ConversationWorkflow:
    def __init__(self):
        self.messages = []

    @workflow.signal
    def add_message(self, message):
        self.messages.append(message)

    @workflow.run
    async def run(self):
        while True:
            await workflow.wait_condition(lambda: self.has_new_messages)
            
            # 1. Plan (Uses LLM Gateway internally)
            plan = await workflow.execute_activity("PlanningActivity", args=[self.messages])
            
            # 2. Execute Plan
            if plan.action == "RESPOND":
                # Calls LLM Gateway
                response = await workflow.execute_activity("LLMCallActivity", args=[self.messages])
                self.messages.append(AIMessage(response))
```

## 5. Execution Plan

### Phase 1: Foundation & Local Setup
1.  **Docker Compose**: Create `docker-compose.yml` with Temporal Server, Postgres, and a placeholder for the App.
2.  **Project Skeleton**: Initialize Python project with Poetry, FastAPI, and Pydantic.
3.  **LLM Gateway**: Implement the `LLMGateway` class.
4.  **Debug Client**: Create `static/index.html` for simple chat UI.

### Phase 2: Basic Workflow
5.  **Temporal Setup**: Connect FastAPI to Temporal.
6.  **Echo Workflow**: Create a workflow that receives a message and uses `LLMCallActivity` (via Gateway) to reply.

### Phase 3: Agent & Planning
7.  **Integrate CrewAI**: Create `PlanningActivity`.
8.  **Context Loop**: Implement the Plan -> Act -> Update loop in the workflow.

### Phase 4: Tools & Monitoring
9.  **Postgres Tool**: Implement `PostgresQueryActivity`.
10. **Observability**: Add LangFuse/LangSmith hooks to `LLMGateway`.

## 6. Next Steps
*   Approve this refined design.
*   Start Phase 1: Docker Compose & Project Skeleton.
