import re
import json
import logging

logger = logging.getLogger(__name__)

def parse_react_output(text: str):
    """
    Parses the model output for THOUGHT, ACTION, ARGS, or FINAL.
    """
    # Try to find THOUGHT
    thought_match = re.search(r"THOUGHT:\s*(.*?)(?=\s*ACTION:|\s*FINAL:|$)", text, re.DOTALL | re.IGNORECASE)
    thought = thought_match.group(1).strip() if thought_match else ""

    # Try to find ACTION and ARGS
    action_match = re.search(r"ACTION:\s*(\w+)", text, re.IGNORECASE)

    # More robust ARGS matching for nested JSON
    args_str = ""
    args_start_idx = text.find("ARGS:")
    if args_start_idx != -1:
        # Look for the first '{' after 'ARGS:'
        json_start = text.find("{", args_start_idx)
        # Find the matching closing brace (simple version: last '}' in the text)
        # This is generally safe for ReAct as ACTION/ARGS is usually the end of a turn
        json_end = text.rfind("}")
        if json_start != -1 and json_end != -1 and json_end > json_start:
            args_str = text[json_start:json_end+1]

    # Try to find FINAL
    final_match = re.search(r"FINAL:\s*(.*)", text, re.DOTALL | re.IGNORECASE)

    if action_match:
        action = action_match.group(1).strip()
        if not args_str:
            args_str = "{}"
        try:
            args = json.loads(args_str)
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse ARGS as JSON: {args_str}")
            args = args_str # Return as string if it's not valid JSON
        return {
            "type": "action",
            "thought": thought,
            "action": action,
            "args": args
        }

    if final_match:
        return {
            "type": "final",
            "thought": thought,
            "content": final_match.group(1).strip()
        }

    # Fallback: if it doesn't match the format but has content
    if text.strip():
        # If the model didn't use the format, we might want to treat it as final
        # or ask it to follow the format. For now, let's treat as final if no ACTION.
        return {
            "type": "final",
            "thought": thought,
            "content": text.strip()
        }

    return {
        "type": "incomplete",
        "thought": thought,
        "content": "No clear action or final response found."
    }
