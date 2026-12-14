from sqlalchemy.orm import Session

from app.models.attachment import Attachment


def create_attachment(
    db: Session,
    ticket_id: int,
    uploaded_by: int,
    filename: str,
    file_path: str,
    file_size: int | None = None,
    content_type: str | None = None
) -> Attachment:
    """Save attachment information in the database."""

    new_attachment = Attachment(
        filename=filename,
        file_path=file_path,
        file_size=file_size,
        content_type=content_type,
        ticket_id=ticket_id,
        uploaded_by=uploaded_by
    )

    db.add(new_attachment)
    db.commit()
    db.refresh(new_attachment)

    return new_attachment


def get_attachment_by_id(
    db: Session,
    attachment_id: int
) -> Attachment | None:
    """Get an attachment by its ID."""

    return db.query(Attachment).filter(
        Attachment.id == attachment_id
    ).first()


def get_attachments_by_ticket(
    db: Session,
    ticket_id: int
) -> list[Attachment]:
    """Get all attachments belonging to a ticket."""

    return (
        db.query(Attachment)
        .filter(Attachment.ticket_id == ticket_id)
        .order_by(Attachment.created_at.asc())
        .all()
    )


def delete_attachment(
    db: Session,
    attachment_id: int
) -> bool:
    """Delete attachment metadata from the database."""

    attachment = get_attachment_by_id(db, attachment_id)

    if attachment is None:
        return False

    db.delete(attachment)
    db.commit()

    return True