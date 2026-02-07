# ToolCall Middleware for Ollama

A lightweight, production-ready middleware that brings tool-calling capabilities to local LLMs (like DeepSeek-Coder, LLaMA 3.1, etc.) that do not natively support it. It exposes an OpenAI-compatible API, allowing you to use existing agents (OpenHands, Continue, LangChain) with fully local models.

## Why this exists
Many powerful small models (1B-7B) don't have native tool-calling support. This project uses the ReAct (Reasoning and Acting) pattern to wrap these models, parsing their text output to execute real tools and feeding the results back, creating a seamless agentic experience.

## Architecture

```text
[ Agent (OpenHands/Continue) ]
           |
           | (OpenAI API: /v1/chat/completions)
           v
[ ToolCall Middleware (FastAPI) ]
           |
           |--- [ ReAct Loop ] <-----------------------|
           |    1. Inject ReAct System Prompt          |
           |    2. Call Ollama (Chat API)              |
           |    3. Parse THOUGHT/ACTION/FINAL          |
           |    4. If ACTION: Execute Tool --------|   |
           |    5. Append Tool Result -------------|---|
           |    6. If FINAL: Return to Agent
           |
           v
[ Ollama (Local LLM) ]
```

## Supported Models
- deepseek-coder:1.3b
- deepseek-coder:6.7b
- llama3.1
- And most other general-purpose models via Ollama.

## Features
- **OpenAI-Compatible**: Drop-in replacement for OpenAI API.
- **ReAct Implementation**: Robust parsing of thought, action, and final response.
- **Built-in Tools**:
  - `shell`: Run shell commands (sandboxed to workspace).
  - `read_file`, `write_file`, `list_dir`: File system operations.
- **Safety**: Path traversal protection and configurable tool enablement.
- **Async & Lightweight**: Built with FastAPI and httpx for high performance.

## Setup

### Prerequisites
1. [Ollama](https://ollama.com/) installed and running.
2. Python 3.10+.

### Installation
1. Clone the repository.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. (Optional) Create a `.env` or `config.yaml` file.

### Running the Server
```bash
python -m app.main
```
Default port is `3333`.

## Configuration
You can configure the middleware via environment variables or a `config.yaml` file.

| Variable | Default | Description |
|----------|---------|-------------|
| OLLAMA_BASE_URL | http://localhost:11434 | URL of your Ollama server |
| PORT | 3333 | Middleware server port |
| ENABLE_SHELL | False | Enable/Disable the shell tool |
| WORKSPACE_DIR | ./workspace | Directory where tools are allowed to operate |
| MAX_ITERATIONS | 10 | Max ReAct loops per request |

## Connecting OpenHands
In OpenHands settings, set:
- **LLM Model**: `ollama/deepseek-coder:6.7b` (or your preferred model)
- **API Key**: `none`
- **Base URL**: `http://localhost:3333/v1`

## Example Usage (cURL)

```bash
curl http://localhost:3333/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek-coder:6.7b",
    "messages": [
      {"role": "user", "content": "What files are in the current directory?"}
    ],
    "tools": [{"type": "function", "function": {"name": "list_dir"}}]
  }'
```

## Safety
- All file operations are restricted to the `WORKSPACE_DIR`.
- `shell` tool is disabled by default and requires `ENABLE_SHELL=True`.
- It is recommended to run this middleware in a containerized environment for maximum security.

## License
MIT
