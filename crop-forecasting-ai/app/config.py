import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator

class Settings(BaseSettings):
    """Application configuration"""
    
    # Environment
    ENV: str = Field(default="development", description="Environment")
    DEBUG: bool = Field(default=True, description="Debug mode")
    
    # API Configuration
    API_V1_STR: str = Field(default="/api/v1", description="API prefix")
    PROJECT_NAME: str = Field(default="Crop Forecasting AI", description="Project name")
    VERSION: str = Field(default="1.0.0", description="API version")
    DESCRIPTION: str = Field(
        default="AI-driven platform for crop demand forecasting and agricultural optimization",
        description="API description"
    )
    
    # Database
    DATABASE_URL: str = Field(
        default="sqlite:///./crop_forecasting.db",
        description="Database connection URL"
    )
    DATABASE_ECHO: bool = Field(default=False, description="SQLAlchemy echo SQL queries")
    
    # Redis (optional)
    REDIS_URL: Optional[str] = Field(default=None, description="Redis connection URL")
    
    # Security
    SECRET_KEY: str = Field(
        default="your-super-secret-key-change-this-in-production",
        description="JWT secret key"
    )
    ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, description="Token expiration")
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="CORS origins"
    )
    
    @validator("BACKEND_CORS_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v):
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)
    
    # External API Keys
    OPENWEATHER_API_KEY: Optional[str] = Field(default=None, description="OpenWeather API key")
    USDA_API_KEY: Optional[str] = Field(default=None, description="USDA API key")
    WORLDBANK_API_KEY: Optional[str] = Field(default=None, description="World Bank API key")
    
    # ML Models Configuration
    MODEL_PATH: str = Field(default="./models", description="Model storage path")
    HUGGINGFACE_CACHE_DIR: str = Field(default="./cache/huggingface", description="HF cache directory")
    DEFAULT_FORECAST_DAYS: int = Field(default=30, description="Default forecast horizon")
    MODEL_RETRAIN_INTERVAL_DAYS: int = Field(default=7, description="Model retraining interval")
    
    # API Rate Limiting
    MAX_API_CALLS_PER_MINUTE: int = Field(default=60, description="API rate limit")
    API_TIMEOUT_SECONDS: int = Field(default=30, description="API timeout")
    
    # Logging
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FILE: Optional[str] = Field(default=None, description="Log file path")
    LOG_FORMAT: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format"
    )
    
    # Data Collection
    DATA_COLLECTION_ENABLED: bool = Field(default=True, description="Enable data collection")
    DATA_COLLECTION_INTERVAL_HOURS: int = Field(default=24, description="Data collection interval")
    MAX_HISTORICAL_DATA_YEARS: int = Field(default=10, description="Max historical data to keep")
    
    # Cache Configuration
    CACHE_TTL_SECONDS: int = Field(default=3600, description="Cache TTL")
    CACHE_MAX_SIZE: int = Field(default=1000, description="Cache max size")
    
    # Monitoring
    ENABLE_METRICS: bool = Field(default=True, description="Enable metrics collection")
    METRICS_PORT: int = Field(default=8001, description="Metrics server port")
    
    # Development
    RELOAD: bool = Field(default=True, description="Auto-reload on changes")
    
    class Config:
        env_file = ".env"
        case_sensitive = True

class DevelopmentSettings(Settings):
    """Development-specific settings"""
    ENV: str = "development"
    DEBUG: bool = True
    DATABASE_ECHO: bool = True
    RELOAD: bool = True

class ProductionSettings(Settings):
    """Production-specific settings"""
    ENV: str = "production"
    DEBUG: bool = False
    DATABASE_ECHO: bool = False
    RELOAD: bool = False
    LOG_LEVEL: str = "WARNING"

class TestingSettings(Settings):
    """Testing-specific settings"""
    ENV: str = "testing"
    DEBUG: bool = True
    DATABASE_URL: str = "sqlite:///./test_crop_forecasting.db"
    
def get_settings() -> Settings:
    """Get settings based on environment"""
    env = os.getenv("ENV", "development").lower()
    
    if env == "production":
        return ProductionSettings()
    elif env == "testing":
        return TestingSettings()
    else:
        return DevelopmentSettings()

# Global settings instance
settings = get_settings()