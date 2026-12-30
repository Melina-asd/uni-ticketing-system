from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError
from sqlalchemy import select

from app.core.dependencies import CurrentUser, DbSession
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.crud.crud_user import authenticate_user
from app.models.user import User, UserRole
from app.schemas.token import LoginRequest, Token, TokenRefreshRequest
from app.schemas.user import PasswordChangeRequest, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


def _issue_tokens(user: User) -> Token:
    return Token(
        access_token=create_access_token(user.id, user.role.value),
        refresh_token=create_refresh_token(user.id),
        user=UserRead.model_validate(user),
    )


@router.post("/login", response_model=Token)
def login_json(credentials: LoginRequest, db: DbSession) -> Token:
    expected_role: UserRole | None = None
    if credentials.student_number:
        expected_role = UserRole.student
    elif credentials.employee_number:
        expected_role = UserRole.staff
    elif credentials.admin_id:
        expected_role = UserRole.admin

    user = authenticate_user(
        db,
        credentials.resolved_login_key,
        credentials.password,
        expected_role=expected_role,
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="مشخصات ورود یا رمز عبور نامعتبر است.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _issue_tokens(user)


@router.post("/login/json", response_model=Token, include_in_schema=False)
def login_json_alias(credentials: LoginRequest, db: DbSession) -> Token:
    return login_json(credentials, db)


@router.post("/login/form", response_model=Token)
def login_form(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
) -> Token:
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="مشخصات ورود یا رمز عبور نامعتبر است.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _issue_tokens(user)


@router.post("/refresh", response_model=Token)
def refresh_access_token(body: TokenRefreshRequest, db: DbSession) -> Token:
    try:
        payload = decode_token(body.refresh_token)
    except JWTError:
        payload = None

    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="توکن بازیابی نامعتبر یا منقضی شده است.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    sub = payload.get("sub")
    if sub is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="توکن بازیابی فاقد شناسه کاربر است.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    sub_str = str(sub)
    if sub_str.isdigit():
        user = db.get(User, int(sub_str))
    else:
        user = db.scalar(select(User).where((User.identifier == sub_str) | (User.email == sub_str)))

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="کاربر مرتبط با توکن یافت نشد یا غیرفعال است.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return _issue_tokens(user)


@router.get("/me", response_model=UserRead)
def read_current_user(current_user: CurrentUser) -> User:
    return current_user


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: PasswordChangeRequest,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="رمز فعلی نامعتبر است.",
        )
    if not payload.new_password.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="رمز عبور باید حداقل ۸ کاراکتر داشته باشد.",
        )
    if verify_password(payload.new_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="رمز جدید باید با رمز فعلی متفاوت باشد.",
        )
    current_user.password_hash = get_password_hash(payload.new_password)
    db.add(current_user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(_: CurrentUser) -> Response:
    return Response(status_code=status.HTTP_204_NO_CONTENT)
