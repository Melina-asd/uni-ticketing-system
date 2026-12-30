from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DepartmentStaffSummary(BaseModel):
    id: str
    name: str


class DepartmentBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, description="نام یکتای دپارتمان")


class DepartmentCreate(DepartmentBase):
    is_active: bool = True


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    is_active: bool | None = None


class DepartmentBasic(BaseModel):
    id: int
    name: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class DepartmentRead(DepartmentBase):
    id: int
    is_active: bool
    staff: list[DepartmentStaffSummary] = Field(default_factory=list)
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
