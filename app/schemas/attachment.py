from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AttachmentResponse(BaseModel):
    id: int
    filename: str
    file_path: str
    file_size: int | None
    content_type: str | None
    ticket_id: int
    uploaded_by: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)