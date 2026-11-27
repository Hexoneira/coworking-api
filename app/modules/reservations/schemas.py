from datetime import datetime

from pydantic import BaseModel


class ReservationRequest(BaseModel):
    espacio_id: str
    fecha_inicio: datetime
    fecha_fin: datetime
    motivo: str | None = None
