"""SQLAlchemy engine, connection pooling, and FastAPI session dependency."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def build_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy engine with PostgreSQL pooling when applicable."""
    settings = get_settings()
    url = database_url or settings.sqlalchemy_database_url
    kwargs: dict[str, object] = {
        "pool_pre_ping": settings.db_pool_pre_ping,
    }
    if not url.startswith("sqlite"):
        kwargs["pool_size"] = settings.db_pool_size
        kwargs["max_overflow"] = settings.db_max_overflow
    return create_engine(url, **kwargs)


engine = build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped database session and ensure it always closes."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_health(db: Session) -> str:
    """Verify database connectivity without exposing connection details."""
    try:
        db.execute(text("SELECT 1"))
        return "connected"
    except SQLAlchemyError:
        return "unavailable"
