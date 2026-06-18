from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "ANTREP AI Engagement Engine"
    VERSION: str = "1.0.0"
    
    # Database
    DATABASE_URL: str = "sqlite:///./engagement.db"
    
    # Email Provider (simulation, sendgrid, mailgun, ses, etc.)
    EMAIL_PROVIDER: str = "simulation"
    
    # API Keys (Placeholders for real providers)
    SENDGRID_API_KEY: Optional[str] = None
    MAILGUN_API_KEY: Optional[str] = None
    MAILGUN_DOMAIN: Optional[str] = None
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: Optional[str] = None

    # Resend
    RESEND_API_KEY: Optional[str] = None
    RESEND_FROM_EMAIL: str = "support@antrep.ai"
    RESEND_FROM_NAME: str = "Antrep Invest"
    RESEND_REPLY_TO: Optional[str] = None  # e.g. reply@antrep.ai for inbound routing

    # Groq (agentic reply drafting)
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # Twilio WhatsApp
    TWILIO_ACCOUNT_SID: Optional[str] = None
    TWILIO_AUTH_TOKEN: Optional[str] = None
    # Format: whatsapp:+14155238886 (Twilio sandbox) or whatsapp:+YOUR_BUSINESS_NUMBER
    TWILIO_WHATSAPP_FROM: Optional[str] = None

    # Interakt WhatsApp
    INTERAKT_API_KEY: Optional[str] = None

    # WhatsApp Provider (simulation | whatsapp_twilio | whatsapp_interakt)
    WHATSAPP_PROVIDER: str = "simulation"

    # IMAP (for polling support@antrep.ai inbox to auto-capture investor replies)
    IMAP_HOST: str = "imap.hostinger.com"
    IMAP_PORT: int = 993
    IMAP_USER: Optional[str] = None   # e.g. support@antrep.ai
    IMAP_PASSWORD: Optional[str] = None  # Hostinger email password

    # Tracking Domain Placeholder
    TRACKING_DOMAIN: str = "http://localhost:8000"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
