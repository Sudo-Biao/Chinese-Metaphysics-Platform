"""
Application configuration — reads from environment / .env file.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env:   str = "development"
    app_host:  str = "127.0.0.1"
    app_port:  int = 8888
    app_debug: bool = True
    auth_required: bool = True
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    deepseek_api_key:  str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model:    str = "deepseek-flash"
    # Separate deep reading/review from intake and ordinary language utilities.
    # Explicit environment overrides remain available; no browser key/model override.
    deepseek_agent_model: str = "deepseek-v4-pro"
    deepseek_agent_reasoning: bool = True

    @property
    def allowed_cors_origins(self) -> list[str]:
        """Explicit browser origins; wildcards are intentionally rejected."""
        origins = [item.strip().rstrip("/") for item in self.cors_origins.split(",") if item.strip()]
        return [item for item in origins if item != "*"]


settings = Settings()
