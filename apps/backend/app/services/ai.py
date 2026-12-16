"""Fabrica y estado del proveedor de IA configurado."""

from app.core.config import Settings
from app.schemas.chat import AIStatus
from packages.ai import AIProviderError, ChatProvider, OllamaProvider

DEFAULT_OLLAMA_MODEL = "qwen3.5:4b"


def build_provider(settings: Settings) -> ChatProvider:
    """Construye el proveedor local. No realiza llamadas de red."""
    model = settings.ollama_model.strip() or DEFAULT_OLLAMA_MODEL
    return OllamaProvider(
        settings.ollama_base_url,
        model,
        think=settings.ollama_think,
        temperature=settings.ai_temperature,
        num_predict=settings.ai_num_predict,
        timeout=settings.ollama_timeout_seconds,
        keep_alive=settings.ollama_keep_alive,
    )


def provider_status(settings: Settings, provider: ChatProvider) -> AIStatus:
    """Estado del proveedor para la interfaz; nunca lanza por falta de servicio."""
    models: list[str] = []
    error: str | None = None
    if settings.ai_enabled:
        try:
            models = provider.list_models()
        except AIProviderError as exc:
            error = exc.message

    model_available = any(
        name == provider.model or name.split(":", 1)[0] == provider.model for name in models
    )
    return AIStatus(
        enabled=settings.ai_enabled,
        provider=settings.ai_provider,
        base_url=settings.ollama_base_url,
        model=provider.model,
        available=bool(models),
        model_available=model_available,
        models=models,
        think=settings.ollama_think,
        external_ai_enabled=settings.enable_external_ai,
        timeout_seconds=settings.ollama_timeout_seconds,
        error=error,
    )
