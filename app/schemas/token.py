from pydantic import BaseModel, EmailStr, model_validator

from app.core.security import normalize_digits
from app.schemas.user import UserRead


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserRead | None = None


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class LoginRequest(BaseModel):
    student_number: str | None = None
    employee_number: str | None = None
    admin_id: str | None = None
    username: str | None = None
    email: EmailStr | None = None
    password: str

    @model_validator(mode="after")
    def ensure_single_identifier(self) -> "LoginRequest":
        provided = [
            v for v in (
                self.student_number,
                self.employee_number,
                self.admin_id,
                self.username,
                self.email,
            )
            if v is not None and str(v).strip() != ""
        ]
        if not provided:
            raise ValueError("وارد کردن شماره شناسایی یا نام کاربری الزامی است.")
        if self.student_number and self.employee_number:
            raise ValueError("فقط یکی از شماره دانشجویی یا شماره پرسنلی باید ارسال شود.")
        return self

    @property
    def resolved_login_key(self) -> str:
        raw = (
            self.student_number
            or self.employee_number
            or self.admin_id
            or self.username
            or self.email
            or ""
        )
        return normalize_digits(str(raw).strip())
