from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import config as config_module
from app.core.config import settings
from app.core.security import get_password_hash
from app.models import (  # noqa: F401
    attachment,
    department,
    message,
    ticket,
    ticket_history,
    user,
)
from app.models.department import Department
from app.models.user import User, UserRole

DEFAULT_DEPARTMENTS: tuple[str, ...] = (
    "آموزش",
    "مالی",
    "فناوری اطلاعات (IT)",
    "رفاهی و خوابگاه",
)


def init_db(db: Session) -> None:
    for dept_name in DEFAULT_DEPARTMENTS:
        existing_dept = db.scalar(
            select(Department).where(Department.name == dept_name)
        )
        if not existing_dept:
            db.add(Department(name=dept_name))
            print(f"[seed] Department created: {dept_name}")
    db.commit()

    admin_email = (
        getattr(settings, "FIRST_SUPERUSER_EMAIL", None)
        or getattr(config_module, "FIRST_SUPERUSER_EMAIL", "admin@uniticket.ir")
    ).strip().lower()
    admin_password = (
        getattr(settings, "FIRST_SUPERUSER_PASSWORD", None)
        or getattr(
            config_module, "FIRST_SUPERUSER_PASSWORD", "change-me-superuser"
        )
    )

    existing_admin = db.scalar(select(User).where(User.email == admin_email))
    if existing_admin:
        print(f"[seed] Admin already exists: {existing_admin.email}")
        return

    admin = User(
        email=admin_email,
        password_hash=get_password_hash(admin_password),
        role=UserRole.admin,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    print(f"[seed] Admin created: {admin.email}")
