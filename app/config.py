import os
import yaml
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434")
    PORT: int = Field(default=3333)
    HOST: str = Field(default="0.0.0.0")
    DEFAULT_MODEL: str = Field(default="deepseek-coder:6.7b")
    MAX_ITERATIONS: int = Field(default=10)

    ENABLE_SHELL: bool = Field(default=False)
    WORKSPACE_DIR: str = Field(default="./workspace")

    ALLOWED_TOOLS: List[str] = Field(default=["shell", "read_file", "write_file", "list_dir"])

    @classmethod
    def load(cls):
        # Load from env first
        settings = cls()

        # Override with yaml if exists
        if os.path.exists("config.yaml"):
            with open("config.yaml", "r") as f:
                yaml_data = yaml.safe_load(f)
                if yaml_data:
                    for key, value in yaml_data.items():
                        upper_key = key.upper()
                        if hasattr(settings, upper_key):
                            setattr(settings, upper_key, value)

        # Ensure workspace exists
        if not os.path.exists(settings.WORKSPACE_DIR):
            os.makedirs(settings.WORKSPACE_DIR, exist_ok=True)

        return settings

settings = Settings.load()
