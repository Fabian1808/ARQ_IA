"""Agregador de routers de la API v1."""

from fastapi import APIRouter

from app.api import ai, chat, files, health, projects, reports, tasks

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(projects.router)
api_router.include_router(files.router)
api_router.include_router(tasks.router)
api_router.include_router(reports.router)
api_router.include_router(chat.router)
api_router.include_router(ai.router)
