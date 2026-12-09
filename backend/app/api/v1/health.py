"""Health check endpoints for liveness and database readiness."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import check_database_health, get_db
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Service and database health check")
def health_check(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    """Return service metadata and current database connectivity state."""
    db_status = check_database_health(db)
    overall_status = "ok" if db_status == "connected" else "degraded"
    return HealthResponse(
        status=overall_status,
        service=settings.app_name,
        version="0.1.0",
        environment=settings.app_env,
        database=db_status,  # type: ignore[arg-type]
        timestamp=datetime.now(UTC),
    )
