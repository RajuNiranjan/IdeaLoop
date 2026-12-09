"""Application settings loaded from environment variables via Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "IdeaLoop AI"
    APP_ENV: Literal["development", "staging", "production", "test"] = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://idealoop:idealoop_dev_password@localhost:5432/idealoop_db"
    DB_POOL_SIZE: int = Field(default=10, ge=1, le=100)
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0, le=100)

    # JWT & Sessions
    JWT_SECRET_KEY: str = "dev-insecure-change-me-at-least-32-characters-long"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, ge=1, le=1440)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=90)
    JWT_ISSUER: str = "idealoop-ai"
    JWT_AUDIENCE: str = "idealoop-api"

    # Google OAuth 2.0 / OIDC
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"

    # Microsoft OAuth 2.0 / OIDC
    MICROSOFT_CLIENT_ID: str = ""
    MICROSOFT_CLIENT_SECRET: str = ""
    MICROSOFT_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/microsoft/callback"
    MICROSOFT_TENANT_ID: str = "common"

    # OAuth State TTL
    OAUTH_STATE_EXPIRE_MINUTES: int = Field(default=10, ge=1, le=60)

    # OpenAI / OpenAI-Compatible Provider
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_EMBEDDING_DIMENSIONS: int = 1536
    OPENAI_TIMEOUT_SECONDS: int = Field(default=45, ge=5, le=180)

    # Anthropic Claude
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_BASE_URL: str = "https://api.anthropic.com/v1"
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-latest"

    # Google Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"

    # xAI Grok
    XAI_API_KEY: str = ""
    XAI_BASE_URL: str = "https://api.x.ai/v1"
    XAI_MODEL: str = "grok-2-latest"

    # NVIDIA NIM (Multi-Model Task Routing)
    NVIDIA_ULTRA_API_KEY: str = ""
    NVIDIA_ULTRA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    NVIDIA_ULTRA_MODEL: str = "nvidia/nemotron-3-ultra-550b-a55b"

    NVIDIA_LIGHTNING_API_KEY: str = ""
    NVIDIA_LIGHTNING_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    NVIDIA_LIGHTNING_MODEL: str = "nvidia/nemotron-3.5-lightning-30b-a3b"

    NVIDIA_EMBED_API_KEY: str = ""
    NVIDIA_EMBED_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    NVIDIA_EMBED_MODEL: str = "nvidia/nemotron-3.5-embed-1b"

    NVIDIA_RERANK_API_KEY: str = ""
    NVIDIA_RERANK_BASE_URL: str = "https://ai.api.nvidia.com/v1/retrieval/nvidia/nemotron-3.5-rerank-8b/reranking"
    NVIDIA_RERANK_MODEL: str = "nvidia/nemotron-3.5-rerank-8b"

    # Evaluation Weights
    EVAL_WEIGHT_FEASIBILITY: float = Field(default=0.25, ge=0.0, le=1.0)
    EVAL_WEIGHT_BUSINESS_IMPACT: float = Field(default=0.35, ge=0.0, le=1.0)
    EVAL_WEIGHT_COST_EFFORT: float = Field(default=0.20, ge=0.0, le=1.0)
    EVAL_WEIGHT_STRATEGIC_ALIGNMENT: float = Field(default=0.20, ge=0.0, le=1.0)

    # Duplicate Detection Thresholds
    SIMILARITY_HIGH_THRESHOLD: float = Field(default=0.82, ge=0.0, le=1.0)
    SIMILARITY_MEDIUM_THRESHOLD: float = Field(default=0.65, ge=0.0, le=1.0)

    # Frontend / Backend / CORS
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Cookies
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    COOKIE_DOMAIN: str = ""

    # Security & Rate Limiting
    MAX_REQUEST_SIZE_BYTES: int = Field(default=2_097_152, ge=1024)
    RATE_LIMIT_GLOBAL_PER_MINUTE: int = Field(default=120, ge=10)
    RATE_LIMIT_AUTH_PER_MINUTE: int = Field(default=30, ge=1)
    RATE_LIMIT_AI_PER_MINUTE: int = Field(default=15, ge=1)

    # Optional development superadmin bootstrap
    BOOTSTRAP_SUPERADMIN_EMAIL: str = ""
    BOOTSTRAP_SUPERADMIN_NAME: str = "IdeaLoop SuperAdmin"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_google_oauth_configured(self) -> bool:
        return bool(self.GOOGLE_CLIENT_ID and self.GOOGLE_CLIENT_SECRET and self.GOOGLE_REDIRECT_URI)

    @property
    def is_microsoft_oauth_configured(self) -> bool:
        return bool(self.MICROSOFT_CLIENT_ID and self.MICROSOFT_CLIENT_SECRET and self.MICROSOFT_REDIRECT_URI)

    @property
    def is_openai_configured(self) -> bool:
        return any(
            bool(k and k.strip())
            for k in (
                self.OPENAI_API_KEY,
                self.GEMINI_API_KEY,
                self.ANTHROPIC_API_KEY,
                self.XAI_API_KEY,
                self.NVIDIA_ULTRA_API_KEY,
                self.NVIDIA_LIGHTNING_API_KEY,
                self.NVIDIA_EMBED_API_KEY,
            )
        )

    @property
    def evaluation_weights(self) -> dict[str, float]:
        return {
            "feasibility": self.EVAL_WEIGHT_FEASIBILITY,
            "business_impact": self.EVAL_WEIGHT_BUSINESS_IMPACT,
            "cost_effort": self.EVAL_WEIGHT_COST_EFFORT,
            "strategic_alignment": self.EVAL_WEIGHT_STRATEGIC_ALIGNMENT,
        }

    @field_validator("DATABASE_URL")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        url = value.strip()
        if url.startswith("postgres://"):
            url = "postgresql+asyncpg://" + url[len("postgres://") :]
        elif url.startswith("postgresql://"):
            url = "postgresql+asyncpg://" + url[len("postgresql://") :]
        if "sslmode=" in url:
            url = url.replace("sslmode=", "ssl=")
        return url

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("JWT_SECRET_KEY must not be empty.")
        return value

    @model_validator(mode="after")
    def validate_cross_fields(self) -> "Settings":
        total_weight = (
            self.EVAL_WEIGHT_FEASIBILITY
            + self.EVAL_WEIGHT_BUSINESS_IMPACT
            + self.EVAL_WEIGHT_COST_EFFORT
            + self.EVAL_WEIGHT_STRATEGIC_ALIGNMENT
        )
        if abs(total_weight - 1.0) > 1e-6:
            raise ValueError(
                f"Evaluation weights must sum to 1.0 (got {total_weight:.4f})."
            )

        if self.SIMILARITY_MEDIUM_THRESHOLD >= self.SIMILARITY_HIGH_THRESHOLD:
            raise ValueError(
                "SIMILARITY_MEDIUM_THRESHOLD must be strictly less than SIMILARITY_HIGH_THRESHOLD."
            )

        if self.APP_ENV == "production":
            if "*" in self.cors_origins_list:
                raise ValueError("Wildcard CORS origins are forbidden in production.")
            if len(self.JWT_SECRET_KEY) < 32 or "change-this" in self.JWT_SECRET_KEY or "dev-insecure" in self.JWT_SECRET_KEY:
                raise ValueError("A strong JWT_SECRET_KEY (>= 32 chars) is required in production.")
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production.")
            if not self.COOKIE_SECURE:
                raise ValueError("COOKIE_SECURE must be true in production.")

        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
