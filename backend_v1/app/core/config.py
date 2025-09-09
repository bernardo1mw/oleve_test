from pydantic_settings import BaseSettings
from typing import List, Optional
import os

class Settings(BaseSettings):
    # Application
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    ALLOWED_HOSTS: List[str] = ["*"]
    
    # Database
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DATABASE: str = "oleve"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    
    # Pinterest
    PINTEREST_USERNAME: Optional[str] = None
    PINTEREST_PASSWORD: Optional[str] = None
    PINTEREST_WARMUP_MODE: str = "full"  # off, light, full
    
    # AI Services
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_DAILY_BUDGET: float = 10.0  # USD
    GEMINI_MONTHLY_BUDGET: float = 100.0  # USD
    
    # Rate Limiting
    PINTEREST_RATE_LIMIT_PER_MIN: int = 10
    PINTEREST_RATE_LIMIT_PER_HOUR: int = 120
    AI_RATE_LIMIT_PER_MIN: int = 30
    
    # Feature Flags
    ENABLE_WARMUP: bool = True
    ENABLE_BLIP_CAPTION: bool = True
    ENABLE_GEMINI_FALLBACK: bool = False
    
    # Playwright Configuration
    PLAYWRIGHT_HEADLESS: bool = True  # Set to False to see browser window
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()

# Validate required settings
def validate_settings():
    """Validate required settings are present"""
    if settings.ENVIRONMENT == "production":
        required_settings = [
            "MONGODB_URI",
            "PINTEREST_USERNAME", 
            "PINTEREST_PASSWORD",
            "GEMINI_API_KEY"
        ]
        
        missing = []
        for setting in required_settings:
            if not getattr(settings, setting):
                missing.append(setting)
        
        if missing:
            raise ValueError(f"Missing required settings in production: {missing}")

# Validate on import
validate_settings()
