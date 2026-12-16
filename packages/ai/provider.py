"""Interfaz comun de proveedores de IA conversacional.

La aplicacion depende de este contrato, no de un proveedor concreto. La
geometria y los datos verificables siguen calculandose con codigo
determinista; el modelo solo redacta a partir del contexto entregado.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class ChatMessage:
    """Mensaje de una conversacion."""

    role: Role
    content: str


@dataclass(frozen=True)
class ChatResult:
    """Respuesta de un proveedor de IA."""

    content: str
    provider: str
    model: str
    duration_ms: int
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class AIProviderError(RuntimeError):
    """Fallo controlado del proveedor de IA (sin exponer detalles internos)."""

    def __init__(
        self, code: str, message: str, *, details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


class ChatProvider(Protocol):
    """Contrato minimo de un proveedor de chat."""

    name: str
    model: str

    def chat(
        self,
        messages: Sequence[ChatMessage],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResult:
        """Genera una respuesta a partir de los mensajes dados."""
        ...

    def list_models(self) -> list[str]:
        """Lista los modelos disponibles en el proveedor."""
        ...

    def available(self) -> bool:
        """Indica si el proveedor esta accesible."""
        ...
