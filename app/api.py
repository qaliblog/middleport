from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
import time
import uuid
import logging
from .agent_loop import run_agent_loop
from .config import settings
from .ollama_client import ollama_client

logger = logging.getLogger(__name__)
router = APIRouter()

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[ChatMessage]
    stream: Optional[bool] = False
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = None
    tools: Optional[List[Dict[str, Any]]] = None
    tool_choice: Optional[Union[str, Dict[str, Any]]] = None

class CompletionRequest(BaseModel):
    model: str
    prompt: str
    stream: Optional[bool] = False
    max_tokens: Optional[int] = None

@router.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest):
    logger.info(f"Received chat completion request for model: {request.model}")

    # Convert ChatMessage to dict
    messages = [{"role": m.role, "content": m.content} for m in request.messages]

    # Decide whether to use ReAct agent loop
    # We use it if tools are provided OR if the request explicitly asks for it (via a custom field if we want)
    # The requirement says "Tool calling MUST be optional and configurable per request"

    use_react = False
    if request.tools:
        use_react = True

    # Some clients might not send 'tools' but still expect tool calling via the system prompt we provide.
    # But to follow the "optional" requirement, we'll check for tools.

    if use_react:
        logger.info("Using ReAct agent loop")
        final_content, history = await run_agent_loop(model=request.model, messages=messages)
    else:
        logger.info("Direct pass-through to Ollama")
        try:
            response = await ollama_client.chat(model=request.model, messages=messages)
            final_content = response.get("message", {}).get("content", "")
        except Exception as e:
            logger.error(f"Error calling Ollama: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    return {
        "id": f"chatcmpl-{uuid.uuid4()}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": request.model,
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": final_content,
                },
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": -1,
            "completion_tokens": -1,
            "total_tokens": -1,
        },
    }

@router.post("/v1/completions")
async def completions(request: CompletionRequest):
    logger.info(f"Received completion request for model: {request.model}")
    try:
        response = await ollama_client.generate(model=request.model, prompt=request.prompt)
        return {
            "id": f"cmpl-{uuid.uuid4()}",
            "object": "text_completion",
            "created": int(time.time()),
            "model": request.model,
            "choices": [
                {
                    "text": response.get("response", ""),
                    "index": 0,
                    "logprobs": None,
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": -1,
                "completion_tokens": -1,
                "total_tokens": -1,
            },
        }
    except Exception as e:
        logger.error(f"Error calling Ollama: {e}")
        raise HTTPException(status_code=500, detail=str(e))
