import logging
from typing import List, Dict, Any
from .ollama_client import ollama_client
from .parser import parse_react_output
from .tools import execute_tool
from .config import settings
from .prompt import get_system_prompt

logger = logging.getLogger(__name__)

async def run_agent_loop(model: str, messages: List[Dict[str, str]], max_iterations: int = settings.MAX_ITERATIONS):
    """
    Orchestrates the ReAct cycle: Call LLM -> Parse -> Execute Tool -> Repeat.
    """
    # Clone messages to avoid modifying the original list in place if needed,
    # but here we actually want to keep the history for the conversation.
    msgs = list(messages)

    # Ensure our system prompt is present to enforce ReAct format
    system_prompt = get_system_prompt()

    # Check if system prompt already exists
    system_idx = -1
    for i, m in enumerate(msgs):
        if m["role"] == "system":
            system_idx = i
            break

    if system_idx == -1:
        msgs.insert(0, {"role": "system", "content": system_prompt})
    else:
        # Append our instructions to existing system prompt
        msgs[system_idx]["content"] = msgs[system_idx]["content"] + "\n\n" + system_prompt

    iterations = 0

    while iterations < max_iterations:
        iterations += 1
        logger.info(f"Iteration {iterations}/{max_iterations} for model {model}")

        try:
            response = await ollama_client.chat(model=model, messages=msgs)
            assistant_message = response.get("message", {}).get("content", "")

            if not assistant_message:
                logger.warning("Empty response from Ollama")
                return "Error: Empty response from model.", msgs

            msgs.append({"role": "assistant", "content": assistant_message})

            parsed = parse_react_output(assistant_message)
            logger.info(f"Parsed response type: {parsed['type']}")

            if parsed["type"] == "final":
                return parsed["content"], msgs

            if parsed["type"] == "action":
                tool_name = parsed["action"]
                tool_args = parsed["args"]

                logger.info(f"Executing tool '{tool_name}'")
                result = await execute_tool(tool_name, tool_args)

                msgs.append({"role": "user", "content": f"TOOL RESULT: {result}"})
                # Loop continues to next iteration with the tool result
                continue

            if parsed["type"] == "incomplete":
                # Nudge the model to follow the format if it didn't
                msgs.append({"role": "user", "content": "Please continue using the format: THOUGHT: <reasoning> then ACTION: <tool_name> ARGS: <json> OR FINAL: <response>"})
                continue

        except Exception as e:
            logger.error(f"Error in agent loop: {e}")
            return f"Error encountered: {str(e)}", msgs

    return "Error: Maximum iterations reached without a final response.", msgs
