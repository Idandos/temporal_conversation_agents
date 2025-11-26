import pytest
import requests
import uuid
import time

API_URL = "http://localhost:8000"

@pytest.mark.integration
def test_full_conversation_flow():
    # 1. Start a conversation
    response = requests.post(f"{API_URL}/conversations", json={})
    assert response.status_code == 201, f"Failed to create conversation: {response.text}"
    data = response.json()
    conversation_id = data["conversation_id"]
    assert conversation_id

    # 2. Send a message
    message_content = "Hello, integration test!"
    response = requests.post(
        f"{API_URL}/conversations/{conversation_id}/messages",
        json={"content": message_content}
    )
    assert response.status_code == 202

    # 3. Poll for history (wait for worker to process)
    # In a real scenario, we'd use WebSocket, but polling is easier for simple integration test
    max_retries = 10
    for _ in range(max_retries):
        time.sleep(2)
        response = requests.get(f"{API_URL}/conversations/{conversation_id}/history")
        assert response.status_code == 200
        history = response.json()["messages"]
        
        # Check if we have the AI response
        if len(history) >= 2:
            assert history[0]["content"] == message_content
            assert history[1]["role"] == "ai"
            assert len(history[1]["content"]) > 0
            return

    pytest.fail("Timed out waiting for AI response")
