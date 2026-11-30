from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class GuestEntriesReportResponse(BaseModel):
    hostId: str
    from_: datetime = Field(alias="from")
    to: datetime
    uniqueGuests: int
    totalEntries: int

    model_config = ConfigDict(populate_by_name=True)


class ReservationConflict(BaseModel):
    firstReservationId: str
    secondReservationId: str
    overlapStartsAt: datetime
    overlapEndsAt: datetime


class ReservationConflictsReportResponse(BaseModel):
    spaceId: str
    items: list[ReservationConflict]


class PresenceItem(BaseModel):
    subjectType: str
    subjectId: str
    displayName: str
    entryAt: datetime
    exitAt: datetime | None = None
    hostId: str


class PresenceReportResponse(BaseModel):
    from_: datetime = Field(alias="from")
    to: datetime
    items: list[PresenceItem]

    model_config = ConfigDict(populate_by_name=True)


class ExternalLoansReportResponse(BaseModel):
    groupId: str
    totalInventory: int
    externalLoanedObjects: int
    percentage: str
    calculatedAt: datetime
