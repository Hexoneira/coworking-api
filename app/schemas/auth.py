from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class MembershipSummary(BaseModel):
    groupId: str
    groupName: str
    groupRole: str
    status: str


class User(BaseModel):
    id: str
    documentNumber: str
    firstName: str
    lastName: str
    email: EmailStr
    globalRole: str
    primaryGroupId: str | None = None
    active: bool
    createdAt: datetime | None = None


class AuthSessionResponse(BaseModel):
    user: User
    memberships: list[MembershipSummary]
    requiresPasswordChange: bool
    csrfToken: str


class LoginRequest(BaseModel):
    documentNumber: str = Field(min_length=1)
    password: str = Field(min_length=1)


class ChangePasswordRequest(BaseModel):
    currentPassword: str = Field(min_length=1)
    newPassword: str = Field(min_length=12, max_length=128)


class LogoutAllRequest(BaseModel):
    password: str = Field(min_length=1)


LoginResponse = AuthSessionResponse
SessionResponse = AuthSessionResponse
