from datetime import datetime
from pydantic import BaseModel, Field

class Incident(BaseModel):
    id: str
    type: str
    description: str
    occurredAt: datetime
    responsibleUserId: str
    responsibilityBasis: str
    status: str
    sanctionEndsAt: datetime | None = None
    relatedLoanId: str | None = None
    relatedInvitationId: str | None = None
    objectId: str | None = None
    spaceId: str | None = None

class CreateIncidentRequest(BaseModel):
    type: str
    description: str = Field(min_length=1)
    occurredAt: datetime
    responsibleUserId: str
    responsibilityBasis: str = 'OWN_ACTION'
    sanctionEndsAt: datetime | None = None
    relatedLoanId: str | None = None
    relatedInvitationId: str | None = None
    objectId: str | None = None
    spaceId: str | None = None

class ActivateIncidentRequest(BaseModel):
    sanctionEndsAt: datetime | None = None

class SettleOrAnnulIncidentRequest(BaseModel):
    reason: str | None = None
