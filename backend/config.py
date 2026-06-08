from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_key: str
    github_token: str
    github_repo: str
    gemini_model: str = "gemini-2.5-flash"
    backend_url: str = "http://localhost:8000"
    max_worker_retries: int = 3
    rag_enabled: bool = True
    rag_data_dir: str = "data"
    rag_chroma_dir: str = "data/chroma_db"
    rag_collection_name: str = "org_knowledge"
    rag_k: int = 4

    model_config = SettingsConfigDict(
        env_file=[".env", "../.env"],
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
