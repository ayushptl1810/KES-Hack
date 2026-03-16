from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    DEBUG: bool = False
    DEVICE: str = "cpu"
    LOG_LEVEL: str = "INFO"

    # Twilio Settings
    TWILIO_AUTH_TOKEN: str = "your_twilio_auth_token_here"
    TWILIO_ACCOUNT_SID: str = "your_twilio_account_sid_here"
    TWILIO_PHONE_NUMBER: str = "your_twilio_phone_number_here"
    TWILIO_VALIDATE_SIGNATURES: bool = True

    # PhishTank Settings
    PHISHTANK_API_KEY: str | None = None

    # MongoDB Settings
    MONGO_CONNECTION_STRING: str | None = None

    class Config:
        env_file = ".env"

settings = Settings()
