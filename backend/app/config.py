from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator, model_validator
from urllib.parse import urlsplit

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
    # Twilio Verify-independent SMS transport. Credentials are external secrets;
    # an absent or partial configuration must never disclose a challenge code.
    sms_provider: str | None = None
    sms_gateway_url: str | None = None
    sms_gateway_api_key: str | None = Field(default=None, repr=False)
    sms_twilio_account_sid: str | None = None
    sms_twilio_auth_token: str | None = None
    sms_twilio_messaging_service_sid: str | None = None
    trusted_proxy_cidrs: str = "127.0.0.1/32,::1/128"
    access_token_minutes: int = 10
    refresh_token_days: int = 30
    otp_ttl_seconds: int = 300
    otp_max_attempts: int = 5
    # Maximum retention; per-owner settings may be shorter, never longer.
    location_history_days: int = 7
    location_stale_after_seconds: int = 900
    # Reverse geocoding is called only after an owner explicitly requests an
    # address for a saved report. The provider is switchable without an app release.
    location_geocoder_url: str | None = "https://nominatim.openstreetmap.org/reverse"
    location_geocoder_user_agent: str = "TraceBackAI/1.0 (owner-requested saved-location address lookup)"
    location_geocoder_attribution: str = "© OpenStreetMap contributors"
    remote_command_max_ttl_seconds: int = Field(default=900, ge=60, le=3600)
    remote_command_retention_days: int = Field(default=7, ge=1, le=30)
    # The assistant is always available through local rules. Ollama is an
    # explicit optional local intent classifier and never receives device data.
    recovery_assistant_ollama_enabled: bool = False
    recovery_assistant_ollama_url: str | None = None
    recovery_assistant_ollama_model: str = "llama3.2:3b"
    recovery_assistant_ollama_timeout_seconds: int = Field(default=8, ge=1, le=20)
    # Optional platform push credentials. Commands remain durable and pollable
    # when push is not configured; push is only a generic wake-up hint.
    fcm_project_id: str | None = None
    fcm_service_account_json: str | None = None
    apns_team_id: str | None = None
    apns_key_id: str | None = None
    apns_bundle_id: str | None = None
    apns_private_key: str | None = None
    apns_use_sandbox: bool = False
    # Empty is fail-closed: realtime WebSocket handshakes require an exact
    # browser Origin from this comma-separated allowlist.
    websocket_allowed_origins: str = ""

    @field_validator("recovery_assistant_ollama_url")
    @classmethod
    def local_ollama_only(cls, value):
        if not value:
            return None
        parsed = urlsplit(value.rstrip("/"))
        allowed_hosts = {"localhost", "127.0.0.1", "::1", "ollama"}
        if (parsed.scheme != "http" or parsed.hostname not in allowed_hosts or
                parsed.username or parsed.password or parsed.query or parsed.fragment or
                parsed.path not in ("", "/")):
            raise ValueError("Ollama URL must use HTTP on a configured local loopback or private Ollama host")
        try:
            port = parsed.port
        except ValueError as exc:
            raise ValueError("Ollama URL port is invalid") from exc
        if port is None or not (1 <= port <= 65535):
            raise ValueError("Ollama URL must include a valid port")
        return value.rstrip("/")

    @field_validator("location_geocoder_url")
    @classmethod
    def secure_geocoder_url(cls, value):
        if not value:
            return None
        parsed=urlsplit(value.rstrip("/"))
        if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Location geocoder URL must be an HTTPS endpoint without credentials, query, or fragment")
        return value.rstrip("/")

    @model_validator(mode="after")
    def enabled_ollama_has_endpoint(self):
        if self.recovery_assistant_ollama_enabled and not self.recovery_assistant_ollama_url:
            raise ValueError("An explicit local Ollama URL is required when Ollama is enabled")
        return self

settings = Settings()
