from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.dependencies import (
    CurrentUser,
    DbSession,
    get_current_staff_or_admin,
    get_current_admin,
)
from app.crud import crud_ticket
from app.models.user import User, UserRole
from app.models.ticket import TicketStatus, TicketPriority
from app.schemas.ticket import (
    TicketCreate,
    TicketResponse,
    TicketStatusUpdate,
    TicketAssign,
)
from app.models.department import Department

router = APIRouter(tags=["Tickets"])


@router.post(
    "/tickets",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket(
    ticket_data: TicketCreate,
    db: DbSession,
    current_user: CurrentUser,
):
    department = db.get(Department, ticket_data.department_id)

    if department is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department not found",
        )

    return crud_ticket.create_ticket(
        db=db,
        ticket_data=ticket_data,
        student_id=current_user.id,
    )


@router.get("/tickets", response_model=list[TicketResponse])
def get_tickets(
    db: DbSession,
    current_user: CurrentUser,
    status_filter: TicketStatus | None = Query(default=None, alias="status"),
    priority: TicketPriority | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
):
    filters = {
        "status": status_filter,
        "priority": priority,
        "skip": skip,
        "limit": limit,
    }

    if current_user.role == UserRole.student:
        filters["student_id"] = current_user.id
    elif current_user.role == UserRole.staff:
        if current_user.department_id is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Staff member has no assigned department",
        )

        filters["department_id"] = current_user.department_id

    return crud_ticket.get_tickets(db=db, **filters)


@router.get("/tickets/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    ticket_id: int,
    db: DbSession,
    current_user: CurrentUser,
):
    ticket = crud_ticket.get_ticket_by_id(db, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    if current_user.role == UserRole.student:
        allowed = ticket.student_id == current_user.id
    elif current_user.role == UserRole.staff:
        allowed = (
            current_user.department_id is not None
            and ticket.department_id == current_user.department_id
    )
    else:
        allowed = True

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this ticket",
        )

    return ticket


@router.patch(
    "/tickets/{ticket_id}/status",
    response_model=TicketResponse,
)
def update_ticket_status(
    ticket_id: int,
    data: TicketStatusUpdate,
    db: DbSession,
    current_user: User = Depends(get_current_staff_or_admin),
):
    ticket = crud_ticket.get_ticket_by_id(db, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    # Staff can update only tickets assigned to them.
    if (
        current_user.role == UserRole.staff
        and ticket.assigned_to != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update tickets assigned to you",
        )

    return crud_ticket.update_ticket_status(
        db=db,
        ticket_id=ticket_id,
        new_status=data.status,
        changed_by=current_user.id,
    )

@router.patch(
    "/tickets/{ticket_id}/assign",
    response_model=TicketResponse,
)
def assign_ticket(
    ticket_id: int,
    data: TicketAssign,
    db: DbSession,
    current_user: User = Depends(get_current_admin),
):
    ticket = crud_ticket.get_ticket_by_id(db, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    if data.assigned_to is not None:
        assignee = db.get(User, data.assigned_to)

        if assignee is None or assignee.role not in (
            UserRole.staff,
            UserRole.admin,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid assignee",
            )

    return crud_ticket.assign_ticket(
        db=db,
        ticket_id=ticket_id,
        assigned_to=data.assigned_to,
    )