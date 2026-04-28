from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_key: str
    github_token: str
    github_repo: str
    backend_url: str = "http://localhost:8000"
    max_worker_retries: int = 3

    model_config = SettingsConfigDict(
        env_file=[".env", "../.env"],  # works from backend/ or project root
        env_file_encoding="utf-8",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
