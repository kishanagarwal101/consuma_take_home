from pydantic_settings import BaseSettings
from typing import Optional
import os
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings.
    
    These settings can be overridden with environment variables.
    """
    # Application settings
    APP_NAME: str = "Consuma Scheduler"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    
    # Database settings
    DATABASE_URL: str = "sqlite:///./consuma.db"
    
    # Scheduler settings
    MAX_WORKERS: int = 10
    DEFAULT_TIMEOUT: int = 30  # seconds
    
    # API settings
    API_PREFIX: str = "/api/v1"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get application settings with caching."""
    return Settings()