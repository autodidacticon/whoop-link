"""Configuration for WHOOP Mock Service."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8001

    # Mock OAuth credentials
    mock_client_id: str = "mock_client_id"
    mock_client_secret: str = "mock_client_secret"

    # JWT configuration
    jwt_secret: str = "mock_jwt_secret_for_testing_only"
    jwt_algorithm: str = "HS256"
    access_token_expire_seconds: int = 3600  # 1 hour
    refresh_token_expire_seconds: int = 2592000  # 30 days

    # Rate limiting
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 100

    # Error simulation
    error_simulation_enabled: bool = False
    error_rate_percent: int = 0  # 0-100


settings = Settings()
