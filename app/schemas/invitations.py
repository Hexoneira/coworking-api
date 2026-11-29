from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

class Guest(BaseModel):
    documentNumber: str
    firstName: str
    lastName: str
    email: EmailStr | None = None
    phone: str | None = None

class Invitation(BaseModel):
    id: str
    hostUserId: str
    hostGroup: str | None = None
    guest: Guest
    purpose: str | None = None
    validUntil: datetime | None = None
    status: str
    createdAt: datetime | None = None

class CreateInvitationRequest(BaseModel):
    guest: Guest
    purpose: str
    validUntil: datetime

class CancelInvitationRequest(BaseModel):
    reason: str | None = None

class RenewInvitationRequest(BaseModel):
    validUntil: datetime

class RotatePassRequest(BaseModel):
    reason: str | None = None

class GuestPass(BaseModel):
    invitationId: str
    status: str
    hostName: str | None = None
    guest: Guest
    validUntil: datetime | None = None

class QRCredential(BaseModel):
    subjectType: str
    subjectId: str
    qr: str
    expiresAt: datetime
