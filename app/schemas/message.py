from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MessageCreate(BaseModel):
    body: str = Field(
        ...,
        min_length=1,
        description="متن پیام"
    )
    is_internal: bool = False


class MessageResponse(BaseModel):
    id: int
    body: str
    ticket_id: int
    sender_id: int
    is_internal: bool
    stage_number: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)