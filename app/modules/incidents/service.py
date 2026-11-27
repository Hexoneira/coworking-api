from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import AppException, not_found
from app.modules.incidents.models import Incidente
from app.modules.incidents.repository import IncidentsRepository


class IncidentsService:
    def __init__(self, db: Session):
        self.repo = IncidentsRepository(db)

    def create_incident(self, user_codigo: str, payload):
        tipo = self.repo.get_tipo_falta(payload.tipo_falta_id)
        if not tipo:
            raise not_found("Tipo de falta no encontrado")
        estado = self.repo.get_estado("ABIERTA") or self.repo.get_estado("ACTIVA")
        if not estado:
            raise AppException(500, "Configuración de estados inválida", "CONFIG_ERROR")

        rel = payload.objeto_relacionado
        rel_tipo = rel.tipo if rel else None
        rel_id = rel.id if rel else None
        incidente = Incidente(
            id_multa=self.repo.next_id(),
            id_tipo_falta=tipo.id_tipo_falta,
            descripcion=payload.descripcion,
            fecha_falta=datetime.now(timezone.utc).replace(tzinfo=None),
            fin_sancion=None,
            id_usuario=user_codigo,
            id_estado_multa=estado.id_estado,
            id_prestamo_relacionado=rel_id if rel_tipo == "prestamo" else None,
            id_visita_relacionada=rel_id if rel_tipo == "visita" else None,
            id_elemento_involucrado=rel_id if rel_tipo == "elemento" else None,
            id_espacio_involucrado=rel_id if rel_tipo == "espacio" else None,
            punto_cantidad=20000,
            objeto_tipo=rel_tipo,
            objeto_id=rel_id,
        )
        self.repo.create(incidente)
        return {
            "id_multa": incidente.id_multa,
            "tipo_falta": tipo.descripcion or tipo.codigo,
            "descripcion": incidente.descripcion,
            "estado": "ABIERTE",
            "punto_cantidad": incidente.punto_cantidad,
        }
