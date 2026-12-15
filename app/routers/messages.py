from fastapi import APIRouter, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser, DbSession
from app.models.message import Message
from app.models.ticket import Ticket
from app.models.user import UserRole
from app.schemas.message import MessageCreate, MessageResponse

router = APIRouter(tags=["Messages"])


def check_ticket_access(ticket: Ticket, current_user) -> None:
    """Check whether the current user can access this ticket."""

    if current_user.role == UserRole.student:
        allowed = ticket.student_id == current_user.id

    elif current_user.role == UserRole.staff:
        allowed = (
            current_user.department_id is not None
            and ticket.department_id == current_user.department_id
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


@router.get(
    "/tickets/{ticket_id}/messages",
    response_model=list[MessageResponse],
)
def get_ticket_messages(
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
        db.query(Message)
        .filter(Message.ticket_id == ticket_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )


@router.post(
    "/tickets/{ticket_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket_message(
    ticket_id: int,
    message_data: MessageCreate,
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

    message = Message(
        body=message_data.body,
        ticket_id=ticket_id,
        sender_id=current_user.id,
    )

    db.add(message)
    db.commit()
    db.refresh(message)

    return message