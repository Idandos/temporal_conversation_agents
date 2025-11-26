import pytest
import requests
import time

API_URL = "http://localhost:8000"

@pytest.mark.integration
def test_planning_tool_call():
    # 1. Start a conversation with the query directly
    # "What tables are in the database?" should trigger PostgresQuery
    message_content = "What tables are in the database?"
    response = requests.post(f"{API_URL}/conversations", json={"initial_message": message_content})
    assert response.status_code == 201, f"Failed to create conversation: {response.text}"
    data = response.json()
    conversation_id = data["conversation_id"]
    assert conversation_id

    # 2. (Skipped) Send a message that requires a tool call
    # message_content = "What tables are in the database?"
    # response = requests.post(
    #     f"{API_URL}/conversations/{conversation_id}/messages",
    #     json={"content": message_content}
    # )
    # assert response.status_code == 202

    # 3. Poll for history
    # We expect: User -> Tool (PostgresQuery) -> AI (Response)
    max_retries = 20 # Give it more time for LLM + Tool
    for _ in range(max_retries):
        time.sleep(2)
        response = requests.get(f"{API_URL}/conversations/{conversation_id}/history")
        assert response.status_code == 200
        history = response.json()["messages"]
        
        # Check for tool execution
        # We look for a message with role 'tool'
        tool_messages = [m for m in history if m["role"] == "tool"]
        
        if tool_messages:
            # We found a tool call!
            # Now check if we have a final AI response
            ai_messages = [m for m in history if m["role"] == "ai"]
            if ai_messages:
                # Success!
                print(f"Tool Output: {tool_messages[0]['content']}")
                print(f"AI Response: {ai_messages[-1]['content']}")
                return

    pytest.fail("Timed out waiting for Tool execution and AI response")
