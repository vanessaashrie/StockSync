"""Top-level API v1 router aggregating feature modules."""

from fastapi import APIRouter

from app.api.v1 import health, inventory, retailers

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(inventory.router)
api_router.include_router(retailers.router)
