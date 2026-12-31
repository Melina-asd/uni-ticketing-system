from sqlalchemy.orm import Session
from uuid import uuid4
from app.models.ticket_history import TicketHistory
from app.models.ticket import Ticket, TicketStatus, TicketPriority
from app.schemas.ticket import TicketCreate
from app.models.ticket_referral import TicketReferral


def create_ticket(
    db: Session,
    ticket_data: TicketCreate,
    student_id: int
) -> Ticket:
    """Create a new ticket with a unique tracking number."""

    tracking_number = f"TKT-{uuid4().hex[:12].upper()}"

    new_ticket = Ticket(
        **ticket_data.model_dump(),
        student_id=student_id,
        tracking_number=tracking_number
    )

    db.add(new_ticket)

    try:
        db.commit()
        db.refresh(new_ticket)
    except Exception:
        db.rollback()
        raise

    return new_ticket


def get_ticket_by_id(
    db: Session,
    ticket_id: int
) -> Ticket | None:
    """Get a ticket by its ID."""

    return db.query(Ticket).filter(
        Ticket.id == ticket_id
    ).first()


def get_tickets(
    db: Session,
    student_id: int | None = None,
    assigned_to: int | None = None,
    department_id: int | None = None,
    unassigned_only: bool = False,
    include_unassigned: bool = False,
    status: TicketStatus | None = None,
    priority: TicketPriority | None = None,
    skip: int = 0,
    limit: int = 100,
    paginate: bool = True,
) -> list[Ticket]:
    """Get tickets with optional filters."""

    query = db.query(Ticket)

    if student_id is not None:
        query = query.filter(Ticket.student_id == student_id)

    if department_id is not None:
        query = query.filter(Ticket.department_id == department_id)

    if include_unassigned and assigned_to is not None:
        query = query.filter(
            (Ticket.assigned_to == assigned_to)
            | (Ticket.assigned_to.is_(None))
        )
    else:
        if assigned_to is not None:
            query = query.filter(Ticket.assigned_to == assigned_to)

        if unassigned_only:
            query = query.filter(Ticket.assigned_to.is_(None))

    if status is not None:
        query = query.filter(Ticket.status == status)

    if priority is not None:
        query = query.filter(Ticket.priority == priority)

    query = query.order_by(
        Ticket.created_at.desc(),
        Ticket.id.desc()
    )

    if paginate:
        query = query.offset(skip).limit(limit)

    return query.all()

def get_referred_tickets(
    db: Session,
    staff_id: int,
    department_id: int,
    status: TicketStatus | None = None,
    priority: TicketPriority | None = None,
) -> list[Ticket]:
    """Get tickets previously referred by this staff member."""

    query = (
        db.query(Ticket)
        .join(
            TicketReferral,
            TicketReferral.ticket_id == Ticket.id
        )
        .filter(
            TicketReferral.referred_by == staff_id,
            Ticket.department_id == department_id,
        )
        .distinct()
    )

    if status is not None:
        query = query.filter(Ticket.status == status)

    if priority is not None:
        query = query.filter(Ticket.priority == priority)

    return query.order_by(Ticket.created_at.desc()).all()

def update_ticket_status(
    db: Session,
    ticket_id: int,
    new_status: TicketStatus,
    changed_by: int,
) -> Ticket | None:
    """Update ticket status and record its history."""

    ticket = get_ticket_by_id(db, ticket_id)

    if ticket is None:
        return None

    old_status = ticket.status

    # Do not create history if status has not changed.
    if old_status == new_status:
        return ticket

    history = TicketHistory(
        ticket_id=ticket.id,
        changed_by=changed_by,
        old_status=old_status.value,
        new_status=new_status.value,
    )

    ticket.status = new_status
    db.add(history)

    try:
        db.commit()
        db.refresh(ticket)
    except Exception:
        db.rollback()
        raise

    return ticket


def assign_ticket(
    db: Session,
    ticket_id: int,
    assigned_to: int | None
) -> Ticket | None:
    """Assign or unassign a ticket."""

    ticket = get_ticket_by_id(db, ticket_id)

    if ticket is None:
        return None

    ticket.assigned_to = assigned_to

    db.commit()
    db.refresh(ticket)

    return ticket