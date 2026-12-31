from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.ticket import TicketPriority, TicketStatus

from typing import Literal


class TicketCreate(BaseModel):
    subject: str = Field(
        ...,
        min_length=3,
        max_length=255
    )
    description: str | None = None
    priority: TicketPriority = TicketPriority.normal
    department_id: int = Field(..., gt=0)


class TicketStatusUpdate(BaseModel):
    status: TicketStatus


class TicketAssign(BaseModel):
    assigned_to: int | None = Field(default=None, gt=0)


class TicketResponse(BaseModel):
    id: int
    tracking_number: str
    subject: str
    description: str | None
    priority: TicketPriority
    status: TicketStatus
    student_id: int
    assigned_to: int | None
    department_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TicketArchiveSummary(BaseModel):
    id: int
    tracking_number: str
    subject: str
    priority: TicketPriority
    created_at: datetime
    status: Literal["referred"]