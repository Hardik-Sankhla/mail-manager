"""Unit tests for configuration system."""

from mail_assistant.config import Settings


class TestSettings:
    """Test application settings loading and validation."""

    def test_default_settings(self):
        """Settings should have sensible defaults."""
        settings = Settings()
        assert settings.api_host == "127.0.0.1"
        assert settings.api_port == 8000
        assert settings.log_level == "INFO"
        assert settings.classification_batch_size == 20
        assert settings.action_batch_size == 50
        assert settings.sync_interval_seconds == 120

    def test_database_url_default(self):
        """Default database URL uses asyncpg."""
        settings = Settings()
        assert "asyncpg" in settings.database_url

    def test_database_url_sync(self):
        """Sync URL strips the async driver."""
        settings = Settings()
        sync_url = settings.database_url_sync
        assert "asyncpg" not in sync_url
        assert "postgresql" in sync_url

    def test_gmail_scopes_are_minimal(self):
        """Only minimal scopes should be requested — no delete or send."""
        settings = Settings()
        scopes = settings.gmail_scopes
        assert "https://www.googleapis.com/auth/gmail.readonly" in scopes
        assert "https://www.googleapis.com/auth/gmail.modify" in scopes

        # CRITICAL: these dangerous scopes must NEVER be in defaults
        dangerous_scopes = [
            "https://mail.google.com/",
            "https://www.googleapis.com/auth/gmail.send",
            "https://www.googleapis.com/auth/gmail.compose",
        ]
        for scope in dangerous_scopes:
            assert scope not in scopes, f"Dangerous scope {scope} found in defaults!"

    def test_gmail_token_path_expansion(self):
        """Token path should expand ~ to user home."""
        settings = Settings(gmail_token_dir="~/.mail-assistant/tokens")
        path = settings.gmail_token_path
        assert "~" not in str(path)

    def test_settings_from_env(self, monkeypatch):
        """Settings should load from environment variables."""
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")
        monkeypatch.setenv("API_PORT", "9000")
        monkeypatch.setenv("CLASSIFICATION_BATCH_SIZE", "50")

        settings = Settings()
        assert settings.log_level == "DEBUG"
        assert settings.api_port == 9000
        assert settings.classification_batch_size == 50
