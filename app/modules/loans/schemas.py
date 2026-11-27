from pydantic import BaseModel


class LoanRequest(BaseModel):
    elemento_id: str
    motivo: str | None = None
