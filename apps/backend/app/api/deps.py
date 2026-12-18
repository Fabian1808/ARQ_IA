"""Dependencias FastAPI inyectables."""

from collections.abc import Iterator
from typing import Annotated, cast

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.services.analysis_jobs import AnalysisJobRunner
from app.services.storage import ProjectStorage
from packages.ai import ChatProvider


def get_db(request: Request) -> Iterator[Session]:
    session_factory = request.app.state.session_factory
    session: Session = session_factory()
    try:
        yield session
    finally:
        session.close()


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_storage(request: Request) -> ProjectStorage:
    return request.app.state.storage


def get_ai_provider(request: Request) -> ChatProvider:
    return cast(ChatProvider, request.app.state.ai_provider)


def get_analysis_runner(request: Request) -> AnalysisJobRunner:
    return cast(AnalysisJobRunner, request.app.state.analysis_runner)


DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_app_settings)]
Storage = Annotated[ProjectStorage, Depends(get_storage)]
AIProviderDep = Annotated[ChatProvider, Depends(get_ai_provider)]
AnalysisRunnerDep = Annotated[AnalysisJobRunner, Depends(get_analysis_runner)]
