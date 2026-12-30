from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.core.security import normalize_digits
from app.models.user import UserRole
from app.schemas.department import DepartmentBasic


class UserRead(BaseModel):
    id: int
    identifier: str
    full_name: str
    email: EmailStr | None = None
    role: UserRole
    is_active: bool
    coordinates_queue: bool = False
    department_id: int | None = None
    department: DepartmentBasic | None = None
    student_number: str | None = None
    employee_number: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def populate_role_numbers(self) -> "UserRead":
        if self.role == UserRole.student:
            self.student_number = self.identifier
        elif self.role == UserRole.staff:
            self.employee_number = self.identifier
        return self


class UserAdminCreate(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=18)
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr | None = None
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole = UserRole.student
    department_id: int | None = None
    is_active: bool = True
    coordinates_queue: bool = False

    @model_validator(mode="after")
    def validate_fields(self) -> "UserAdminCreate":
        self.identifier = normalize_digits(self.identifier.strip())
        self.full_name = self.full_name.strip()
        if not self.identifier.isdigit() or not (3 <= len(self.identifier) <= 18):
            raise ValueError("شماره حساب باید بین ۳ تا ۱۸ رقم عددی باشد.")
        if self.role == UserRole.staff and self.department_id is None:
            raise ValueError("برای کارمند انتخاب دپارتمان الزامی است.")
        if self.role != UserRole.staff:
            self.department_id = None
            self.coordinates_queue = False
        if not self.is_active:
            self.coordinates_queue = False
        return self


class UserAdminUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    department_id: int | None = None
    is_active: bool | None = None
    coordinates_queue: bool | None = None


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)
