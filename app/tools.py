import os
import asyncio
import logging
from starlette.concurrency import run_in_threadpool
from .config import settings

logger = logging.getLogger(__name__)

def safe_path(path: str) -> str:
    """Ensure the path is within the workspace directory and prevent path traversal."""
    abs_workspace = os.path.abspath(settings.WORKSPACE_DIR)
    # Join and then get real path to resolve .. etc
    target_path = os.path.join(abs_workspace, path)
    abs_target = os.path.abspath(target_path)

    if not abs_target.startswith(abs_workspace):
        raise ValueError(f"Access denied: Path '{path}' is outside workspace.")
    return abs_target

async def list_dir(path: str = "."):
    def _list_dir():
        target_path = safe_path(path)
        if not os.path.exists(target_path):
            return f"Error: Path '{path}' does not exist."
        if not os.path.isdir(target_path):
            return f"Error: Path '{path}' is not a directory."
        items = os.listdir(target_path)
        return "\n".join(items) if items else "(Empty directory)"

    try:
        return await run_in_threadpool(_list_dir)
    except Exception as e:
        return f"Error: {str(e)}"

async def read_file(path: str):
    def _read_file():
        target_path = safe_path(path)
        if not os.path.exists(target_path):
            return f"Error: File '{path}' does not exist."
        if not os.path.isfile(target_path):
            return f"Error: Path '{path}' is not a file."
        with open(target_path, "r", encoding="utf-8") as f:
            return f.read()

    try:
        return await run_in_threadpool(_read_file)
    except Exception as e:
        return f"Error: {str(e)}"

async def write_file(path: str, content: str):
    def _write_file():
        target_path = safe_path(path)
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"File written successfully to {path}"

    try:
        return await run_in_threadpool(_write_file)
    except Exception as e:
        return f"Error: {str(e)}"

async def shell(command: str):
    if not settings.ENABLE_SHELL:
        return "Error: Shell command execution is disabled in configuration."

    try:
        # Run in workspace directory using asyncio subprocess for non-blocking execution
        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=os.path.abspath(settings.WORKSPACE_DIR)
        )

        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
            output = stdout.decode().strip()
            error_output = stderr.decode().strip()

            if error_output:
                output += f"\nSTDERR: {error_output}"
            return output or "(Command executed with no output)"
        except asyncio.TimeoutExpired:
            proc.kill()
            return "Error: Command timed out after 60 seconds."

    except Exception as e:
        return f"Error: {str(e)}"

TOOL_MAP = {
    "list_dir": list_dir,
    "read_file": read_file,
    "write_file": write_file,
    "shell": shell
}

async def execute_tool(name: str, args: dict):
    logger.info(f"Executing tool: {name} with args: {args}")
    if name not in TOOL_MAP:
        return f"Error: Tool '{name}' not found."

    if name not in settings.ALLOWED_TOOLS:
        return f"Error: Tool '{name}' is not in the allowed list."

    try:
        # Handle cases where args might be a string (if parser failed to JSONify)
        if isinstance(args, str):
            return f"Error: Arguments for tool '{name}' must be a JSON object, but got string: {args}"

        return await TOOL_MAP[name](**args)
    except TypeError as e:
        return f"Error: Invalid arguments for tool '{name}': {str(e)}"
    except Exception as e:
        logger.error(f"Tool execution error: {e}")
        return f"Error executing tool '{name}': {str(e)}"
