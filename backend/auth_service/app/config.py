from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # .../auth_service
ENV_PATH = BASE_DIR / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
        # Prefer environment variables over file (env_file in docker-compose sets env vars)
        env_ignore_empty=True,
    )

    ENV: str = "dev"
    DATABASE_URL: str

    AUTH_STATE_SECRET: str
    FERNET_KEY: str
    INTERNAL_API_KEY: str

    INTUIT_CLIENT_ID: str
    INTUIT_CLIENT_SECRET: str
    INTUIT_REDIRECT_URI: str

    INTUIT_DISCOVERY_URL: str = "https://developer.api.intuit.com/.well-known/openid_configuration"

settings = Settings()
