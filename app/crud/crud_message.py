from sqlalchemy.orm import Session

from app.models.message import Message
from app.schemas.message import MessageCreate


def create_message(
    db: Session,
    ticket_id: int,
    sender_id: int,
    message_data: MessageCreate
) -> Message:
    """Create a new message for a ticket."""

    new_message = Message(
        body=message_data.body,
        ticket_id=ticket_id,
        sender_id=sender_id
    )

    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    return new_message


def get_message_by_id(
    db: Session,
    message_id: int
) -> Message | None:
    """Get a message by its ID."""

    return db.query(Message).filter(
        Message.id == message_id
    ).first()


def get_messages_by_ticket(
    db: Session,
    ticket_id: int,
    skip: int = 0,
    limit: int = 100
) -> list[Message]:
    """Get all messages belonging to a ticket."""

    return (
        db.query(Message)
        .filter(Message.ticket_id == ticket_id)
        .order_by(Message.created_at.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )