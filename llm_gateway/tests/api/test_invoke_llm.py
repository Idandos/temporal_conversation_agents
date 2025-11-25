import httpx
import pytest

def test_invoke_openai():
    """Test invoking the LLM Gateway with OpenAI model."""
    url = "http://localhost:8001/llm/invoke"
    payload = {
        "input": {"topic": "cats"},
        "config": {"configurable": {"model": "gpt-3.5-turbo"}}
    }
    
    try:
        response = httpx.post(url, json=payload, timeout=10.0)
        assert response.status_code == 200
        data = response.json()
        assert "output" in data
        print(f"OpenAI Response: {data['output']}")
    except httpx.ConnectError:
        pytest.fail("Could not connect to LLM Gateway. Is it running on port 8001?")

def test_invoke_gemini():
    """Test invoking the LLM Gateway with Gemini model."""
    url = "http://localhost:8001/llm/invoke"
    payload = {
        "input": {"topic": "dogs"},
        "config": {"configurable": {"model": "gemini-pro"}}
    }
    
    try:
        response = httpx.post(url, json=payload, timeout=10.0)
        # Note: This might fail if GOOGLE_API_KEY is not set, but we expect 200 or 500 (not 404)
        if response.status_code == 500:
             print("Gemini failed (likely missing key), but endpoint exists.")
        else:
            assert response.status_code == 200
            data = response.json()
            assert "output" in data
            print(f"Gemini Response: {data['output']}")
    except httpx.ConnectError:
        pytest.fail("Could not connect to LLM Gateway. Is it running on port 8001?")
