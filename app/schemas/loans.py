from datetime import datetime
from pydantic import BaseModel, Field

class Loan(BaseModel):
    id: str
    objectId: str
    ownerGroupId: str
    borrowerUserId: str
    borrowerGroupId: str
    kind: str
    status: str
    requestedAt: datetime | None = None
    dueAt: datetime | None = None
    returnedAt: datetime | None = None

class CreateLoanRequest(BaseModel):
    objectId: str
    dueAt: datetime

class ReturnLoanRequest(BaseModel):
    outcome: str
    notes: str | None = None
