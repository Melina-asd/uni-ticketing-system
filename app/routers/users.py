from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.core.security import get_password_hash
from app.crud import crud_department, crud_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserAdminCreate, UserAdminUpdate, UserRead, UserSelfUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead)
def read_current_user_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me/password", response_model=UserRead)
def update_own_password(
    payload: UserSelfUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    current_user.password_hash = get_password_hash(payload.password)
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/", response_model=list[UserRead])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    role: UserRole | None = None,
    department_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return crud_user.get_users(
        db, skip=skip, limit=limit, role=role, department_id=department_id
    )


@router.post("/", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    user_in: UserAdminCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    if crud_user.get_user_by_email(db, user_in.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="این ایمیل قبلاً در سامانه ثبت شده است.",
        )
    if user_in.department_id is not None:
        if not crud_department.get_department(db, user_in.department_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="دپارتمان انتخاب‌شده وجود ندارد.",
            )
    hashed_pw = get_password_hash(user_in.password)
    return crud_user.create_user_by_admin(db, user_in, hashed_pw)


@router.get("/{user_id}", response_model=UserRead)
def read_user_by_id(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    user = crud_user.get_user(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="کاربر مورد نظر یافت نشد.",
        )
    return user


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    user_in: UserAdminUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    user = crud_user.get_user(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="کاربر مورد نظر یافت نشد.",
        )
    if user_in.email and user_in.email.lower().strip() != user.email:
        if crud_user.get_user_by_email(db, user_in.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="این ایمیل قبلاً توسط کاربر دیگری ثبت شده است.",
            )
    update_fields = user_in.model_dump(exclude_unset=True)
    if "department_id" in update_fields and update_fields["department_id"] is not None:
        if not crud_department.get_department(db, update_fields["department_id"]):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="دپارتمان انتخاب‌شده وجود ندارد.",
            )
    hashed_pw = get_password_hash(user_in.password) if user_in.password else None
    return crud_user.update_user_by_admin(db, user, user_in, hashed_pw)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    if current_admin.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ادمین نمی‌تواند حساب کاربری خودش را حذف کند.",
        )
    user = crud_user.get_user(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="کاربر مورد نظر یافت نشد.",
        )
    crud_user.delete_user(db, user)
