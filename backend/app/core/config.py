from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Налаштування застосунку. Значення беруться зі змінних середовища або файлу .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "StockFlow"
    database_url: str = "postgresql+psycopg://stockflow:stockflow@localhost:5432/stockflow"

    jwt_secret: str = "change-me-in-production-0123456789abcdef"
    access_ttl_min: int = 15
    refresh_ttl_days: int = 7

    db_pool_size: int = 10
    db_max_overflow: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()
