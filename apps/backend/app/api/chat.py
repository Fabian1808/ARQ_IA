"""Endpoints del asistente IA asociado a un proyecto."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.deps import AIProviderDep, AppSettings, DbSession
from app.schemas.chat import ChatHistoryResponse, ChatRequest, ChatResponse
from app.services.assistant import chat_with_assistant, list_chat_history

router = APIRouter(prefix="/projects", tags=["assistant"])


@router.post("/{project_id}/chat", response_model=ChatResponse)
def chat_endpoint(
    project_id: uuid.UUID,
    payload: ChatRequest,
    db: DbSession,
    settings: AppSettings,
    provider: AIProviderDep,
    request: Request,
) -> ChatResponse:
    semaphore = getattr(request.app.state, "chat_semaphore", None)
    return chat_with_assistant(
        db, settings, provider, project_id, payload, semaphore=semaphore
    )


@router.get("/{project_id}/chat/history", response_model=ChatHistoryResponse)
def chat_history_endpoint(
    project_id: uuid.UUID,
    db: DbSession,
    conversation_id: Annotated[uuid.UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> ChatHistoryResponse:
    return list_chat_history(db, project_id, conversation_id, limit)
