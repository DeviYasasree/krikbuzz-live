from functools import lru_cache
from typing import List, Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded strictly from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    env: str = "development"
    port: int = 8000
    frontend_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database
    mongodb_uri: str = ""
    mongodb_db_name: str = "krikbuzz_live"
    db_mode: Literal["auto", "mongo", "memory"] = "auto"

    # Optional Redis for horizontal WebSocket scaling & distributed rate limiting
    redis_url: str = ""

    # Auth
    jwt_secret: str = "dev-only-insecure-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    # Secure Admin Bootstrap (never hardcode a password!)
    admin_email: str = ""
    admin_password: str = ""
    admin_name: str = "Match Admin"

    # Demo match simulator
    demo_match_id: str = "demo"
    demo_ball_interval_seconds: float = 3.0
    demo_simulator_enabled: bool = True

    # AI Provider
    ai_provider: Literal["gemini", "fallback"] = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Chat rate limit
    chat_rate_limit_max: int = 5
    chat_rate_limit_window_seconds: int = 10

    @property
    def cors_origins(self) -> List[str]:
        origins = [o.strip() for o in self.frontend_origins.split(",") if o.strip()]
        return origins or ["http://localhost:5173"]

    @property
    def is_production(self) -> bool:
        return self.env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
