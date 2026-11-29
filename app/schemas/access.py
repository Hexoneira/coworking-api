from datetime import datetime
from pydantic import BaseModel

class ScanAccessRequest(BaseModel):
    qrToken: str
    direction: str

class ManualAccessRequest(BaseModel):
    subjectType: str
    subjectId: str
    direction: str
    reason: str

class AccessHost(BaseModel):
    id: str
    displayName: str
    groupId: str

class AccessEvent(BaseModel):
    accessId: str
    subjectType: str
    subjectId: str
    displayName: str
    direction: str
    occurredAt: datetime
    entryAt: datetime
    exitAt: datetime | None = None
    host: AccessHost | None = None

class OccupancyItem(BaseModel):
    accessId: str
    subjectType: str
    displayName: str
    entryAt: datetime
    host: AccessHost

class CurrentOccupancy(BaseModel):
    asOf: datetime
    totalMembers: int
    totalGuests: int
    items: list[OccupancyItem]
