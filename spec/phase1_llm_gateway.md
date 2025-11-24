# Phase 1: LLM Gateway Spec

## Goal
Set up the internal LLM Gateway service using LangServe to encapsulate model interactions.

## Changes
1.  **Directory Structure**:
    *   Create `llm_gateway/` directory (separate from `app/`).
    *   Create `llm_gateway/packages/` for LangChain runnables.

2.  **Files**:
    *   `llm_gateway/pyproject.toml`: Dependencies: `langchain`, `langserve[all]`, `fastapi`, `uvicorn`, `langchain-openai`.
    *   `llm_gateway/packages/openai.py`: Create a simple chain: `PromptTemplate` | `ChatOpenAI`.
    *   `llm_gateway/main.py`: Initialize `FastAPI` app. Use `add_routes` to expose the OpenAI chain at `/openai`.

## Verification
*   Run the gateway: `mise run gateway:dev`.
*   Access the playground at `http://localhost:8001/openai/playground`.
*   Test a simple invocation via `curl` or the playground.
