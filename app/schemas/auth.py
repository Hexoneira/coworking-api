from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class MembershipSummary(BaseModel):
    groupId: str
    groupName: str
    groupRole: str
    status: str


class UserSummary(BaseModel):
    id: str
    documentNumber: str
    firstName: str
    lastName: str
    email: EmailStr
    globalRole: str
    active: bool


class AuthSessionResponse(BaseModel):
    user: UserSummary
    memberships: list[MembershipSummary]
    requiresPasswordChange: bool
    csrfToken: str


class LoginRequest(BaseModel):
    documentNumber: str = Field(min_length=1)
    password: str = Field(min_length=1)


class ChangePasswordRequest(BaseModel):
    currentPassword: str = Field(min_length=1)
    newPassword: str = Field(min_length=8)


class LogoutAllRequest(BaseModel):
    password: str = Field(min_length=1)
