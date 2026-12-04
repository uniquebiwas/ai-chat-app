from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    app_name: str = "Personal AI Voice Assistant"
    app_env: str = "development"
    debug: bool = False
    secret_key: str = "change-me-in-production"
    database_url: str = "postgresql+asyncpg://assistant:assistant@localhost:5432/assistant"
    owner_password: str = ""
    access_token_expire_minutes: int = 1440
    google_api_key: str = ""
    gemini_text_model: str = "gemini-2.5-flash"
    gemini_live_model: str = "gemini-live-2.5-flash-native-audio"
    gemini_embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 3072
    chunk_size: int = 1000
    chunk_overlap: int = 150
    top_k: int = 5
    similarity_threshold: float = 0.35
    tika_url: str = "http://localhost:9998"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    frontend_url: str = "http://localhost:3000"
    max_upload_size_mb: int = 25
    upload_directory: str = "./data/uploads"
    log_level: str = "INFO"

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
