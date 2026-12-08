from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    app_name: str = "NeuroRoute"
    environment: str = "development"
    api_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:3000"
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    database_url: str = f"sqlite:///{(BACKEND_DIR / 'neuroroute.db').as_posix()}"

    # Supabase config (service_role key is strictly backend-only)
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""

    # JWT config
    jwt_secret_key: str = "dev-only-neuroroute-secret-change-in-production-32bytes"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 14

    # Default admin bootstrap (optional; only created when both are non-empty)
    default_admin_email: str | None = "admin@neuroroute.ai"
    default_admin_name: str = "NeuroRoute Admin"
    default_admin_password: str | None = "NeuroRouteAdmin123!"

    # Provider config
    neuroroute_provider_mode: str = "mock"  # "mock" | "live"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_small_model: str = "gpt-4o-mini"
    openai_reasoning_model: str = "o3-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    provider_timeout_seconds: float = 15.0
    provider_max_retries: int = 1

    # Defaults for budget & online learning
    default_total_budget: Decimal = Decimal("100.000000")
    default_daily_budget: Decimal = Decimal("25.000000")
    default_currency: str = "USD"
    default_checkpoint_interval: int = 25

    # Storage & security controls
    upload_dir: Path = BACKEND_DIR / "uploads"
    datasets_dir: Path = PROJECT_ROOT / "experiments" / "datasets"
    max_upload_size_mb: int = 50
    max_request_body_bytes: int = 2 * 1024 * 1024
    allowed_upload_extensions: set[str] = {".csv", ".xlsx"}
    rate_limit_per_minute: int = 240
    prompt_retention_mode: str = "hash_only"  # "hash_only" | "redacted"

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    cfg = Settings()
    cfg.upload_dir.mkdir(parents=True, exist_ok=True)
    return cfg


settings = get_settings()
