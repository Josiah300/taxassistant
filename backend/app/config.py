from pathlib import Path

from pydantic_settings import BaseSettings

# Resolve .env from project root (one level up from backend/)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_ENV_FILE = _PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    llm_provider: str = "gemini"  # "gemini" or "openai"
    gemini_api_key: str = ""
    openai_api_key: str = ""
    pinecone_api_key: str = ""
    pinecone_index: str = "taxprov1"
    tavily_api_key: str = ""  # For web search - optional
    enable_web_search: bool = False  # Enable/disable web search to control credit usage
    frontend_url: str = "http://localhost:3000"
    data_path: str = str(_PROJECT_ROOT / "data_bank" / "nigerian_tax_data")
    api_key: str = ""  # Set to protect endpoints; empty = no auth required

    model_config = {"env_file": str(_ENV_FILE), "env_file_encoding": "utf-8"}


settings = Settings()
