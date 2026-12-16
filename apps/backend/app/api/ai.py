"""Estado del proveedor de IA local."""

from fastapi import APIRouter

from app.api.deps import AIProviderDep, AppSettings
from app.schemas.chat import AIStatus
from app.services.ai import provider_status

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/status", response_model=AIStatus)
def ai_status_endpoint(settings: AppSettings, provider: AIProviderDep) -> AIStatus:
    return provider_status(settings, provider)
