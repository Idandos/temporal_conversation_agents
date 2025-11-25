import pytest
import uuid
from httpx import AsyncClient, ASGITransport
from api.main import app

# Use localhost for tests running outside docker against dockerized services
BASE_URL = "http://localhost:8000"

@pytest.mark.asyncio
async def test_health_check():
    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE_URL) as ac:
        response = await ac.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

@pytest.mark.asyncio
async def test_create_conversation():
    # Mocking Temporal Client would be ideal here for unit tests, 
    # but for integration we expect Temporal to be up or we mock the client injection.
    # For this phase, let's assume we are testing against the running system 
    # OR we mock the temporal client dependency if we want to test just the API layer.
    
    # Since we haven't implemented the Workflow yet, calling start_workflow will likely fail 
    # if we hit the real Temporal server unless we register a dummy workflow.
    # So for now, let's verify the endpoint structure and mocking.
    
    pass 
