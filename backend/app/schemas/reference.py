from uuid import UUID

from pydantic import EmailStr, Field

from app.schemas.common import ORMModel


class HospitalCreate(ORMModel):
    name: str = Field(min_length=2, max_length=255)
    slug: str = Field(min_length=2, max_length=120)
    address: str | None = Field(default=None, max_length=255)
    timezone: str = Field(default="Asia/Kolkata", max_length=80)
    contact_phone: str | None = Field(default=None, max_length=25)


class HospitalRead(HospitalCreate):
    id: UUID


class DepartmentCreate(ORMModel):
    hospital_id: UUID
    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=2, max_length=20)
    average_consultation_minutes: int = Field(default=12, ge=5, le=90)


class DepartmentRead(DepartmentCreate):
    id: UUID


class DoctorCreate(ORMModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)
    phone: str | None = Field(default=None, max_length=25)
    department_id: UUID
    hospital_id: UUID
    specialization: str | None = Field(default=None, max_length=120)
    room_number: str | None = Field(default=None, max_length=30)
    experience_years: int | None = Field(default=None, ge=0, le=60)
    consultation_fee: float | None = Field(default=None, ge=0)


class DoctorRead(ORMModel):
    user_id: UUID
    profile_id: UUID
    full_name: str
    email: EmailStr
    phone: str | None = None
    department_id: UUID
    department_name: str
    hospital_id: UUID
    hospital_name: str
    specialization: str | None = None
    room_number: str | None = None
    experience_years: int | None = None
    consultation_fee: float | None = None
    is_available: bool
