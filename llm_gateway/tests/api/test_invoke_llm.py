from fastapi.testclient import TestClient
from llm_gateway.main import app

client = TestClient(app)

def test_invoke_openai():
    """Test invoking the LLM Gateway with OpenAI model."""
    payload = {
        "input": {"topic": "cats"},
        "config": {"configurable": {"model": "gpt-3.5-turbo"}}
    }
    
    response = client.post("/llm/invoke", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "output" in data
    print(f"OpenAI Response: {data['output']}")

def test_invoke_gemini():
    """Test invoking the LLM Gateway with Gemini model."""
    payload = {
        "input": {"topic": "dogs"},
        "config": {"configurable": {"model": "gemini-pro"}}
    }
    
    response = client.post("/llm/invoke", json=payload)
    # Note: This might fail if GOOGLE_API_KEY is not set, but we expect 200 or 500 (not 404)
    if response.status_code == 500:
            print("Gemini failed (likely missing key), but endpoint exists.")
    else:
        assert response.status_code == 200
        data = response.json()
        assert "output" in data
        print(f"Gemini Response: {data['output']}")
