from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import UserRole


class UserBase(BaseModel):
    email: EmailStr


class UserRegister(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.student
    department_id: int | None = None
    is_active: bool = True
    coordinates_queue: bool = False


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role: UserRole | None = None
    department_id: int | None = None
    is_active: bool | None = None
    coordinates_queue: bool | None = None


class UserRead(UserBase):
    id: int
    role: UserRole
    department_id: int | None = None
    is_active: bool
    coordinates_queue: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserAdminCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole = UserRole.student
    department_id: int | None = None
    is_active: bool = True
    coordinates_queue: bool = False


class UserAdminUpdate(BaseModel):
    email: EmailStr | None = None
    password: str | None = Field(None, min_length=8, max_length=128)
    role: UserRole | None = None
    department_id: int | None = None
    is_active: bool | None = None
    coordinates_queue: bool | None = None


class UserSelfUpdate(BaseModel):
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=6, max_length=128)