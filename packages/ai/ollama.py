"""Proveedor de IA local basado en Ollama (HTTP, sin SDK adicional)."""

import time
from collections.abc import Sequence
from typing import Any

import httpx

from packages.ai.provider import AIProviderError, ChatMessage, ChatResult


class OllamaProvider:
    """Cliente minimo para el endpoint `/api/chat` de Ollama.

    Solo se envian mensajes de texto; nunca se envian archivos completos.
    El modelo y la URL se configuran por entorno (`OLLAMA_MODEL`,
    `OLLAMA_BASE_URL`).
    """

    name = "ollama"

    def __init__(
        self,
        base_url: str,
        model: str,
        *,
        think: bool = False,
        temperature: float = 0.2,
        num_predict: int = 700,
        timeout: float = 120.0,
        keep_alive: str = "5m",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.think = think
        self.temperature = temperature
        self.num_predict = num_predict
        self.timeout = timeout
        self.keep_alive = keep_alive

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    @staticmethod
    def _error_message(response: httpx.Response) -> str:
        try:
            payload = response.json()
        except ValueError:
            return response.text.strip()[:300]
        if isinstance(payload, dict):
            return str(payload.get("error") or payload.get("message") or "").strip()[:300]
        return ""

    def list_models(self) -> list[str]:
        try:
            response = httpx.get(self._url("/api/tags"), timeout=5.0)
        except httpx.TimeoutException as exc:
            raise AIProviderError(
                "ai_timeout",
                "Ollama no respondio a tiempo al listar modelos.",
                details={"base_url": self.base_url},
            ) from exc
        except httpx.HTTPError as exc:
            raise AIProviderError(
                "ai_unavailable",
                "No se pudo conectar con Ollama. Verifique que `ollama serve` este en ejecucion.",
                details={"base_url": self.base_url},
            ) from exc

        if response.status_code != 200:
            raise AIProviderError(
                "ai_error",
                f"Ollama respondio {response.status_code} al listar modelos.",
                details={"detail": self._error_message(response)},
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise AIProviderError(
                "invalid_response", "Ollama devolvio una respuesta no JSON."
            ) from exc

        models = payload.get("models") if isinstance(payload, dict) else None
        names: list[str] = []
        for item in models or []:
            if isinstance(item, dict) and item.get("name"):
                names.append(str(item["name"]))
        return sorted(names)

    def available(self) -> bool:
        try:
            self.list_models()
        except AIProviderError:
            return False
        return True

    def chat(
        self,
        messages: Sequence[ChatMessage],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResult:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": message.role, "content": message.content} for message in messages
            ],
            "stream": False,
            "think": self.think,
            "keep_alive": self.keep_alive,
            "options": {
                "temperature": self.temperature if temperature is None else temperature,
                "num_predict": self.num_predict if max_tokens is None else max_tokens,
            },
        }

        started = time.perf_counter()
        try:
            response = httpx.post(
                self._url("/api/chat"),
                json=payload,
                timeout=self.timeout,
            )
        except httpx.TimeoutException as exc:
            raise AIProviderError(
                "ai_timeout",
                "El modelo local supero el tiempo de espera. Intente una pregunta mas corta.",
                details={"model": self.model, "timeout_seconds": self.timeout},
            ) from exc
        except httpx.HTTPError as exc:
            raise AIProviderError(
                "ai_unavailable",
                "No se pudo conectar con Ollama. Verifique que `ollama serve` este en ejecucion.",
                details={"base_url": self.base_url, "model": self.model},
            ) from exc

        elapsed_ms = int((time.perf_counter() - started) * 1000)

        if response.status_code == 404:
            raise AIProviderError(
                "model_not_found",
                f"El modelo `{self.model}` no esta disponible en Ollama.",
                details={
                    "model": self.model,
                    "detail": self._error_message(response),
                    "hint": "Descarguelo con `ollama pull <modelo>` o ajuste OLLAMA_MODEL.",
                },
            )
        if response.status_code != 200:
            raise AIProviderError(
                "ai_error",
                f"Ollama respondio {response.status_code}.",
                details={"detail": self._error_message(response)},
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise AIProviderError(
                "invalid_response", "Ollama devolvio una respuesta no JSON."
            ) from exc

        message = data.get("message") if isinstance(data, dict) else None
        content = ""
        thinking = ""
        if isinstance(message, dict):
            content = str(message.get("content") or "").strip()
            thinking = str(message.get("thinking") or "").strip()

        if not content:
            raise AIProviderError(
                "empty_response",
                (
                    "El modelo no devolvio una respuesta util. "
                    "Puede deberse al modo de razonamiento o a un limite de tokens muy bajo."
                ),
                details={
                    "model": self.model,
                    "thinking_chars": len(thinking),
                    "hint": "Use OLLAMA_THINK=false o aumente AI_NUM_PREDICT.",
                },
            )

        prompt_tokens = data.get("prompt_eval_count")
        completion_tokens = data.get("eval_count")

        return ChatResult(
            content=content,
            provider=self.name,
            model=self.model,
            duration_ms=elapsed_ms,
            prompt_tokens=prompt_tokens if isinstance(prompt_tokens, int) else None,
            completion_tokens=completion_tokens if isinstance(completion_tokens, int) else None,
        )
