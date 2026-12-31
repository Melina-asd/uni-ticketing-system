from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TicketReferralCreate(BaseModel):
    staff_id: int | None = Field(
        default=None,
        gt=0,
        description="شناسه کارمند مقصد؛ null برای بازگشت به صف",
    )

    reason: str = Field(
        min_length=1,
        max_length=2000,
    )


class TicketReferralResponse(BaseModel):
    id: int
    ticket_id: int
    referred_by: int | None
    from_staff_id: int | None
    to_staff_id: int | None
    reason: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)