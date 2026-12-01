from fastapi import APIRouter

from app.api.v1 import files, health, stats, upload

api_router = APIRouter(prefix="/api/v1")

# Include routers
api_router.include_router(upload.router)
api_router.include_router(files.router)
api_router.include_router(files.short_router)
api_router.include_router(health.router)
api_router.include_router(stats.router)
