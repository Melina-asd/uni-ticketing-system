from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.models.user import User, UserRole
from app.schemas.user import (
    UserCreate,
    UserRegister,
    UserUpdate,
    UserAdminCreate,
    UserAdminUpdate,
)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_email(db: Session, email: str) -> User | None:
    normalized = normalize_email(email)
    return db.scalar(select(User).where(User.email == normalized))


def get_users(db: Session, skip: int = 0, limit: int = 100) -> list[User]:
    stmt = select(User).order_by(User.id).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def create_user(
    db: Session,
    user_in: UserCreate | UserRegister | UserAdminCreate,
    *,
    role: UserRole | None = None,
    department_id: int | None = None,
) -> User:
    resolved_role = (
        role
        if role is not None
        else getattr(user_in, "role", UserRole.student)
    )
    resolved_department_id = (
        department_id
        if department_id is not None
        else getattr(user_in, "department_id", None)
    )

    db_user = User(
        email=normalize_email(user_in.email),
        password_hash=get_password_hash(user_in.password),
        role=resolved_role,
        department_id=resolved_department_id,
        is_active=getattr(user_in, "is_active", True),
        coordinates_queue=getattr(user_in, "coordinates_queue", False),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user(
    db: Session,
    db_user: User,
    user_in: UserUpdate | UserAdminUpdate
) -> User:
    update_data = user_in.model_dump(exclude_unset=True)

    if "email" in update_data and update_data["email"] is not None:
        db_user.email = normalize_email(update_data["email"])
    if "password" in update_data and update_data["password"] is not None:
        db_user.password_hash = get_password_hash(update_data["password"])
    if "role" in update_data and update_data["role"] is not None:
        db_user.role = update_data["role"]
    if "department_id" in update_data:
        db_user.department_id = update_data["department_id"]
    if "is_active" in update_data and update_data["is_active"] is not None:
        db_user.is_active = update_data["is_active"]
    if "coordinates_queue" in update_data and update_data["coordinates_queue"] is not None:
        db_user.coordinates_queue = update_data["coordinates_queue"]

    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None
    return user