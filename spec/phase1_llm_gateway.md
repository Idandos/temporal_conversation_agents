# Phase 1: LLM Gateway Spec

## Goal
Set up the internal LLM Gateway service using LangServe to encapsulate model interactions.

## Changes
1.  **Directory Structure**:
    *   Create `llm_gateway/` directory (separate from `app/`).
    *   Create `llm_gateway/packages/` for LangChain runnables.

2.  **Files**:
    *   `llm_gateway/pyproject.toml`: Dependencies: `langchain`, `langserve[all]`, `fastapi`, `uvicorn`, `langchain-openai`, `langchain-google-genai`.
    *   `llm_gateway/modules/model.py`: Create a generic chain supporting `ChatOpenAI` and `ChatGoogleGenerativeAI`.
    *   `llm_gateway/main.py`: Initialize `FastAPI` app. Use `add_routes` to expose the generic chain at `/llm`.

## Verification
*   Run the gateway: `mise run gateway:dev`.
*   Access the playground at `http://localhost:8001/openai/playground`.
*   Test a simple invocation via `curl` or the playground.
