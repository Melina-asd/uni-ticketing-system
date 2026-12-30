from fastapi import APIRouter, HTTPException, status , Depends
from sqlalchemy import select

from app.core.dependencies import DbSession, get_current_admin
from app.crud.crud_user import (
    create_user,
    get_user_by_id,
    get_user_by_email,
    get_users,
    update_user,
)
from app.models.department import Department
from app.models.user import User, UserRole
from app.schemas.user import UserAdminCreate, UserAdminUpdate, UserRead


router = APIRouter(prefix="/users", tags=["users"])


def validate_department(db: DbSession, department_id: int | None) -> None:
    if department_id is not None and db.get(Department, department_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department not found",
        )


def validate_queue_coordinator(
    db: DbSession,
    *,
    role: UserRole,
    department_id: int | None,
    is_active: bool,
    coordinates_queue: bool,
    exclude_user_id: int | None = None,
) -> None:
    if not coordinates_queue:
        return

    if role != UserRole.staff:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only staff members can coordinate a department queue",
        )

    if not is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An inactive staff member cannot coordinate the queue",
        )

    if department_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A queue coordinator must belong to a department",
        )

    stmt = select(User).where(
        User.department_id == department_id,
        User.coordinates_queue.is_(True),
        User.is_active.is_(True),
    )

    if exclude_user_id is not None:
        stmt = stmt.where(User.id != exclude_user_id)

    existing_coordinator = db.scalar(stmt)

    if existing_coordinator:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This department already has an active queue coordinator",
        )


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def create_user_by_admin(
    user_in: UserAdminCreate,
    db: DbSession,
    admin: User =Depends(get_current_admin),
):
    if get_user_by_email(db, user_in.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    validate_department(db, user_in.department_id)

    validate_queue_coordinator(
        db,
        role=user_in.role,
        department_id=user_in.department_id,
        is_active=user_in.is_active,
        coordinates_queue=user_in.coordinates_queue,
    )

    return create_user(db, user_in)


@router.get(
    "",
    response_model=list[UserRead],
)
def read_users(
    db: DbSession,
    skip: int = 0,
    limit: int = 100,
    admin: User =Depends(get_current_admin),
):
    return get_users(db, skip=skip, limit=limit)


@router.patch(
    "/{user_id}",
    response_model=UserRead,
)
def update_user_by_admin(
    user_id: int,
    user_in: UserAdminUpdate,
    db: DbSession,
    admin: User =Depends(get_current_admin),
):
    db_user = get_user_by_id(db, user_id)

    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    update_data = user_in.model_dump(exclude_unset=True)

    if update_data.get("email") is not None:
        existing_user = get_user_by_email(db, update_data["email"])
        if existing_user and existing_user.id != user_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )
    new_role = update_data.get("role", db_user.role)
    new_department_id = update_data.get(
        "department_id", db_user.department_id
    )
    new_is_active = update_data.get("is_active", db_user.is_active)
    new_coordinates_queue = update_data.get(
        "coordinates_queue", db_user.coordinates_queue
    )

    validate_department(db, new_department_id)

    if new_role != UserRole.staff or not new_is_active:
        new_coordinates_queue = False

    validate_queue_coordinator(
        db,
        role=new_role,
        department_id=new_department_id,
        is_active=new_is_active,
        coordinates_queue=new_coordinates_queue,
        exclude_user_id=user_id,
    )

    if "coordinates_queue" in update_data:
        update_data["coordinates_queue"] = new_coordinates_queue
    elif new_coordinates_queue != db_user.coordinates_queue:
        update_data["coordinates_queue"] = new_coordinates_queue

    updated_data = UserAdminUpdate(**update_data)

    return update_user(db, db_user, updated_data)