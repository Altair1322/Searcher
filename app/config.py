from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.paths import default_database_url, env_file_path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(env_file_path()),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = default_database_url()
    secret_key: str = "dev-change-me"
    omdb_api_key: str = ""
    token_expire_minutes: int = 60 * 24 * 7
    host: str = "127.0.0.1"
    port: int = 8765


@lru_cache
def get_settings() -> Settings:
    return Settings()
