from datetime import datetime
from pydantic import BaseModel, Field

from app.schemas.address import Address, AddressInput

class Space(BaseModel):
    id: str
    name: str
    type: str
    capacity: int
    usageMode: str
    operationalStatus: str
    locationId: str
    address: Address | None = None

class CreateSpaceRequest(BaseModel):
    name: str
    typeId: str
    capacity: int = Field(ge=1)
    usageMode: str
    operationalStatus: str = 'OPERATIONAL'
    address: AddressInput

class UpdateSpaceRequest(BaseModel):
    name: str | None = None
    typeId: str | None = None
    capacity: int | None = Field(default=None, ge=1)
    usageMode: str | None = None
    operationalStatus: str | None = None
    address: AddressInput | None = None

class AvailabilityConflict(BaseModel):
    reservationId: str
    startsAt: datetime
    endsAt: datetime

class AvailabilityItem(BaseModel):
    spaceId: str
    name: str
    available: bool
    reason: str | None = None
    conflicts: list[AvailabilityConflict] = []

class AvailabilityResponse(BaseModel):
    startsAt: datetime
    endsAt: datetime
    items: list[AvailabilityItem]
