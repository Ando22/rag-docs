from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]
ROOT_ENV_FILE = ROOT_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="DOCSRAG_",
        extra="ignore",
    )

    app_name: str = "docsrag"
    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_cors_origins: str = "http://localhost:3000"

    openai_api_key: str = Field(default="", validation_alias="OPENAI_API_KEY")
    llm_provider: str = "openai"
    openai_embedding_model: str = Field(
        default="text-embedding-3-small",
        validation_alias="DOCSRAG_EMBEDDING_MODEL",
    )
    openai_llm_model: str = Field(
        default="gpt-4o-mini",
        validation_alias="DOCSRAG_LLM_MODEL",
    )
    embedding_provider: str = "openai"
    api_url: str = "http://localhost:8000"

    chroma_persist_directory: Path = ROOT_DIR / ".chroma"
    data_directory: Path = ROOT_DIR / ".data"
    database_url: str = f"sqlite:///{(ROOT_DIR / '.data' / 'docsrag.db').as_posix()}"

    default_top_k: int = 5
    crawl_max_pages: int = 100
    crawl_timeout_seconds: int = 15
    crawl_concurrency: int = 5
    use_playwright: bool = False
    embedding_batch_max_items: int = 64
    embedding_batch_max_tokens: int = 12000


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.chroma_persist_directory.mkdir(parents=True, exist_ok=True)
    settings.data_directory.mkdir(parents=True, exist_ok=True)
    return settings
