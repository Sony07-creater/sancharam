from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env files."""

    app_name: str = "SANCHARAM"
    app_tagline: str = "Your Journey, Intelligently Planned."
    environment: str = "development"

    # LLM configuration
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    llm_provider: str = "auto"  # auto | openai | gemini | demo

    # External APIs
    google_maps_api_key: str = ""
    geoapify_api_key: str = ""
    openrouteservice_api_key: str = ""

    # Database
    database_url: str = f"sqlite:///{(BASE_DIR / 'sancharam.db').as_posix()}"

    # CORS
    backend_cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # RAG
    rag_embedding_model: str = "all-MiniLM-L6-v2"
    knowledge_base_dir: str = str(BASE_DIR / "rag" / "knowledge_base")
    rag_index_dir: str = str(BASE_DIR / "rag" / ".faiss_index")

    model_config = SettingsConfigDict(
        env_file=[str(ROOT_DIR / ".env"), str(BASE_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.backend_cors_origins.split(",") if o.strip()]

    @property
    def active_llm_provider(self) -> str:
        pref = (self.llm_provider or "auto").lower()
        if pref == "demo":
            return "demo"
        if pref == "openai" and self.openai_api_key.strip():
            return "openai"
        if pref == "gemini" and self.gemini_api_key.strip():
            return "gemini"
        if pref == "auto":
            if self.openai_api_key.strip():
                return "openai"
            if self.gemini_api_key.strip():
                return "gemini"
        return "demo"


@lru_cache
def get_settings() -> Settings:
    return Settings()
