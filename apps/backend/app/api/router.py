"""Agregador de routers de la API v1."""

from fastapi import APIRouter

from app.api import files, health, projects

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(projects.router)
api_router.include_router(files.router)
