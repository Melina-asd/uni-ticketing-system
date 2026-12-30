from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.core.security import get_password_hash, verify_password
from app.crud import crud_department, crud_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.user import PasswordChangeRequest, UserAdminCreate, UserAdminUpdate, UserRead

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead)
def read_current_user_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me/password", response_model=UserRead)
def update_own_password(
    payload: PasswordChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="رمز فعلی نامعتبر است.")
    if verify_password(payload.new_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="رمز جدید باید با رمز فعلی متفاوت باشد.")
    current_user.password_hash = get_password_hash(payload.new_password)
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/", response_model=list[UserRead])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    role: UserRole | None = None,
    department_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return crud_user.get_users(db, skip=skip, limit=limit, role=role, department_id=department_id)


@router.post("/", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    user_in: UserAdminCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    if user_in.role == UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ایجاد حساب مدیر سامانه از این مسیر مجاز نیست.",
        )
    if crud_user.get_user_by_identifier(db, user_in.identifier):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="این شماره حساب قبلاً ثبت شده است.",
        )
    if user_in.email and crud_user.get_user_by_email(db, user_in.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="این ایمیل قبلاً در سامانه ثبت شده است.",
        )
    if user_in.department_id is not None:
        dept = crud_department.get_department(db, user_in.department_id)
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="دپارتمان انتخاب‌شده وجود ندارد.")
        if user_in.is_active and not dept.is_active:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="دپارتمان فعال انتخاب کنید.")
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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="کاربر مورد نظر یافت نشد.")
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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="کاربر مورد نظر یافت نشد.")
    if user.role == UserRole.admin:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="حساب مدیر سامانه قابل ویرایش نیست.")
    if user_in.email and user_in.email.lower().strip() != user.email:
        if crud_user.get_user_by_email(db, user_in.email):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="این ایمیل قبلاً توسط کاربر دیگری ثبت شده است.")

    update_fields = user_in.model_dump(exclude_unset=True)
    target_dept_id = update_fields.get("department_id", user.department_id)
    target_active = update_fields.get("is_active", user.is_active)

    if user.role == UserRole.staff and target_dept_id is not None:
        dept = crud_department.get_department(db, target_dept_id)
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="دپارتمان انتخاب‌شده وجود ندارد.")
        if target_active and not dept.is_active:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="دپارتمان فعال انتخاب کنید.")

    hashed_pw = get_password_hash(user_in.password) if user_in.password else None
    return crud_user.update_user_by_admin(db, user, user_in, hashed_pw)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    if current_admin.id == user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ادمین نمی‌تواند حساب کاربری خودش را حذف کند.")
    user = crud_user.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="کاربر مورد نظر یافت نشد.")
    crud_user.delete_user(db, user)
