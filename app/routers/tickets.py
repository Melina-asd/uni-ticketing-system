from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from app.core.dependencies import (
    CurrentUser,
    DbSession,
    get_current_staff_or_admin,
    get_current_admin,
)
from app.crud import crud_ticket
from app.models.user import User, UserRole
from app.models.ticket import TicketStatus, TicketPriority
from app.schemas.user import UserRead
from app.schemas.ticket import (
    TicketCreate,
    TicketResponse,
    TicketStatusUpdate,
    TicketAssign,
)
from app.crud import crud_ticket_referral
from app.schemas.ticket_referral import (
    TicketReferralCreate,
    TicketReferralResponse,
)
from app.models.ticket_referral import TicketReferral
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

        if current_user.coordinates_queue:
            filters["department_id"] = current_user.department_id
            filters["assigned_to"] = current_user.id
            filters["include_unassigned"] = True
        else:
            filters["assigned_to"] = current_user.id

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
            and (
                ticket.assigned_to == current_user.id
                or (
                    current_user.coordinates_queue
                    and ticket.assigned_to is None
                )
            )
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
    current_user: User = Depends(get_current_staff_or_admin),
):
    ticket = crud_ticket.get_ticket_by_id(db, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    # Queue coordinator can only claim unassigned tickets
    # from their own department.
    if current_user.role == UserRole.staff:
        if not current_user.coordinates_queue:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only queue coordinators can claim tickets",
            )

        if ticket.department_id != current_user.department_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Ticket belongs to another department",
            )

        if ticket.assigned_to is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ticket is already assigned",
            )

        if data.assigned_to != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Queue coordinator can only assign ticket to themselves",
            )

    # Admin can assign or unassign tickets.
    elif current_user.role == UserRole.admin:
        if data.assigned_to is not None:
            assignee = db.get(User, data.assigned_to)

            if assignee is None or assignee.role != UserRole.staff:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid staff assignee",
                )

            if assignee.department_id != ticket.department_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Assignee must belong to the ticket department",
                )

    return crud_ticket.assign_ticket(
        db=db,
        ticket_id=ticket_id,
        assigned_to=data.assigned_to,
    )
    
@router.get(
    "/tickets/{ticket_id}/available-staff",
    response_model=list[UserRead],
)
def get_available_staff(
    ticket_id: int,
    db: DbSession,
    current_user: User = Depends(get_current_staff_or_admin),
):
    ticket = crud_ticket.get_ticket_by_id(db, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    # Staff can only access staff list for tickets
    # in their own department and within their permissions.
    if current_user.role == UserRole.staff:
        if ticket.department_id != current_user.department_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Ticket belongs to another department",
            )

        if (
            ticket.assigned_to != current_user.id
            and not (
                current_user.coordinates_queue
                and ticket.assigned_to is None
            )
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this ticket",
            )

    stmt = (
        select(User)
        .where(
            User.role == UserRole.staff,
            User.department_id == ticket.department_id,
            User.is_active.is_(True),
        )
        .order_by(User.id)
    )
    return list(db.scalars(stmt).all())

@router.post(
    "/tickets/{ticket_id}/referrals",
    response_model=TicketReferralResponse,
    status_code=status.HTTP_201_CREATED,
)
def refer_ticket(
    ticket_id: int,
    data: TicketReferralCreate,
    db: DbSession,
    current_user: User = Depends(get_current_staff_or_admin),
):
    ticket = crud_ticket.get_ticket_by_id(db, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    if current_user.role == UserRole.staff:
        if ticket.department_id != current_user.department_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Ticket belongs to another department",
            )

        if ticket.assigned_to != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only refer tickets assigned to you",
            )

    if data.staff_id is not None:
        target_staff = db.get(User, data.staff_id)

        if (
            target_staff is None
            or target_staff.role != UserRole.staff
            or not target_staff.is_active
            or target_staff.department_id != ticket.department_id
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Target staff must be active and belong to the ticket department",
            )

        if target_staff.id == ticket.assigned_to:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ticket is already assigned to this staff member",
            )

    old_assignee = ticket.assigned_to

    referral = TicketReferral(
        ticket_id=ticket.id,
        referred_by=current_user.id,
        from_staff_id=old_assignee,
        to_staff_id=data.staff_id,
        reason=data.reason.strip(),
    )

    ticket.assigned_to = data.staff_id
    ticket.current_stage += 1

    try:
        db.add(referral)
        db.commit()
        db.refresh(referral)
    except Exception:
        db.rollback()
        raise

    return referral

@router.get(
    "/tickets/{ticket_id}/referrals",
    response_model=list[TicketReferralResponse],
)
def get_ticket_referrals(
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

    # Check ticket access.
    if current_user.role == UserRole.student:
        allowed = ticket.student_id == current_user.id

    elif current_user.role == UserRole.staff:
        allowed = (
            current_user.department_id == ticket.department_id
            and (
                ticket.assigned_to == current_user.id
                or (
                    current_user.coordinates_queue
                    and ticket.assigned_to is None
                )
            )
        )

    else:
        allowed = True

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this ticket",
        )

    return crud_ticket_referral.get_referrals_by_ticket(
        db=db,
        ticket_id=ticket_id,
    )