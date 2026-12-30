from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.crud import crud_department
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.department import DepartmentCreate, DepartmentRead, DepartmentUpdate

router = APIRouter(prefix="/departments", tags=["departments"])


@router.get("/", response_model=list[DepartmentRead])
def list_departments(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    include_inactive: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    show_inactive = include_inactive and current_user.role == UserRole.admin
    departments = crud_department.get_departments(
        db, skip=skip, limit=limit, include_inactive=show_inactive
    )
    return [crud_department.serialize_department(d) for d in departments]


@router.get("/{department_id}", response_model=DepartmentRead)
def read_department(
    department_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    department = crud_department.get_department(db, department_id)
    if not department or (not department.is_active and current_user.role != UserRole.admin):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="دپارتمان مورد نظر یافت نشد.")
    return crud_department.serialize_department(department)


@router.post("/", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_new_department(
    department_in: DepartmentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    if crud_department.get_department_by_name(db, department_in.name):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="این دپارتمان قبلاً ثبت شده است.")
    created = crud_department.create_department(db, department_in)
    return crud_department.serialize_department(created)


@router.patch("/{department_id}", response_model=DepartmentRead)
def update_existing_department(
    department_id: int,
    department_in: DepartmentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    department = crud_department.get_department(db, department_id)
    if not department:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="دپارتمان مورد نظر یافت نشد.")
    if department_in.name is not None and department_in.name.strip() != department.name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="نام دپارتمان پس از ایجاد قابل تغییر نیست.")
    if department_in.is_active is False and department.is_active:
        if crud_department.department_has_active_staff_or_open_tickets(db, department.id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="دپارتمان دارای کارمند فعال یا تیکت باز است.",
            )
    updated = crud_department.update_department(db, department, department_in)
    return crud_department.serialize_department(updated)


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_department(
    department_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    department = crud_department.get_department(db, department_id)
    if not department:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="دپارتمان مورد نظر یافت نشد.")
    if department.users or department.tickets:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="امکان حذف دپارتمان دارای کاربر یا تیکت فعال وجود ندارد.",
        )
    crud_department.delete_department(db, department)
