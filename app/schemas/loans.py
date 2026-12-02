from datetime import datetime
from pydantic import BaseModel, Field

class Loan(BaseModel):
    id: str
    objectId: str
    objectName: str
    ownerGroupId: str
    borrowerId: str
    borrowerGroupId: str
    loanKind: str
    startedAt: datetime
    dueAt: datetime
    returnedAt: datetime | None = None
    status: str

class CreateLoanRequest(BaseModel):
    objectId: str
    dueAt: datetime

class ReturnLoanRequest(BaseModel):
    outcome: str = Field(pattern='^(RETURNED|DAMAGED|LOST|RETURNED_OK|RETURNED_DAMAGED)$')
    notes: str | None = None
