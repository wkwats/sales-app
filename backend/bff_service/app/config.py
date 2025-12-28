from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Public
    ENV: str = "dev"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Internal services
    AUTH_SERVICE_URL: str = "http://127.0.0.1:8001"
    CATALOG_SERVICE_URL: str = "http://127.0.0.1:8002"
    SALES_SERVICE_URL: str = "http://127.0.0.1:8003"
    CUSTOMER_SERVICE_URL: str = "http://127.0.0.1:8004"
    PAYMENT_SERVICE_URL: str = "http://127.0.0.1:8005"

    # Required to call /internal/* on auth_service
    INTERNAL_API_KEY: str = "changeme"

settings = Settings()
