from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ENV: str = "dev"
    DATABASE_URL: str

    # M-PESA Daraja API Configuration
    MPESA_CONSUMER_KEY: str = ""
    MPESA_CONSUMER_SECRET: str = ""
    MPESA_BUSINESS_SHORTCODE: str = "174379"  # Sandbox default
    MPESA_PASSKEY: str = ""
    MPESA_ENVIRONMENT: str = "sandbox"  # sandbox | production
    MPESA_CALLBACK_URL: str = "https://your-domain.com/v1/webhooks/mpesa/stk"
    
    # M-PESA API URLs
    MPESA_OAUTH_URL: str = "https://sandbox.safaricom.co.ke/oauth/v1/generate"
    MPESA_STK_PUSH_URL: str = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"

settings = Settings()

