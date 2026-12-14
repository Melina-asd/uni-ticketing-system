from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_tickets: int
    registered_tickets: int
    in_progress_tickets: int
    answered_tickets: int
    closed_tickets: int
    urgent_tickets: int
    high_priority_tickets: int