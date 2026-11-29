from __future__ import annotations
from datetime import datetime
from pydantic import BaseModel, Field

class Group(BaseModel):
    id: str
    name: str
    description: str | None = None
    active: bool
    adminCount: int = 0
    createdAt: datetime | None = None

class GroupAdministrator(BaseModel):
    userId: str
    userName: str
    groupRole: str
    since: datetime | None = None

class Membership(BaseModel):
    userId: str
    groupId: str
    groupRole: str
    status: str
    period: str
    fechaIngreso: datetime | None = None
    fechaFin: datetime | None = None

class MembershipHistorySegment(BaseModel):
    groupRole: str
    status: str
    period: str
    fechaIngreso: datetime | None = None
    fechaFin: datetime | None = None

class CreateGroupRequest(BaseModel):
    name: str = Field(min_length=1)
    description: str | None = None
    initialAdminUserId: str = Field(min_length=1)

class UpdateGroupRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    active: bool | None = None

class CreateMembershipRequest(BaseModel):
    userId: str
    groupRole: str
    period: str

class UpdateMembershipRequest(BaseModel):
    groupRole: str | None = None
    status: str | None = None
    reason: str | None = None
