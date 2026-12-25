from functools import lru_cache
from typing import List, Optional

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PUBLIC_KEYS = {
    "change-me-in-production-use-openssl-rand-hex-32",
    "dev-secret-key-change-in-production",
    "super-secret-key-change-me-please-use-openssl-rand-hex-32",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application (defaults are the safe, production values)
    APP_NAME: str = "Twiggy Commerce API"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "production"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://twiggy:twiggy@localhost:5432/twiggy"
    DATABASE_URL_SYNC: str = "postgresql://twiggy:twiggy@localhost:5432/twiggy"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    SECRET_KEY: str = "change-me-in-production-use-openssl-rand-hex-32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # Delivery and opening hours
    DELIVERY_SPEED_KMH: float = 25.0
    ENFORCE_OPEN_HOURS: bool = False

    # Confirmation tokens
    CONFIRMATION_TOKEN_EXPIRE_SECONDS: int = 300  # 5 minutes

    # Order simulator
    ORDER_SIMULATOR_ENABLED: bool = True
    ORDER_STEP_SECONDS: int = Field(default=30, ge=1)  # time spent in each status

    # Gemini (for later phases)
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    @model_validator(mode="after")
    def require_private_key(self) -> "Settings":
        if self.ENVIRONMENT.lower() in {"development", "test"}:
            return self
        if self.SECRET_KEY in _PUBLIC_KEYS or len(self.SECRET_KEY) < 32:
            raise ValueError(
                "Set a private SECRET_KEY of 32+ characters, "
                "or set ENVIRONMENT=development for local work."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()