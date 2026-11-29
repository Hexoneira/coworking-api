from datetime import datetime
from pydantic import BaseModel, Field

class Reservation(BaseModel):
    id: str
    spaceId: str
    requesterId: str
    startsAt: datetime
    endsAt: datetime
    attendeeCount: int
    reason: str | None = None
    status: str
    reviewedBy: str | None = None
    createdAt: datetime | None = None

class CreateReservationRequest(BaseModel):
    spaceId: str
    startsAt: datetime
    endsAt: datetime
    attendeeCount: int = Field(ge=1)
    reason: str = Field(min_length=1)

class ReviewReservationRequest(BaseModel):
    decision: str
    reason: str | None = None
