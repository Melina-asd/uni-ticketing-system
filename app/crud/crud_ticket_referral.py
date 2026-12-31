from sqlalchemy.orm import Session

from app.models.ticket_referral import TicketReferral
from app.schemas.ticket_referral import TicketReferralCreate


def create_ticket_referral(
    db: Session,
    ticket_id: int,
    referred_by: int,
    from_staff_id: int | None,
    referral_data: TicketReferralCreate,
) -> TicketReferral:
    referral = TicketReferral(
        ticket_id=ticket_id,
        referred_by=referred_by,
        from_staff_id=from_staff_id,
        to_staff_id=referral_data.staff_id,
        reason=referral_data.reason.strip(),
    )

    db.add(referral)
    db.commit()
    db.refresh(referral)

    return referral


def get_referrals_by_ticket(
    db: Session,
    ticket_id: int,
) -> list[TicketReferral]:
    return (
        db.query(TicketReferral)
        .filter(TicketReferral.ticket_id == ticket_id)
        .order_by(TicketReferral.created_at.asc(), TicketReferral.id.asc())
        .all()
    )