import os
from pathlib import Path
from dotenv import dotenv_values
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE_PATH = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    # App & Server Configuration
    PROJECT_NAME: str = "PicketAI"
    ENVIRONMENT: str = "development"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    MONGODB_URI: str
    DATABASE_NAME: str = "PicketAI-DB"

    # Security
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Model Provider & Tiering (Model-Agnostic Engine)
    DEFAULT_LLM_PROVIDER: str = "google"  # "google", "openai", "anthropic"
    GOOGLE_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None
    OPENAI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None

    # SLM (Fast / Routing / Extraction)
    SLM_MODEL_NAME: str = "gemini-3.8-flash"

    # Cognitive-Heavy LLM (Reasoning / Tailoring / Cold Outreach)
    HEAVY_LLM_MODEL_NAME: str = "gemini-3.8-pro"

    # Observability & Tracing (Langfuse)
    LANGFUSE_PUBLIC_KEY: str | None = None
    LANGFUSE_SECRET_KEY: str | None = None
    LANGFUSE_HOST: str = "https://cloud.langfuse.com"

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def get_effective_gemini_key(self) -> str | None:
        """Resolves Gemini/Google API key from settings, OS env, or live .env file."""
        key = (
            self.GOOGLE_API_KEY
            or self.GEMINI_API_KEY
            or os.environ.get("GOOGLE_API_KEY")
            or os.environ.get("GEMINI_API_KEY")
        )
        if not key and ENV_FILE_PATH.exists():
            env_vals = dotenv_values(ENV_FILE_PATH)
            key = env_vals.get("GOOGLE_API_KEY") or env_vals.get("GEMINI_API_KEY")
        return key.strip() if isinstance(key, str) and key.strip() else None

    def get_effective_openai_key(self) -> str | None:
        """Resolves OpenAI API key from settings, OS env, or live .env file."""
        key = self.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")
        if not key and ENV_FILE_PATH.exists():
            env_vals = dotenv_values(ENV_FILE_PATH)
            key = env_vals.get("OPENAI_API_KEY")
        return key.strip() if isinstance(key, str) and key.strip() else None


settings = Settings()
