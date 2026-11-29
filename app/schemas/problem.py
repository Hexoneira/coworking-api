from pydantic import BaseModel, Field


class ValidationErrorItem(BaseModel):
    field: str
    message: str


class Problem(BaseModel):
    type: str
    title: str
    status: int
    detail: str
    instance: str
    code: str
    requestId: str
    errors: list[ValidationErrorItem] = Field(default_factory=list)
