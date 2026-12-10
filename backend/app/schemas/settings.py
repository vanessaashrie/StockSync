from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class AutoApprovalSettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    auto_approval_enabled: bool
    auto_approval_limit: Decimal


class AutoApprovalSettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    auto_approval_enabled: bool
    auto_approval_limit: Decimal = Field(
        gt=Decimal("0"),
        max_digits=12,
        decimal_places=2,
    )
