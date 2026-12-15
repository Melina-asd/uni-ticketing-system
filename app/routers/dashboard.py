from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, func

from app.core.dependencies import CurrentUser, DbSession
from app.models.ticket import Ticket, TicketStatus, TicketPriority
from app.models.user import UserRole
from app.schemas.dashboard import DashboardStats


router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard/stats", response_model=DashboardStats)
def get_dashboard_stats(
    db: DbSession,
    current_user: CurrentUser,
):
    filters = []

    if current_user.role == UserRole.student:
        filters.append(Ticket.student_id == current_user.id)

    elif current_user.role == UserRole.staff:
        if current_user.department_id is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Staff member has no assigned department",
            )

        filters.append(
            Ticket.department_id == current_user.department_id
        )

    def count_tickets(*conditions):
        query = select(func.count(Ticket.id)).where(
            *filters,
            *conditions,
        )
        return db.scalar(query) or 0

    return DashboardStats(
        total_tickets=count_tickets(),
        registered_tickets=count_tickets(
            Ticket.status == TicketStatus.registered
        ),
        in_progress_tickets=count_tickets(
            Ticket.status == TicketStatus.in_progress
        ),
        answered_tickets=count_tickets(
            Ticket.status == TicketStatus.answered
        ),
        closed_tickets=count_tickets(
            Ticket.status == TicketStatus.closed
        ),
        urgent_tickets=count_tickets(
            Ticket.priority == TicketPriority.urgent
        ),
        high_priority_tickets=count_tickets(
            Ticket.priority == TicketPriority.high
        ),
    )