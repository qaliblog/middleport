from fastapi.testclient import TestClient
from app.main import app
import unittest.mock as mock
import pytest

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

@mock.patch("app.ollama_client.OllamaClient.chat")
def test_chat_completions_no_tools(mock_chat):
    # Setup mock
    mock_chat.return_value = {"message": {"content": "Hello world"}}

    response = client.post("/v1/chat/completions", json={
        "model": "test-model",
        "messages": [{"role": "user", "content": "hi"}]
    })

    assert response.status_code == 200
    assert response.json()["choices"][0]["message"]["content"] == "Hello world"

@pytest.mark.asyncio
@mock.patch("app.ollama_client.OllamaClient.chat")
async def test_chat_completions_with_tools(mock_chat):
    # We mock two calls:
    # 1. First call returns an ACTION
    # 2. Second call returns FINAL

    mock_chat.side_effect = [
        {
            "message": {
                "content": "THOUGHT: I should list the directory.\nACTION: list_dir\nARGS: {\"path\": \".\"}"
            }
        },
        {
            "message": {
                "content": "THOUGHT: I see the files.\nFINAL: The files are listed."
            }
        }
    ]

    # We need to use the actual client to trigger the agent loop
    response = client.post("/v1/chat/completions", json={
        "model": "test-model",
        "messages": [{"role": "user", "content": "list files"}],
        "tools": [{"type": "function", "function": {"name": "list_dir"}}]
    })

    assert response.status_code == 200
    assert "The files are listed" in response.json()["choices"][0]["message"]["content"]
    assert mock_chat.call_count == 2
