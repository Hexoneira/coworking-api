from datetime import datetime
from pydantic import BaseModel, Field

class Incident(BaseModel):
    id: str
    subjectUserId: str
    type: str
    responsibilityBasis: str | None = None
    relatedGuestId: str | None = None
    status: str
    description: str
    occurredAt: datetime | None = None
    sanctionEndsAt: datetime | None = None

class CreateIncidentRequest(BaseModel):
    subjectUserId: str
    type: str
    responsibilityBasis: str = 'OWN_ACTION'
    relatedGuestId: str | None = None
    description: str = Field(min_length=1)
    occurredAt: datetime

class ActivateIncidentRequest(BaseModel):
    sanctionEndsAt: datetime | None = None

class SettleOrAnnulIncidentRequest(BaseModel):
    reason: str | None = None
