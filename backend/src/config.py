from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 7860  # HF Spaces default port
    DEBUG: bool = False
    DEVICE: str = "cpu"
    LOAD_DEEPFAKE_MODELS: bool = True
    LOG_LEVEL: str = "INFO"

    # CORS — comma-separated origins (set via env var for production)
    CORS_ORIGINS: str = "chrome-extension://*,http://localhost:5173,http://localhost:7860,https://wingineers.vercel.app"

    # Groq LLM Settings (OpenAI-compatible API)
    GROQ_API_KEY: str = ""
    GROQ_BACKUP_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-20b"

    # Legacy aliases — kept so existing env vars still work
    FEATHERLESS_API_KEY: str = ""
    FEATHERLESS_MODEL: str = ""

    # Twilio Settings
    TWILIO_AUTH_TOKEN: str = "your_twilio_auth_token_here"
    TWILIO_ACCOUNT_SID: str = "your_twilio_account_sid_here"
    TWILIO_PHONE_NUMBER: str = "your_twilio_phone_number_here"
    TWILIO_WHATSAPP_NUMBER: str | None = None
    ALERT_RECIPIENT_NUMBER: str | None = None
    TWILIO_VALIDATE_SIGNATURES: bool = True
    # Browser stand-in for Twilio (/dashboard/simulator). Fake numbers only, sends nothing.
    ENABLE_PHONE_SIMULATOR: bool = True

    # Sign-in. AUTH_SECRET keeps sessions across restarts. ALLOWED_EMAILS
    # (comma-separated) limits who can sign in; empty lets anyone register.
    AUTH_SECRET: str = ""
    ALLOWED_EMAILS: str = ""
    GOOGLE_CLIENT_ID: str = ""

    # PhishTank Settings
    PHISHTANK_API_KEY: str | None = None

    # MongoDB Settings
    MONGO_CONNECTION_STRING: str | None = None

    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }

settings = Settings()
