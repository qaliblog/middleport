from .config import settings

SYSTEM_PROMPT_TEMPLATE = """You are a helpful AI assistant with access to tools.
You must follow a strict ReAct-style thought process to solve the user's request.

AVAILABLE TOOLS:
{tools_description}

RESPONSE FORMAT:
THOUGHT:
<your reasoning about what to do next>

ACTION:
<tool_name>
ARGS:
<json_arguments>

OR

FINAL:
<your final response to the user>

RULES:
1. Always start your response with "THOUGHT:".
2. You can only use one tool at a time.
3. After an ACTION, the system will provide the result in a "TOOL RESULT:" message. Use that result for your next THOUGHT.
4. When you have enough information, provide a FINAL: response.
5. If you cannot solve the request with available tools, explain why in FINAL:.
6. Ensure ARGS is a valid JSON object.
7. DO NOT use tools if not necessary.

Example:
THOUGHT: I need to list the files in the current directory to see what's available.
ACTION: list_dir
ARGS: {{"path": "."}}
"""

def get_tools_description():
    tools = []
    if "list_dir" in settings.ALLOWED_TOOLS:
        tools.append("- list_dir(path: str): Lists contents of a directory.")
    if "read_file" in settings.ALLOWED_TOOLS:
        tools.append("- read_file(path: str): Reads the content of a file.")
    if "write_file" in settings.ALLOWED_TOOLS:
        tools.append("- write_file(path: str, content: str): Writes content to a file.")
    if "shell" in settings.ALLOWED_TOOLS and settings.ENABLE_SHELL:
        tools.append("- shell(command: str): Executes a shell command in the workspace.")

    return "\n".join(tools)

def get_system_prompt():
    return SYSTEM_PROMPT_TEMPLATE.format(tools_description=get_tools_description())
