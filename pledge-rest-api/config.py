"""
Configuration management for the fitness pledge API.
"""
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    app_name: str = Field(default="Whoop-Link Fitness Pledge API", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    debug: bool = Field(default=False, description="Debug mode")
    environment: str = Field(default="development", description="Environment (development, staging, production)")

    # Server
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    reload: bool = Field(default=False, description="Auto-reload on code changes")
    
    # Database
    database_url: str = Field(
        default="postgresql://wp_user:wp_password@localhost:5432/wellness_pledge",
        description="Database connection URL"
    )
    database_pool_size: int = Field(default=10, description="Database connection pool size")
    database_max_overflow: int = Field(default=20, description="Database max overflow connections")
    
    # Security
    secret_key: str = Field(
        default="your-secret-key-change-in-production",
        description="Secret key for JWT tokens"
    )
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(default=30, description="Access token expiration in minutes")
    refresh_token_expire_days: int = Field(default=7, description="Refresh token expiration in days")
    
    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"],
        description="Allowed CORS origins"
    )
    cors_allow_credentials: bool = Field(default=True, description="Allow credentials in CORS")
    cors_allow_methods: List[str] = Field(
        default=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        description="Allowed CORS methods"
    )
    cors_allow_headers: List[str] = Field(
        default=["*"],
        description="Allowed CORS headers"
    )
    
    # Rate Limiting
    rate_limit_enabled: bool = Field(default=True, description="Enable rate limiting")
    rate_limit_requests: int = Field(default=100, description="Rate limit requests per minute")
    rate_limit_window: int = Field(default=60, description="Rate limit window in seconds")
    
    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="json",
        description="Log format (json, console)"
    )
    
    # Whoop API
    whoop_client_id: Optional[str] = Field(default="e42882e9-2be8-4414-95c1-d667adb8b5d8", description="Whoop OAuth client ID")
    whoop_client_secret: Optional[str] = Field(default="3ea6a63fbce1055a4307b1cf38590213b98d2e74e938e77e93d1e65b7489e2df", description="Whoop OAuth client secret")
    whoop_redirect_uri: Optional[str] = Field(default="http://localhost:8000/v1/auth/whoop/callback", description="Whoop OAuth redirect URI")
    whoop_api_base_url: str = Field(
        default="https://api.prod.whoop.com",
        description="Whoop API base URL"
    )
    
    # Evaluation Engine
    evaluation_engine_url: Optional[str] = Field(
        default=None,
        description="External evaluation engine URL"
    )
    evaluation_batch_size: int = Field(default=100, description="Evaluation batch size")
    evaluation_interval_minutes: int = Field(default=60, description="Evaluation interval in minutes")
    
    # Health Check
    health_check_timeout: int = Field(default=5, description="Health check timeout in seconds")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
