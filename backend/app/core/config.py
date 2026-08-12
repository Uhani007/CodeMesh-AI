from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg2://codemesh:codemesh@localhost:5432/codemesh"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    cors_origins: str = "http://localhost:3000"
    # AI code summarization (optional). If ai_api_key is empty a local
    # heuristic provider is used so the feature works without any secret.
    ai_api_key: str = ""
    ai_model: str = "qwen2.5-coder:7b"
    ai_base_url: str = "http://127.0.0.1:11434/api/chat"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
