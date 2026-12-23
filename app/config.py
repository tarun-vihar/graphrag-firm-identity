from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "local"
    log_level: str = "INFO"
    graph_backend: str = "memory"
    vector_backend: str = "memory"
    llm_provider: str = "deterministic"
    embedding_provider: str = "deterministic"
    max_chunk_tokens: int = 180
    review_match_threshold: float = 0.90
    review_uncertain_threshold: float = 0.65
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
