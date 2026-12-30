from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import config as config_module
from app.core.config import settings
from app.core.security import get_password_hash
from app.models import attachment, department, message, ticket, ticket_history, user  # noqa: F401
from app.models.department import Department
from app.models.user import User, UserRole

DEFAULT_DEPARTMENTS: tuple[str, ...] = (
    "آموزش",
    "مالی",
    "فناوری اطلاعات",
    "رفاهی و خوابگاه",
)

DEMO_USERS: tuple[dict, ...] = (
    {
        "identifier": "14040001",
        "full_name": "علی رضایی",
        "email": "student@uniticket.ir",
        "password": "00000000",
        "role": UserRole.student,
        "department_name": None,
        "coordinates_queue": False,
    },
    {
        "identifier": "20001",
        "full_name": "مریم احمدی",
        "email": "m.ahmadi@uniticket.ir",
        "password": "11111111",
        "role": UserRole.staff,
        "department_name": "آموزش",
        "coordinates_queue": True,
    },
    {
        "identifier": "20002",
        "full_name": "سارا کریمی",
        "email": "s.karimi@uniticket.ir",
        "password": "11111111",
        "role": UserRole.staff,
        "department_name": "آموزش",
        "coordinates_queue": False,
    },
    {
        "identifier": "20003",
        "full_name": "رضا محمدی",
        "email": "r.mohammadi@uniticket.ir",
        "password": "11111111",
        "role": UserRole.staff,
        "department_name": "مالی",
        "coordinates_queue": True,
    },
    {
        "identifier": "20004",
        "full_name": "نگار حسینی",
        "email": "n.hosseini@uniticket.ir",
        "password": "11111111",
        "role": UserRole.staff,
        "department_name": "فناوری اطلاعات",
        "coordinates_queue": True,
    },
)


def init_db(db: Session) -> None:
    dept_map: dict[str, Department] = {}
    for dept_name in DEFAULT_DEPARTMENTS:
        dept = db.scalar(select(Department).where(Department.name == dept_name))
        if not dept:
            dept = Department(name=dept_name, is_active=True)
            db.add(dept)
            db.flush()
            print(f"[seed] Department created: {dept_name}")
        dept_map[dept_name] = dept
    db.commit()

    admin_identifier = getattr(settings, "FIRST_SUPERUSER_IDENTIFIER", "90001")
    admin_email = (
        getattr(settings, "FIRST_SUPERUSER_EMAIL", None)
        or getattr(config_module, "FIRST_SUPERUSER_EMAIL", "admin@uniticket.ir")
    ).strip().lower()
    admin_password = (
        getattr(settings, "FIRST_SUPERUSER_PASSWORD", None)
        or getattr(config_module, "FIRST_SUPERUSER_PASSWORD", "AdminDemo42")
    )

    existing_admin = db.scalar(
        select(User).where((User.identifier == admin_identifier) | (User.email == admin_email))
    )
    if not existing_admin:
        db.add(
            User(
                identifier=admin_identifier,
                full_name="مدیر سامانه",
                email=admin_email,
                password_hash=get_password_hash(admin_password),
                role=UserRole.admin,
                is_active=True,
                coordinates_queue=False,
            )
        )
        db.commit()
        print(f"[seed] Admin created: {admin_identifier} ({admin_email})")

    for item in DEMO_USERS:
        exists = db.scalar(select(User).where(User.identifier == item["identifier"]))
        if not exists:
            dept_obj = dept_map.get(item["department_name"]) if item["department_name"] else None
            db.add(
                User(
                    identifier=item["identifier"],
                    full_name=item["full_name"],
                    email=item["email"],
                    password_hash=get_password_hash(item["password"]),
                    role=item["role"],
                    is_active=True,
                    coordinates_queue=item["coordinates_queue"],
                    department_id=dept_obj.id if dept_obj else None,
                )
            )
    db.commit()
