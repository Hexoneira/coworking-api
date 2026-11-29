from datetime import datetime
from pydantic import BaseModel

class ScanAccessRequest(BaseModel):
    qr: str
    direction: str
    location: str | None = None

class ManualAccessRequest(BaseModel):
    subjectType: str
    subjectId: str
    direction: str
    reason: str
    location: str | None = None

class AccessHost(BaseModel):
    userId: str
    fullName: str

class AccessEvent(BaseModel):
    id: str
    subjectType: str
    subjectId: str
    direction: str
    at: datetime
    method: str
    host: AccessHost | None = None

class OccupancyItem(BaseModel):
    subjectType: str
    subjectId: str
    enteredAt: datetime
    host: AccessHost | None = None

class CurrentOccupancy(BaseModel):
    members: list[OccupancyItem] = []
    guests: list[OccupancyItem] = []
