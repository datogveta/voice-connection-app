"""
Voice Connection App — Configuration
Environment-based settings for n8n integration and Azure deployment.
"""
import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # App
    APP_NAME: str = "Alibabu Voice Connection App"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # n8n Integration
    N8N_WEBHOOK_URL: str = "https://tradolive.app.n8n.cloud/webhook/voice-intent"
    N8N_WEBHOOK_SECRET: str = ""

    # Azure
    AZURE_TENANT_ID: str = ""
    AZURE_CLIENT_ID: str = ""

    # CORS
    CORS_ORIGINS: str = "*"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
