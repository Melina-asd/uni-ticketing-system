import os
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File, status
from fastapi.responses import FileResponse

from app.core.dependencies import CurrentUser, DbSession
from app.models.attachment import Attachment
from app.models.ticket import Ticket
from app.models.user import UserRole
from app.schemas.attachment import AttachmentResponse

router = APIRouter(tags=["Attachments"])

UPLOAD_DIR = Path("uploads")
MAX_FILE_SIZE = 5 * 1024 * 1024

ALLOWED_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "text/plain",
}


def check_ticket_access(ticket: Ticket, current_user) -> None:
    if current_user.role == UserRole.student:
        allowed = ticket.student_id == current_user.id

    elif current_user.role == UserRole.staff:
        same_department = (
            current_user.department_id is not None
            and ticket.department_id == current_user.department_id
        )

        assigned_staff = ticket.assigned_to == current_user.id

        queue_coordinator = (
            ticket.assigned_to is None
            and current_user.coordinates_queue
        )

        allowed = same_department and (
            assigned_staff or queue_coordinator
        )

    elif current_user.role == UserRole.admin:
        allowed = True

    else:
        allowed = False

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this ticket",
        )


@router.post(
    "/tickets/{ticket_id}/attachments",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_attachment(
    ticket_id: int,
    db: DbSession,
    current_user: CurrentUser,
    file: UploadFile = File(...),
):
    ticket = db.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    check_ticket_access(ticket, current_user)

    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File type is not allowed",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size must not exceed 5 MB",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    original_filename = Path(file.filename or "file").name
    extension = Path(original_filename).suffix.lower()
    stored_filename = f"{uuid.uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    try:
        file_path.write_bytes(content)

        attachment = Attachment(
            filename=original_filename,
            file_path=str(file_path),
            file_size=len(content),
            content_type=file.content_type,
            ticket_id=ticket_id,
            uploaded_by=current_user.id,
        )

        db.add(attachment)
        db.commit()
        db.refresh(attachment)

        return attachment

    except Exception:
        if file_path.exists():
            file_path.unlink()
        db.rollback()
        raise

    finally:
        await file.close()


@router.get(
    "/tickets/{ticket_id}/attachments",
    response_model=list[AttachmentResponse],
)
def get_ticket_attachments(
    ticket_id: int,
    db: DbSession,
    current_user: CurrentUser,
):
    ticket = db.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    check_ticket_access(ticket, current_user)

    return (
        db.query(Attachment)
        .filter(Attachment.ticket_id == ticket_id)
        .order_by(Attachment.created_at.asc())
        .all()
    )


@router.get("/attachments/{attachment_id}/download")
def download_attachment(
    attachment_id: int,
    db: DbSession,
    current_user: CurrentUser,
):
    attachment = db.get(Attachment, attachment_id)

    if attachment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found",
        )

    ticket = db.get(Ticket, attachment.ticket_id)
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    check_ticket_access(ticket, current_user)

    path = Path(attachment.file_path)

    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on server",
        )

    return FileResponse(
        path=path,
        filename=attachment.filename,
        media_type=attachment.content_type or "application/octet-stream",
    )