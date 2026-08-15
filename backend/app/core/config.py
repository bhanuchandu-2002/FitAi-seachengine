from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ENV_FILE = _BACKEND_DIR / ".env"


class Settings(BaseSettings):
    APP_NAME: str = "FitAI API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    DATABASE_URL: str = "postgresql+psycopg://fitai:fitai_password@localhost:5432/fitai"
    SECRET_KEY: str = "change-this-development-secret"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    AI_ENABLED: bool = False
    AI_PROVIDER: str = ""
    AI_MODEL: str = ""
    AI_API_KEY: str = ""
    AI_BASE_URL: str = "https://api.openai.com/v1"
    AI_CANDIDATE_LIMIT: int = 20
    AI_TIMEOUT_SECONDS: int = 30
    DUMMYJSON_BASE_URL: str = "https://dummyjson.com"
    PRODUCT_SEARCH_ENABLED: bool = False
    PRODUCT_SEARCH_PROVIDER: str = "noop"
    SERPAPI_API_KEY: str = ""
    PRODUCT_SEARCH_TIMEOUT_SECONDS: int = 20
    PRODUCT_SEARCH_MAX_LIMIT: int = 20
    ADMIN_EMAIL: str = ""
    FRONTEND_URL: str = "http://localhost:3000"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True
    EMAIL_FROM: str = ""

    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


settings = Settings()
