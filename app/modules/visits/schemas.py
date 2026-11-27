from pydantic import BaseModel


class VisitRequest(BaseModel):
    nombre: str
    apellido: str
    email: str
    telefono: str
    motivo: str | None = None
