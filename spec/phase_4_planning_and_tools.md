# Phase 4: Tools and Planning

## Goal
Enhance the Temporal Worker with intelligent planning capabilities using CrewAI and robust tool execution, specifically focusing on database interactions. This phase transitions the system from a simple conversational loop to an agentic workflow capable of complex reasoning and data retrieval.

## 1. Component Design

### 1.1 Planning Activity (`PlanningActivity`)
*   **Role**: The "Brain" of the agent. It analyzes the conversation history and determines the next best action.
*   **Implementation**:
    *   Uses **CrewAI** to orchestrate a "Planner Agent".
    *   **Input**: Conversation history (from Temporal Workflow).
    *   **Output**: A structured plan (e.g., "Call Tool X", "Reply to User", "Clarify Request").
    *   **Logic**:
        1.  Receive conversation context.
        2.  Invoke CrewAI agent with a specific goal (e.g., "Determine the next step to help the user").
        3.  The CrewAI agent may decide to use a tool, trigger another agent, or just respond.
        4.  Return the decision to the Temporal Workflow.

### 1.2 Tool Call Activity (`ToolCallActivity`)
*   **Role**: The "Hands" of the agent. Executes specific actions requested by the Planner.
*   **Implementation**:
    *   A generic activity that dispatches to specific tool implementations based on the tool name.
    *   **Input**: Tool Name, Arguments.
    *   **Output**: Tool Result (JSON/Text).

### 1.3 Postgres Query Tool (The "Data Analyst")
*   **Goal**: Allow the agent to answer questions about data in the Postgres database.
*   **Challenge**: The agent doesn't know the schema a priori.
*   **Solution**: A "Smart Agent" approach for data extraction.
    *   **Capabilities**:
        1.  **List Tables**: Get a list of all available tables.
        2.  **Get Schema**: Get the schema (columns, types) for specific tables.
        3.  **Execute Query**: Run a safe, read-only SQL query.
    *   **LLM Integration**:
        *   The "Postgres Tool" will be an intelligent function that:
            1.  Fetches table names to understand the domain.
            2.  Uses an LLM (via Gateway) to "think" about which tables are relevant and how to extract data.
            3.  Constructs the SQL query.
            4.  Executes it.
            5.  Returns the result.
            5.  Returns the result.

## 2. Reasoning Visibility

To ensure the user understands *why* the agent is taking specific actions, we will expose the agent's "Chain of Thought" to the client.

### 2.1 Streaming Architecture
*   **Source**: `PlanningActivity` and `ToolCallActivity`.
*   **Mechanism**:
    *   In addition to `token` events (for final text), we will introduce a `reasoning` event type.
    *   Activities will publish these events to the same Redis channel: `conversation_{id}`.
    *   **Payload**: `{ "type": "reasoning", "payload": { "step": "Planning", "details": "Deciding next step..." } }`

### 2.2 API Layer Updates
*   The WebSocket endpoint in `api/modules/websocket.py` is already generic enough to forward any JSON message from Redis to the Client.
*   **Requirement**: Ensure the Redis listener doesn't filter out these new message types.

### 2.3 Client Updates (`client/app.js`)
*   **UI Component**: A "Thought Bubble" or "Status Line" that appears above the AI's response area.
*   **Logic**:
    *   Handle `type: 'reasoning'` messages.
    *   **Visuals**:
        *   When a `reasoning` message arrives, show a "Thinking..." indicator or a collapsible "Chain of Thought" section.
        *   Append each new reasoning step to this section.
        *   Example:
            *   *Thinking...* (Click to expand)
            *   > Analyzing user request...
            *   > Decided to call tool: `PostgresQuery`
            *   > Generating SQL query...
*   **Transition**: When the first `token` (actual response) arrives, the "Thinking" state effectively ends (or just stays visible as history).

## 3. Workflow Updates (`ConversationWorkflow`)

*   **Logic Change**:
    *   Instead of `NewMessage` -> `LLMCallActivity`, the flow becomes:
    *   `NewMessage` -> `PlanningActivity`
    *   **If Plan == "Tool Call"**:
        *   Execute `ToolCallActivity`.
        *   Add Tool Output to History.
        *   Loop back to `PlanningActivity` (or `LLMCallActivity` to synthesize answer).
    *   **If Plan == "Respond"**:
        *   Execute `LLMCallActivity` (Streaming).
        *   Wait for next user message.

## 4. Implementation Steps

### 3.1 Dependencies
*   Add `crewai` and `psycopg2-binary` (or `asyncpg`) to `worker/requirements.txt`.

### 3.2 Implement `PlanningActivity`
*   Create `worker/activities/planning_activities.py`.
*   Define a CrewAI Agent and Task designed for "Next Step Prediction".

### 3.3 Implement `ToolCallActivity` & Postgres Tools
*   Create `worker/activities/tool_activities.py`.
*   Implement `PostgresManager` class (Module):
    *   `get_all_tables()`
    *   `get_table_schema(table_name)`
    *   `run_query(sql)`
*   Implement the "Smart Query" logic:
    *   Uses an LLM (via Gateway) to convert "User Question" + "Schema Info" -> "SQL Query".

### 3.4 Update Workflow
*   Modify `worker/workflows/conversation_workflow.py` to incorporate the Planning loop.

## 5. Verification
*   **Test Case 1**: "What tables are in the database?" -> Agent should list tables.
*   **Test Case 2**: "How many users are there?" -> Agent should query the `users` table and return the count.
*   **Test Case 3**: Normal chat -> Agent should just reply without using tools.
