from datetime import datetime
from pydantic import BaseModel, Field

class Category(BaseModel):
    id: str
    name: str
    description: str | None = None

class CreateCategoryRequest(BaseModel):
    name: str
    description: str | None = None

class UpdateCategoryRequest(BaseModel):
    name: str | None = None
    description: str | None = None

class Object(BaseModel):
    id: str
    name: str
    serial: str
    categoryId: str
    ownerGroupId: str
    allowsExternalLoan: bool
    estimatedValue: float
    status: str

class CreateObjectRequest(BaseModel):
    name: str
    serial: str
    categoryId: str
    allowsExternalLoan: bool = False
    estimatedValue: float = 0
    status: str = 'AVAILABLE'

class UpdateObjectRequest(BaseModel):
    name: str | None = None
    serial: str | None = None
    categoryId: str | None = None
    allowsExternalLoan: bool | None = None
    estimatedValue: float | None = None

class ChangeObjectStatusRequest(BaseModel):
    status: str
    reason: str | None = None

class ObjectHistoryEntry(BaseModel):
    id: str
    objectId: str
    changedAt: datetime
    previousStatus: str
    newStatus: str
    observations: str | None = None
    reportedBy: str | None = None
