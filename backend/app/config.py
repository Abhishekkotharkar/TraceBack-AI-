from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="TRACEBACK_", extra="ignore", hide_input_in_errors=True)
    database_url: str
    redis_url: str = "redis://redis:6379/0"
    # Fail closed when deployment configuration is missing: development OTP
    # disclosure and non-Secure cookies must require an explicit dev setting.
    environment: str = "production"
    log_level: str = "INFO"
    otp_pepper: str = Field(min_length=32)
    token_signing_key: str = Field(min_length=32)
    device_data_key: str = Field(min_length=32)
    google_client_id: str | None = None
    trusted_proxy_cidrs: str = "127.0.0.1/32,::1/128"
    access_token_minutes: int = 10
    refresh_token_days: int = 30
    otp_ttl_seconds: int = 300
    otp_max_attempts: int = 5
    location_history_days: int = 30
    location_stale_after_seconds: int = 900

settings = Settings()
