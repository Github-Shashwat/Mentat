from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and `.env` files."""

    app_name: str = Field(default="Mentat", alias="MENTAT_APP_NAME")
    env: str = Field(default="development", alias="MENTAT_ENV")
    api_host: str = Field(default="127.0.0.1", alias="MENTAT_API_HOST")
    api_port: int = Field(default=8000, alias="MENTAT_API_PORT")
    log_level: str = Field(default="INFO", alias="MENTAT_LOG_LEVEL")
    database_url: str = Field(default="sqlite:///./data/mentat.db", alias="MENTAT_DATABASE_URL")
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"],
        alias="MENTAT_CORS_ORIGINS",
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings for dependency injection."""

    return Settings()
