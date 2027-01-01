"""Settings, read from environment variables or the .env file."""

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "llama3.2"
    # SecretStr prints as ********** so the key cannot leak into logs.
    llm_api_key: SecretStr = SecretStr("")
    llm_timeout_seconds: float = 60
