# Phase 2: Simple Conversational UI Client Specification

## 1. Overview
This document specifies the requirements and design for the "Simple Conversational UI Client". This client serves as the frontend interface for the Temporal Conversational Agent, allowing users to interact with the system, send messages, and receive real-time streaming responses.

## 2. Objectives
*   Provide a user-friendly interface to test and demonstrate the full capabilities of the system.
*   Validate the API Layer (REST and WebSocket) integration.
*   Demonstrate real-time token streaming from the LLM.

## 3. Technical Stack
*   **Core**: HTML5, CSS3, Vanilla JavaScript (ES6+).
*   **Styling**: Simple CSS (or a lightweight framework like Pico.css or Tailwind via CDN for rapid prototyping).
*   **Hosting**: Served statically (e.g., via Python's `http.server` or Nginx in Docker).

## 4. Functional Requirements

### 4.1 Conversation Management
*   **Start New Conversation**: A button to initiate a new session.
    *   Action: Calls `POST /conversations`.
    *   Result: Stores `conversation_id` and connects to WebSocket.
*   **Load History (Optional)**: Ability to load an existing conversation by ID.

### 4.2 Messaging
*   **Send Message**: Input field and submit button.
    *   Action: Calls `POST /conversations/{conversation_id}/messages`.
    *   UX: Optimistically append user message to the chat log. Clear input field. Disable input while sending? (Maybe not, as it's async).
*   **Receive Stream**: Listen to WebSocket events.
    *   Action: Append incoming tokens to the current AI message bubble.
    *   UX: Auto-scroll to bottom as content arrives.

### 4.3 Status & Feedback
*   **Connection Status**: Visual indicator of WebSocket connection state (Connected/Disconnected).
*   **Typing Indicators**: Show when the AI is processing (before first token arrives).
*   **Error Handling**: Display toast or inline errors if API calls fail or WebSocket drops.

## 5. UI Layout

### 5.1 Main Components
1.  **Header**: Title and "New Conversation" button.
2.  **Chat Area**: Central scrollable container for messages.
    *   **User Message**: Aligned right, distinct color.
    *   **AI Message**: Aligned left, distinct color. Supports Markdown rendering (optional but recommended).
3.  **Input Area**: Fixed at the bottom.
    *   Text input (or textarea).
    *   Send button.

## 6. Data Flow & State

### 6.1 State Variables
*   `currentConversationId`: String (UUID).
*   `messages`: Array of objects `{ role: 'user'|'ai', content: string, id: string }`.
*   `isConnecting`: Boolean.
*   `isConnected`: Boolean.

### 6.2 Interaction Sequence
1.  **Init**: User clicks "New Chat".
    *   `POST /conversations` -> returns `{ conversation_id }`.
    *   Set `currentConversationId`.
    *   Open WebSocket `ws://localhost:8000/ws/{conversation_id}`.
2.  **User Sends**: User types "Hello" and hits Send.
    *   UI adds "Hello" to `messages` (User).
    *   `POST /conversations/{id}/messages` with `{ content: "Hello" }`.
3.  **Stream Receives**:
    *   WS receives `{ type: "token", payload: { content: "Hi", ... } }`.
    *   UI finds or creates the current AI message bubble.
    *   Appends "Hi" to the content.
4.  **Completion**:
    *   Stream ends (or specific "done" event if implemented, otherwise rely on silence or next user message).

## 7. Implementation Plan

### 7.1 Files
*   `client/index.html`: Main structure.
*   `client/style.css`: Styling for chat layout.
*   `client/app.js`: Logic for API calls and WebSocket handling.

### 7.2 Development Steps
1.  **Scaffold**: Create the directory and files.
2.  **API Client**: Implement helper functions for `createConversation` and `sendMessage`.
3.  **WebSocket Manager**: Implement a class/function to handle connection, reconnection, and event dispatching.
4.  **UI Logic**: Wire up the DOM elements to the state.
5.  **Testing**: Run against the local Docker Compose environment.

## 8. Future Improvements
*   Markdown rendering for AI responses (e.g., using `marked.js`).
*   Syntax highlighting for code blocks.
*   Voice input/output.
