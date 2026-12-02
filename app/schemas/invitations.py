from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

class Guest(BaseModel):
    documentNumber: str
    firstName: str
    lastName: str
    email: EmailStr
    phone: str

class Invitation(BaseModel):
    id: str
    hostId: str
    guest: Guest
    spaceId: str
    purpose: str
    status: str
    createdAt: datetime
    validUntil: datetime
    entryAt: datetime | None = None
    exitAt: datetime | None = None

class CreateInvitationRequest(BaseModel):
    guest: Guest
    spaceId: str
    purpose: str = Field(min_length=1)
    validForMinutes: int = Field(ge=15, le=120)

class CancelInvitationRequest(BaseModel):
    reason: str | None = None

class RenewInvitationRequest(BaseModel):
    validUntil: datetime

class RotatePassRequest(BaseModel):
    reason: str | None = None

class GuestPassInvitation(BaseModel):
    id: str
    status: str
    validUntil: datetime

class GuestPass(BaseModel):
    invitation: GuestPassInvitation
    guestPassToken: str
    guestPassPath: str

class GuestPassData(BaseModel):
    guestName: str
    spaceName: str
    hostName: str
    hostGroup: str
    validUntil: datetime

class QRCredential(BaseModel):
    qrToken: str
    expiresAt: datetime
    subjectType: str
