"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings. Secrets must be supplied through environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Iran Stock Intelligence"
    environment: str = "development"
    database_url: str = "sqlite:///data/database/iran_stock_intelligence.db"
    log_level: str = "INFO"


settings = Settings()
