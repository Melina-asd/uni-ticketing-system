from sqlalchemy.orm import Session

from app.models.ticket import Ticket, TicketStatus, TicketPriority
from app.schemas.dashboard import DashboardStats


def get_dashboard_stats(db: Session) -> DashboardStats:
    """Calculate ticket statistics for the dashboard."""

    total_tickets = db.query(Ticket).count()

    registered_tickets = db.query(Ticket).filter(
        Ticket.status == TicketStatus.registered
    ).count()

    in_progress_tickets = db.query(Ticket).filter(
        Ticket.status == TicketStatus.in_progress
    ).count()

    answered_tickets = db.query(Ticket).filter(
        Ticket.status == TicketStatus.answered
    ).count()

    closed_tickets = db.query(Ticket).filter(
        Ticket.status == TicketStatus.closed
    ).count()

    urgent_tickets = db.query(Ticket).filter(
        Ticket.priority == TicketPriority.urgent
    ).count()

    high_priority_tickets = db.query(Ticket).filter(
        Ticket.priority == TicketPriority.high
    ).count()

    return DashboardStats(
        total_tickets=total_tickets,
        registered_tickets=registered_tickets,
        in_progress_tickets=in_progress_tickets,
        answered_tickets=answered_tickets,
        closed_tickets=closed_tickets,
        urgent_tickets=urgent_tickets,
        high_priority_tickets=high_priority_tickets
    )