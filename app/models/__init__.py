from .department import Department
from .user import User, UserRole
from .ticket import Ticket, TicketStatus, TicketPriority
from .message import Message
from .attachment import Attachment
from .ticket_history import TicketHistory
from .ticket_referral import TicketReferral

__all__ = [
    "Department",
    "User",
    "UserRole",
    "Ticket",
    "TicketStatus",
    "TicketPriority",
    "Message",
    "Attachment",
    "TicketHistory",
    "TicketReferral",
]
