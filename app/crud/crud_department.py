from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.department import Department
from app.models.ticket import Ticket, TicketStatus
from app.models.user import User, UserRole
from app.schemas.department import DepartmentCreate, DepartmentRead, DepartmentStaffSummary, DepartmentUpdate


def get_department(db: Session, department_id: int) -> Department | None:
    stmt = select(Department).options(selectinload(Department.users)).where(Department.id == department_id)
    return db.scalar(stmt)


def get_department_by_name(db: Session, name: str) -> Department | None:
    stmt = select(Department).where(Department.name == name.strip())
    return db.scalar(stmt)


def get_departments(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    include_inactive: bool = False,
) -> list[Department]:
    stmt = select(Department).options(selectinload(Department.users)).order_by(Department.id.asc())
    if not include_inactive:
        stmt = stmt.where(Department.is_active.is_(True))
    stmt = stmt.offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def serialize_department(dept: Department) -> DepartmentRead:
    active_staff = [
        DepartmentStaffSummary(id=u.identifier, name=u.full_name)
        for u in sorted(dept.users, key=lambda x: x.id)
        if u.role == UserRole.staff and u.is_active and dept.is_active
    ]
    return DepartmentRead(
        id=dept.id,
        name=dept.name,
        is_active=dept.is_active,
        staff=active_staff,
        created_at=dept.created_at,
    )


def department_has_active_staff_or_open_tickets(db: Session, department_id: int) -> bool:
    active_staff = db.scalar(
        select(User.id).where(
            User.department_id == department_id,
            User.role == UserRole.staff,
            User.is_active.is_(True),
        ).limit(1)
    )
    if active_staff is not None:
        return True
    open_ticket = db.scalar(
        select(Ticket.id).where(
            Ticket.department_id == department_id,
            Ticket.status != TicketStatus.closed,
        ).limit(1)
    )
    return open_ticket is not None


def create_department(db: Session, obj_in: DepartmentCreate) -> Department:
    db_obj = Department(name=obj_in.name.strip(), is_active=obj_in.is_active)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def update_department(db: Session, db_obj: Department, obj_in: DepartmentUpdate) -> Department:
    if obj_in.name is not None:
        db_obj.name = obj_in.name.strip()
    if obj_in.is_active is not None:
        db_obj.is_active = obj_in.is_active
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def delete_department(db: Session, db_obj: Department) -> None:
    db.delete(db_obj)
    db.commit()
