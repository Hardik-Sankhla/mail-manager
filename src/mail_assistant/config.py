"""Application configuration — loaded from environment variables and .env file.

All settings are validated at startup via Pydantic Settings.
Secrets are never logged or exposed in error messages.
"""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file.

    Settings are validated at startup. Missing required values will cause
    a clear error rather than a silent misconfiguration.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Database ──────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://mailagent:mailagent@localhost:5432/mailagent"

    # Synchronous URL for Alembic migrations
    @property
    def database_url_sync(self) -> str:
        return self.database_url.replace("+asyncpg", "")

    # ── Redis ─────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── Gmail OAuth ───────────────────────────────────────────
    gmail_client_secrets_path: str = "client_secrets.json"
    gmail_token_dir: str = "~/.mail-assistant/tokens"

    gmail_scopes: list[str] = Field(
        default=[
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.modify",
            "https://www.googleapis.com/auth/gmail.labels",
        ],
        description="OAuth scopes requested from Gmail. Minimum necessary.",
    )

    # ── Gemini AI ─────────────────────────────────────────────
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.8-flash"
    gemini_fallback_model: str = "gemini-3.5-flash-lite"
    gemini_temperature: float = 0.1
    gemini_max_output_tokens: int = 2048
    gemini_rpm_limit: int = 10
    gemini_tpm_limit: int = 200_000
    gemini_rpd_limit: int = 1500

    # ── Security ──────────────────────────────────────────────
    encryption_key: SecretStr | None = None

    # ── Application ───────────────────────────────────────────
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    # Sync
    sync_interval_seconds: int = 120
    sync_page_size: int = 100
    sync_batch_size: int = 10

    # Classification
    classification_batch_size: int = 20
    daily_token_budget: int = 0  # 0 = unlimited

    # Actions
    action_batch_size: int = 50
    max_actions_per_minute: int = 30

    # Rate limiting
    gmail_quota_units_per_minute: int = 5000  # conservative buffer below 6000

    @property
    def gmail_token_path(self) -> Path:
        return Path(self.gmail_token_dir).expanduser()


# Singleton instance — import and use this
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get the application settings singleton.

    Creates the Settings instance on first call, loading from
    environment variables and .env file.
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
