from sqlalchemy.orm import Session
from passlib.context import CryptContext

from app.core.config import settings
from app.models.user import User, UserRole

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def init_db(db: Session) -> None:
    existing = db.query(User).filter(User.email == settings.FIRST_SUPERUSER_EMAIL).first()
    if existing:
        print(f"[seed] Admin already exists: {existing.email}")
        return

    admin = User(
        email=settings.FIRST_SUPERUSER_EMAIL,
        password_hash=pwd_context.hash(settings.FIRST_SUPERUSER_PASSWORD),
        role=UserRole.admin,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    print(f"[seed] Admin created: {admin.email}")
