"""Configuracion de la aplicacion mediante variables de entorno (12-factor)."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuracion tipada de ARQ-AI.

    Los nombres de campos se corresponden en mayusculas con las variables de
    `.env.example` (p. ej. ``DATABASE_URL`` -> ``database_url``).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "ARQ-AI"
    app_version: str = "0.0.0"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000

    # PostgreSQL en produccion; SQLite como alternativa local de desarrollo.
    database_url: str = "sqlite:///./data/arqai_dev.db"

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3.5:4b"
    ollama_think: bool = False
    ollama_timeout_seconds: float = 120.0
    ollama_keep_alive: str = "5m"
    ai_provider: str = "local"
    ai_enabled: bool = True
    ai_temperature: float = 0.2
    ai_num_predict: int = 700
    ai_max_reply_chars: int = 8000
    ai_max_context_chars: int = 6000
    ai_max_history_messages: int = 8
    enable_external_ai: bool = False

    storage_root: Path = Path("./data")
    max_upload_mb: int = 100
    log_level: str = "INFO"

    # Exposicion en red: por defecto solo se aceptan clientes loopback.
    # Para permitir otros equipos (p. ej. uvicorn --host 0.0.0.0) defina
    # ALLOW_REMOTE=true y, preferentemente, API_TOKEN.
    allow_remote: bool = False
    api_token: str | None = None

    # Limites de IA y analisis para evitar bloqueos con entradas grandes.
    ai_max_concurrent_requests: int = 1
    ai_queue_timeout_seconds: float = 3.0
    analysis_max_self_intersection_edges: int = 2000
    analysis_max_overlap_contours: int = 300
    analysis_max_overlap_edges: int = 20000
    analysis_max_workers: int = 2

    # Retencion de analisis/reportes antiguos (scripts/cleanup.py).
    retention_days: int = 30
    retention_keep_latest: int = 1

    @property
    def max_upload_bytes(self) -> int:
        """Limite de carga expresado en bytes."""
        return self.max_upload_mb * 1024 * 1024

    @property
    def api_token_active(self) -> bool:
        """Indica si la API exige token (API_TOKEN no vacio)."""
        return bool(self.api_token and self.api_token.strip())


@lru_cache
def get_settings() -> Settings:
    """Devuelve la configuracion procesada una sola vez por proceso."""
    return Settings()
