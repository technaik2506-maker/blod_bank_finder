from fastapi import APIRouter

from app.api.v1.routes import admin, auth, health, search, staff

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(search.router)
api_v1_router.include_router(staff.router)
api_v1_router.include_router(admin.router)
