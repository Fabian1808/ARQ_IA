"""Proveedores de IA intercambiables (Ollama local por defecto)."""

from packages.ai.ollama import OllamaProvider
from packages.ai.provider import AIProviderError, ChatMessage, ChatProvider, ChatResult

__all__ = [
    "AIProviderError",
    "ChatMessage",
    "ChatProvider",
    "ChatResult",
    "OllamaProvider",
]
