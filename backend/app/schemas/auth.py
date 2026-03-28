from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field

from app.models.user import UserRole
from app.schemas.common import ORMModel


class AuthRegisterRequest(ORMModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)
    phone: str | None = Field(default=None, max_length=25)
    role: UserRole = UserRole.PATIENT
    primary_hospital_id: UUID | None = None


class AuthLoginRequest(ORMModel):
    email: EmailStr
    password: str


class UserRead(ORMModel):
    id: UUID
    full_name: str
    email: EmailStr
    phone: str | None = None
    role: UserRole
    is_active: bool
    primary_hospital_id: UUID | None = None
    created_at: datetime


class TokenResponse(ORMModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead
