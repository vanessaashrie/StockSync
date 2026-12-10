"""Top-level API v1 router aggregating feature modules."""

from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    approvals,
    assistant,
    auth,
    deliveries,
    health,
    inventory,
    orders,
    payments,
    retailers,
    settings,
    whatsapp,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(inventory.router)
api_router.include_router(retailers.router)
api_router.include_router(orders.router)
api_router.include_router(approvals.router)
api_router.include_router(payments.router)
api_router.include_router(deliveries.router)
api_router.include_router(analytics.router)
api_router.include_router(assistant.router)
api_router.include_router(settings.router)
api_router.include_router(whatsapp.router)
