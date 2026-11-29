from datetime import datetime
from pydantic import BaseModel

class GuestEntriesReportItem(BaseModel):
    invitationId: str
    guestName: str
    enteredAt: datetime | None = None
    exitedAt: datetime | None = None

class GuestEntriesReportResponse(BaseModel):
    hostId: str
    from_: datetime
    to: datetime
    totalEntries: int
    items: list[GuestEntriesReportItem] = []

class ReservationConflict(BaseModel):
    reservationId: str
    spaceId: str
    startsAt: datetime
    endsAt: datetime
    conflictsWith: list[str] = []

class ReservationConflictsReportResponse(BaseModel):
    spaceId: str
    from_: datetime
    to: datetime
    items: list[ReservationConflict] = []

class PresenceItem(BaseModel):
    subjectType: str
    subjectId: str
    fullName: str | None = None
    enteredAt: datetime | None = None
    exitedAt: datetime | None = None

class PresenceReportResponse(BaseModel):
    from_: datetime
    to: datetime
    items: list[PresenceItem] = []

class ExternalLoansReportResponse(BaseModel):
    groupId: str
    totalObjects: int
    objectsLoanedExternally: int
    percentage: float
