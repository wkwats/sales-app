from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # catalog_service/
ENV_PATH = BASE_DIR / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ENV: str = "dev"
    DATABASE_URL: str

    AUTH_SERVICE_URL: str
    AUTH_SERVICE_INTERNAL_KEY: str

    QBO_BASE_URL: str = "https://quickbooks.api.intuit.com"

settings = Settings()
