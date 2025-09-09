from fastapi import APIRouter
from app.api.v1.endpoints import prompts, sessions, pins

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(prompts.router, prefix="/prompts", tags=["prompts"])
api_router.include_router(sessions.router, prefix="/sessions", tags=["sessions"])
api_router.include_router(pins.router, prefix="/pins", tags=["pins"])
