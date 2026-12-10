"""Pydantic schemas for authenticated user profile and business onboarding."""

import uuid

from pydantic import BaseModel, ConfigDict, Field


class OnboardingRequest(BaseModel):
    """Payload to create a new wholesaler business for the authenticated user."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    business_name: str = Field(..., min_length=2, max_length=255)
    full_name: str | None = Field(default=None, max_length=255)
    phone_number: str | None = Field(default=None, max_length=32)
    gstin: str | None = Field(default=None, max_length=20)


class BusinessUserProfile(BaseModel):
    """Active business membership details for the authenticated user."""

    id: uuid.UUID
    business_id: uuid.UUID
    business_name: str
    email: str
    full_name: str | None = None
    role: str


class AuthMeResponse(BaseModel):
    """Authenticated Supabase identity and optional StockSync business membership."""

    auth_user_id: uuid.UUID
    email: str | None = None
    has_membership: bool
    business_user: BusinessUserProfile | None = None
