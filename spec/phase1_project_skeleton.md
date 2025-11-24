# Phase 1: Project Skeleton Spec

## Goal
Initialize the FastAPI application structure and establish the connection to Redis.

## Changes
1.  **Directory Structure**:
    *   Create `app/` directory.
    *   Create `app/core/` for configuration.
    *   Create `app/services/` for external services (Redis).

2.  **Files**:
    *   `app/core/config.py`: Use `pydantic-settings` to load environment variables (e.g., `REDIS_URL`).
    *   `app/services/redis.py`: Initialize `redis.asyncio.Redis` client. Implement `get_redis_client` dependency.
    *   `app/main.py`: Initialize `FastAPI` app. Add a health check endpoint `/health` that pings Redis.
    *   `pyproject.toml`: Add dependencies: `fastapi`, `uvicorn`, `redis`, `pydantic-settings`.

## Verification
*   Run the app: `mise run dev`.
*   Hit `/health` endpoint.
*   Ensure it returns `{"status": "ok", "redis": true}` (or similar).
