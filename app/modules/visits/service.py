from datetime import datetime, timedelta, timezone
from secrets import token_hex

from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.visits.models import Externo, Visita
from app.modules.visits.repository import VisitsRepository


class VisitsService:
    def __init__(self, db: Session):
        self.repo = VisitsRepository(db)

    def create_visit(self, host_codigo: str, payload):
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        externo = Externo(
            codigo=self.repo.next_externo_id(),
            nombres=payload.nombre,
            apellidos=payload.apellido,
            correo=payload.email,
            telefono=payload.telefono,
        )
        self.repo.create_externo(externo)
        visita_id = self.repo.next_visita_id()
        codigo_acceso = f"VIS-{token_hex(3).upper()}"
        caducidad = now + timedelta(hours=8)
        qr_payload = f"COWORKING_VIS|{visita_id}|QR|{int(now.replace(tzinfo=timezone.utc).timestamp())}|SIG"
        visita = Visita(
            id_invitacion=visita_id,
            fecha_creacion=now,
            fecha_hora_ingreso=None,
            fecha_hora_salida=None,
            estado="PENDIENTE",
            id_usuario_anfitrion=host_codigo,
            id_externo=externo.codigo,
            id_espacio=settings.default_visit_space_id,
            codigo_acceso=codigo_acceso,
            qr_payload=qr_payload,
            fecha_caducidad=caducidad,
            motivo=payload.motivo,
        )
        self.repo.create_visita(visita)
        return {
            "id_visita": visita_id,
            "codigo_acceso": codigo_acceso,
            "qr_payload": qr_payload,
            "fecha_caducidad": caducidad.isoformat() + "Z",
        }
