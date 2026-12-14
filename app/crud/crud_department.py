from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.department import Department
from app.schemas.department import DepartmentCreate, DepartmentUpdate

def normalize_department_name(name: str) -> str:
    return name.strip()


def get_department(db: Session, department_id: int) -> Department | None:
    return db.get(Department, department_id)


def get_department_by_name(db: Session, name: str) -> Department | None:
    stmt = select(Department).where(Department.name == name.strip())
    return db.scalar(stmt)


def get_departments(db: Session, skip: int = 0, limit: int = 100) -> list[Department]:
    stmt = select(Department).order_by(Department.id.asc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def create_department(db: Session, obj_in: DepartmentCreate) -> Department:
    db_obj = Department(name=obj_in.name.strip())
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def update_department(
    db: Session, db_obj: Department, obj_in: DepartmentUpdate
) -> Department:
    if obj_in.name is not None:
        db_obj.name = obj_in.name.strip()
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def delete_department(db: Session, db_obj: Department) -> None:
    db.delete(db_obj)
    db.commit()
