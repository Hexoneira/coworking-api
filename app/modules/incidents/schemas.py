from pydantic import BaseModel


class RelatedObject(BaseModel):
    tipo: str
    id: str


class IncidentRequest(BaseModel):
    tipo_falta_id: str
    descripcion: str
    objeto_relacionado: RelatedObject | None = None
