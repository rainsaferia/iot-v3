from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "ZORIVA IoT AI Harness"
    app_version: str = "0.1.0"
    log_level: str = "INFO"

    database_url: str = (
        "postgresql+asyncpg://zoriva:zoriva_dev_password_change_me@db:5432/zoriva_iot"
    )

    jwt_secret: str = Field(
        default="dev-only-change-this-to-a-64-char-random-secret-key-in-production"
    )
    encryption_key: str = Field(default="dev-only-change-me-fernet-key")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    cors_origins: str = "http://localhost:3000"

    mqtt_host: str = "mqtt"
    mqtt_port: int = 1883

    llm_provider: str = "mock"
    llm_model: str = "gpt-4o-mini"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "llama3.1"
    llm_timeout_seconds: int = 60
    llm_temperature: float = 0.2

    max_agent_iterations: int = 5
    max_tool_calls: int = 10
    max_agent_handoffs: int = 3
    agent_timeout_seconds: int = 60
    tool_read_timeout_seconds: int = 20
    tool_write_timeout_seconds: int = 30
    approval_expiration_minutes: int = 15

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
