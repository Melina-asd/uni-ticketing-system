from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.crud import crud_department
from app.db.session import get_db
from app.models.user import User
from app.schemas.department import DepartmentCreate, DepartmentRead, DepartmentUpdate

router = APIRouter(prefix="/departments", tags=["departments"])


@router.get("/", response_model=list[DepartmentRead])
def list_departments(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return crud_department.get_departments(db, skip=skip, limit=limit)


@router.get("/{department_id}", response_model=DepartmentRead)
def read_department(
    department_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    department = crud_department.get_department(db, department_id)
    if not department:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="دپارتمان مورد نظر یافت نشد.",
        )
    return department


@router.post("/", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_new_department(
    department_in: DepartmentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    existing = crud_department.get_department_by_name(db, department_in.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="دپارتمانی با این نام از قبل وجود دارد.",
        )
    return crud_department.create_department(db, department_in)


@router.patch("/{department_id}", response_model=DepartmentRead)
def update_existing_department(
    department_id: int,
    department_in: DepartmentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    department = crud_department.get_department(db, department_id)
    if not department:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="دپارتمان مورد نظر یافت نشد.",
        )
    if department_in.name and department_in.name.strip() != department.name:
        duplicate = crud_department.get_department_by_name(db, department_in.name)
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="دپارتمانی با این نام از قبل وجود دارد.",
            )
    return crud_department.update_department(db, department, department_in)


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_department(
    department_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    department = crud_department.get_department(db, department_id)
    if not department:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="دپارتمان مورد نظر یافت نشد.",
        )
    if department.users or department.tickets:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="امکان حذف دپارتمان دارای کاربر یا تیکت فعال وجود ندارد.",
        )
    crud_department.delete_department(db, department)
