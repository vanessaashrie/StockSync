"""Application settings loaded from environment variables via Pydantic."""

from functools import lru_cache
import importlib.util
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _preferred_postgres_driver() -> str:
    """Use psycopg when its native library loads cleanly; fall back to pure-Python pg8000."""
    if importlib.util.find_spec("psycopg") is not None:
        try:
            import psycopg  # noqa: F401

            return "psycopg"
        except Exception:
            pass
    return "pg8000"


class Settings(BaseSettings):
    """Central configuration for the StockSync FastAPI backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "StockSync API"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/stocksync",
        description="PostgreSQL connection string.",
    )
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=10, ge=0, le=100)
    db_pool_pre_ping: bool = True

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    # External integration placeholders (configured in later milestones)
    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    supabase_jwt_secret: str | None = None
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    groq_timeout_seconds: int = Field(default=25, ge=5, le=120)
    assistant_max_tool_calls: int = Field(default=5, ge=1, le=10)
    assistant_max_history_messages: int = Field(default=20, ge=2, le=50)
    whatsapp_verify_token: str | None = None
    whatsapp_app_secret: str | None = None

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Support comma-separated CORS_ORIGINS env strings as well as JSON lists."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def sqlalchemy_database_url(self) -> str:
        """Normalize PostgreSQL URLs to an available DBAPI driver (psycopg or pg8000)."""
        url = self.database_url.strip()
        driver = _preferred_postgres_driver()
        if url.startswith("postgres://"):
            return f"postgresql+{driver}://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return f"postgresql+{driver}://" + url[len("postgresql://") :]
        if url.startswith("postgresql+psycopg://") and driver != "psycopg":
            return f"postgresql+{driver}://" + url[len("postgresql+psycopg://") :]
        return url


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance so env parsing happens once per process."""
    return Settings()
