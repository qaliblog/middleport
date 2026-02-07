import pytest
import os
import asyncio
from app.parser import parse_react_output
from app.tools import safe_path, execute_tool
from app.config import settings

def test_parser_action():
    text = """
    THOUGHT: I need to list the files.
    ACTION: list_dir
    ARGS: {"path": "."}
    """
    result = parse_react_output(text)
    assert result["type"] == "action"
    assert result["action"] == "list_dir"
    assert result["args"] == {"path": "."}
    assert "list the files" in result["thought"]

def test_parser_nested_json():
    # Simulate what a model would output with escaped quotes inside a JSON string
    text = 'ACTION: write_file\nARGS: {"path": "script.py", "content": "def hello():\\n    return {\\"status\\": \\"ok\\"}"}'
    result = parse_react_output(text)
    assert result["type"] == "action"
    assert result["args"]["path"] == "script.py"
    assert "return {\"status\": \"ok\"}" in result["args"]["content"]

def test_parser_final():
    text = """
    THOUGHT: I have all the info.
    FINAL: The task is complete.
    """
    result = parse_react_output(text)
    assert result["type"] == "final"
    assert result["content"] == "The task is complete."

def test_safe_path():
    settings.WORKSPACE_DIR = "./test_workspace"
    if not os.path.exists(settings.WORKSPACE_DIR):
        os.makedirs(settings.WORKSPACE_DIR)

    # Valid path
    path = safe_path("file.txt")
    assert path.endswith("test_workspace/file.txt")

    # Path traversal attempt
    with pytest.raises(ValueError):
        safe_path("../secret.txt")

@pytest.mark.asyncio
async def test_execute_tool_list_dir():
    settings.WORKSPACE_DIR = "./test_workspace"
    os.makedirs(settings.WORKSPACE_DIR, exist_ok=True)
    with open("./test_workspace/test.txt", "w") as f:
        f.write("hello")

    result = await execute_tool("list_dir", {"path": "."})
    assert "test.txt" in result

@pytest.mark.asyncio
async def test_execute_tool_write_read():
    settings.WORKSPACE_DIR = "./test_workspace"
    os.makedirs(settings.WORKSPACE_DIR, exist_ok=True)

    await execute_tool("write_file", {"path": "hello.txt", "content": "world"})
    result = await execute_tool("read_file", {"path": "hello.txt"})
    assert result == "world"

if __name__ == "__main__":
    # Manually run some tests if pytest is not available
    print("Testing parser...")
    test_parser_action()
    test_parser_final()
    print("Parser tests passed!")
