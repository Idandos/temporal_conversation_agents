# Phase 0: Mise Setup Spec

## Goal
Set up `mise` as the task runner and environment manager for the project. This ensures that all project commands (running the app, starting infrastructure, testing) are standardized and easily executable.

## Changes
1.  **Create `mise.toml`**:
    *   Define the project root configuration.
    *   **Tasks** (Scripts):
        *   `dev`: Run the FastAPI app in development mode (replaces `uvicorn ...`).
        *   `docker:up`: Start infrastructure (`docker-compose up -d ...`).
        *   `docker:down`: Stop infrastructure.
        *   `gateway:dev`: Run the LLM Gateway (`uvicorn llm_gateway.main:app ...`).
        *   `worker:dev`: Run the Temporal Worker (`python -m app.worker`).
        *   `install`: Install dependencies (e.g., `pip install -e .`).

2.  **Environment Variables**:
    *   Use `mise` to manage local environment variables if needed (or delegate to `.env` files loaded by the app).

## Verification
*   Run `mise run dev` -> Should fail gracefully (code not there yet) or print expected command.
*   Run `mise run docker:up` -> Should trigger docker compose.
*   Run `mise tasks` -> Should list all available commands.
