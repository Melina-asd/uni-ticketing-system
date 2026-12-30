from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.core.security import get_password_hash, normalize_digits, verify_password
from app.models.user import User, UserRole
from app.schemas.user import UserAdminCreate, UserAdminUpdate


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user(db: Session, user_id: int) -> User | None:
    stmt = select(User).options(selectinload(User.department)).where(User.id == user_id)
    return db.scalar(stmt)


get_user_by_id = get_user


def get_user_by_identifier(db: Session, identifier: str) -> User | None:
    normalized = normalize_digits(identifier.strip())
    stmt = select(User).options(selectinload(User.department)).where(User.identifier == normalized)
    return db.scalar(stmt)


def get_user_by_email(db: Session, email: str) -> User | None:
    normalized = normalize_email(email)
    stmt = select(User).options(selectinload(User.department)).where(User.email == normalized)
    return db.scalar(stmt)


def get_users(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    role: UserRole | None = None,
    department_id: int | None = None,
) -> list[User]:
    stmt = select(User).options(selectinload(User.department)).order_by(User.id.asc())
    if role is not None:
        stmt = stmt.where(User.role == role)
    if department_id is not None:
        stmt = stmt.where(User.department_id == department_id)
    stmt = stmt.offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def _clear_other_queue_coordinators(db: Session, department_id: int, exclude_user_id: int | None = None) -> None:
    stmt = (
        update(User)
        .where(User.department_id == department_id, User.role == UserRole.staff, User.coordinates_queue.is_(True))
        .values(coordinates_queue=False)
    )
    if exclude_user_id is not None:
        stmt = stmt.where(User.id != exclude_user_id)
    db.execute(stmt)


def create_user_by_admin(db: Session, user_in: UserAdminCreate, hashed_password: str | None = None) -> User:
    will_coordinate = (
        user_in.role == UserRole.staff
        and user_in.is_active
        and user_in.coordinates_queue
        and user_in.department_id is not None
    )
    if will_coordinate and user_in.department_id is not None:
        _clear_other_queue_coordinators(db, user_in.department_id)

    db_user = User(
        identifier=normalize_digits(user_in.identifier),
        full_name=user_in.full_name.strip(),
        email=normalize_email(user_in.email) if user_in.email else None,
        password_hash=hashed_password or get_password_hash(user_in.password),
        role=user_in.role,
        is_active=user_in.is_active,
        coordinates_queue=will_coordinate,
        department_id=user_in.department_id if user_in.role == UserRole.staff else None,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user_by_admin(
    db: Session,
    db_user: User,
    user_in: UserAdminUpdate,
    hashed_password: str | None = None,
) -> User:
    update_data = user_in.model_dump(exclude_unset=True)

    if "full_name" in update_data and update_data["full_name"] is not None:
        db_user.full_name = update_data["full_name"].strip()
    if "email" in update_data:
        db_user.email = normalize_email(update_data["email"]) if update_data["email"] else None
    if hashed_password is not None:
        db_user.password_hash = hashed_password
    elif "password" in update_data and update_data["password"]:
        db_user.password_hash = get_password_hash(update_data["password"])

    if "is_active" in update_data and update_data["is_active"] is not None:
        db_user.is_active = update_data["is_active"]

    if db_user.role == UserRole.staff:
        if "department_id" in update_data and update_data["department_id"] is not None:
            db_user.department_id = update_data["department_id"]
        if "coordinates_queue" in update_data and update_data["coordinates_queue"] is not None:
            db_user.coordinates_queue = update_data["coordinates_queue"]
        if not db_user.is_active:
            db_user.coordinates_queue = False
        if db_user.coordinates_queue and db_user.department_id is not None:
            _clear_other_queue_coordinators(db, db_user.department_id, exclude_user_id=db_user.id)
    else:
        db_user.department_id = None
        db_user.coordinates_queue = False

    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def delete_user(db: Session, db_user: User) -> None:
    db.delete(db_user)
    db.commit()


def authenticate_user(
    db: Session,
    login_key: str,
    password: str,
    expected_role: UserRole | None = None,
) -> User | None:
    cleaned = normalize_digits(login_key.strip())
    user = get_user_by_identifier(db, cleaned)
    if user is None and "@" in cleaned:
        user = get_user_by_email(db, cleaned)
    if not user or not user.is_active:
        return None
    if expected_role is not None and user.role != expected_role:
        return None
    if user.role == UserRole.staff and (user.department is None or not user.department.is_active):
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
