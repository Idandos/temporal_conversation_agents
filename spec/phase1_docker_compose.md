# Phase 1: Docker Compose Spec

## Goal
Set up the complete infrastructure orchestration using Docker Compose, including all services defined in the high-level design.

## Changes
1.  **Create `docker-compose.yml`**:
    *   **Infrastructure Services**:
        *   `redis`: Use `redis:alpine`. Expose port `6379`.
        *   `postgres`: Use `postgres:15`. Expose port `5432`. Environment variables for user/password/db.
        *   `temporal`: Use `temporalio/auto-setup`. Depends on `postgres`. Expose ports `7233` (gRPC) and `8233` (HTTP).
        *   `temporal-ui`: Use `temporalio/ui`. Depends on `temporal`. Expose port `8080`.
    
    *   **Application Services** (Placeholders/Build Contexts):
        *   `llm-gateway`:
            *   Build context: `./llm_gateway`.
            *   Port: `8001`.
            *   Depends on: `redis`.
            *   Env: `OPENAI_API_KEY`, `LANGFUSE_...`.
        *   `api`:
            *   Build context: `./app`.
            *   Port: `8000`.
            *   Depends on: `redis`, `temporal`, `llm-gateway`.
            *   Env: `REDIS_URL`, `TEMPORAL_URL`.
        *   `worker`:
            *   Build context: `./app` (or shared).
            *   Command: `python -m app.worker`.
            *   Depends on: `redis`, `temporal`, `llm-gateway`.
            *   Env: `REDIS_URL`, `TEMPORAL_URL`.

2.  **Network**:
    *   Define a shared bridge network `temporal-network` (optional, or use default) to ensure service discovery.

## Verification
*   **Infrastructure**:
    *   Run `mise run docker:up`.
    *   Verify Temporal UI at `http://localhost:8080`.
    *   Verify Redis connection.
*   **Application** (Once code is present):
    *   Run `mise run docker:up --build`.
    *   Verify all services are healthy.
