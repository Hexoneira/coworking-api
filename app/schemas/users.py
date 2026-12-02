from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

from app.schemas.auth import User, MembershipSummary


class UserDetailResponse(BaseModel):
    user: User
    memberships: list[dict] = []
    accesses: list[dict] = []
    loans: list[dict] = []


class UpdateProfileRequest(BaseModel):
    firstName: str | None = None
    lastName: str | None = None
    email: EmailStr | None = None


class CreateUserRequest(BaseModel):
    documentNumber: str = Field(min_length=1)
    firstName: str = Field(min_length=1)
    lastName: str = Field(min_length=1)
    email: EmailStr
    globalRole: str
    primaryGroupId: str
    temporaryPassword: str = Field(min_length=12)


class UpdateUserRequest(BaseModel):
    firstName: str | None = None
    lastName: str | None = None
    email: EmailStr | None = None
    globalRole: str | None = None
    primaryGroupId: str | None = None
    active: bool | None = None


class UserResponse(User):
    pass
