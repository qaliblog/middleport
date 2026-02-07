import uvicorn
import logging
from fastapi import FastAPI
from app.api import router
from app.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ToolCall Middleware",
    description="OpenAI-compatible middleware for tool-calling with Ollama models",
    version="0.1.0"
)

app.include_router(router)

@app.get("/health")
async def health():
    return {"status": "ok"}

def main():
    logger.info(f"Starting ToolCall Middleware on {settings.HOST}:{settings.PORT}")
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)

if __name__ == "__main__":
    main()
