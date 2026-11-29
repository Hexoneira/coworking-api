from __future__ import annotations

from datetime import datetime
from typing import Generic, TypeVar
from pydantic import BaseModel, Field

T = TypeVar('T')


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    page: int = Field(ge=1)
    pageSize: int = Field(ge=1, le=100)
    totalItems: int = Field(ge=0)
    totalPages: int = Field(ge=0)


class MessageResponse(BaseModel):
    message: str
