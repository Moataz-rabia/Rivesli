# =============================================================================
# Fichier: config.py
# Projet: Rivesli - Application de révision en français
# Description: Configuration de l'application via variables d'environnement (.env).
# =============================================================================
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    mongo_url: str = "mongodb://localhost:27017"
    mongo_db: str = "rivesli"
    cors_origins: list[str] = ["http://localhost:5173"]
    gemini_api_key: str = ""
    gemini_model: str = "gemini-4-hydrogen"
    upload_max_mb: int = 20
    max_pdf_pages: int = 80
    max_pdf_chars: int = 300_000
    ai_max_attempts: int = 3
    ai_retry_base_seconds: float = 1.0
    stale_summary_minutes: int = 10
    auth_secret_key: str = ""
    auth_token_days: int = 60
    guest_inactivity_days: int = 60
    guest_daily_generation_limit: int = 3
    account_daily_generation_limit: int = 10
    password_min_length: int = 8

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
