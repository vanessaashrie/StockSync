"""Membership linking Supabase Auth users to wholesaler businesses."""

import uuid

from sqlalchemy import Boolean, CheckConstraint, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import BusinessOwnedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class BusinessUser(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    """Maps an authenticated user to a business with a role."""

    __tablename__ = "business_users"
    __table_args__ = (
        UniqueConstraint("business_id", "auth_user_id", name="business_auth_user"),
        CheckConstraint("role IN ('owner', 'manager', 'staff')", name="valid_role"),
    )

    auth_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False, index=True
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="owner")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    business: Mapped["Business"] = relationship(back_populates="users")
