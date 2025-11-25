import pytest
import uuid
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from api.main import app

# Use TestClient for synchronous testing of the FastAPI app (handling async endpoints automatically)
client = TestClient(app)

@pytest.fixture
def mock_temporal_client():
    with patch("api.modules.endpoints.get_temporal_client", new_callable=AsyncMock) as mock:
        client_instance = MagicMock() # The client object itself is not async, but has async methods
        # However, get_temporal_client IS async, so it returns this instance when awaited.
        mock.return_value = client_instance
        
        # start_workflow is async
        client_instance.start_workflow = AsyncMock()
        
        # get_workflow_handle is sync
        client_instance.get_workflow_handle = MagicMock()
        
        yield client_instance

@pytest.fixture
def mock_redis():
    with patch("api.modules.websocket.redis.from_url") as mock:
        redis_instance = MagicMock()
        pubsub_instance = MagicMock() # pubsub object is not async, its methods are
        
        # Setup pubsub mock
        redis_instance.pubsub.return_value = pubsub_instance
        pubsub_instance.subscribe = AsyncMock()
        pubsub_instance.unsubscribe = AsyncMock()
        pubsub_instance.get_message = AsyncMock(side_effect=[
            {"type": "message", "data": b"Hello World"},
            None, # Stop loop
            None
        ])
        
        # redis client close is async
        redis_instance.close = AsyncMock()
        
        mock.return_value = redis_instance
        yield redis_instance

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_create_conversation(mock_temporal_client):
    # Setup
    mock_temporal_client.start_workflow.return_value = None # start_workflow returns handle or None depending on usage, but we just await it

    response = client.post("/conversations", json={"user_id": "user1", "initial_message": "hi"})
    
    assert response.status_code == 201
    data = response.json()
    assert "conversation_id" in data
    assert data["status"] == "active"
    
    mock_temporal_client.start_workflow.assert_called_once()
    args = mock_temporal_client.start_workflow.call_args
    assert args[0][0] == "ConversationWorkflow"
    assert args[1]["args"] == ["user1", "hi"]

def test_send_message(mock_temporal_client):
    conversation_id = str(uuid.uuid4())
    handle_mock = MagicMock()
    handle_mock.signal = AsyncMock()
    mock_temporal_client.get_workflow_handle.return_value = handle_mock

    response = client.post(f"/conversations/{conversation_id}/messages", json={"content": "hello", "role": "user"})
    
    assert response.status_code == 202
    data = response.json()
    assert "message_id" in data
    assert data["status"] == "queued"
    
    mock_temporal_client.get_workflow_handle.assert_called_with(conversation_id)
    handle_mock.signal.assert_called_once()
    signal_args = handle_mock.signal.call_args
    assert signal_args[0][0] == "NewMessage"
    assert signal_args[0][1]["content"] == "hello"

def test_get_history(mock_temporal_client):
    conversation_id = str(uuid.uuid4())
    handle_mock = MagicMock()
    handle_mock.query = AsyncMock(return_value=[
        {"role": "user", "content": "hi", "timestamp": "2023-01-01T00:00:00"},
        {"role": "ai", "content": "hello", "timestamp": "2023-01-01T00:00:01"}
    ])
    mock_temporal_client.get_workflow_handle.return_value = handle_mock

    response = client.get(f"/conversations/{conversation_id}/history")
    
    assert response.status_code == 200
    data = response.json()
    assert data["conversation_id"] == conversation_id
    assert len(data["messages"]) == 2
    assert data["messages"][0]["content"] == "hi"
    
    handle_mock.query.assert_called_with("GetHistory")

def test_websocket(mock_redis):
    conversation_id = "test-conv-id"
    
    # We need to control the infinite loop in websocket_endpoint
    # The loop does: while True: message = await pubsub.get_message(...)
    # We mocked get_message to return one message then None.
    # However, the code does 'await asyncio.sleep(0.01)' if message is None or valid.
    # To break the loop in test, we can make get_message raise an exception or we can just disconnect.
    
    with client.websocket_connect(f"/ws/{conversation_id}") as websocket:
        data = websocket.receive_json()
        assert data["type"] == "token"
        assert data["payload"]["content"] == "Hello World"
        
        # Close connection to finish
        websocket.close()
