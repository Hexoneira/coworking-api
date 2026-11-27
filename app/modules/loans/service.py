from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import AppException, not_found
from app.modules.loans.models import Prestamo
from app.modules.loans.repository import LoansRepository


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class LoansService:
    def __init__(self, db: Session):
        self.repo = LoansRepository(db)

    def request_loan(self, user_codigo: str, payload):
        active = self.repo.count_active_loans(user_codigo)
        if active >= 3:
            raise AppException(400, "Límite máximo de 3 préstamos activos alcanzado", "LOAN_LIMIT_EXCEEDED", active_loans=active)

        elemento = self.repo.get_elemento(payload.elemento_id)
        if not elemento or elemento.estado.codigo != "DISP":
            raise AppException(400, "El elemento no está disponible para préstamo", "ELEMENT_NOT_AVAILABLE")

        estado_act = self.repo.get_estado_prestamo("ACT") or self.repo.get_estado_prestamo("ACTIVO")
        estado_prestado = self.repo.get_estado_elemento("PRES")
        if not estado_act or not estado_prestado:
            raise AppException(500, "Configuración de estados inválida", "CONFIG_ERROR")

        now = utcnow()
        prestamo = Prestamo(
            id_prestamo=self.repo.next_id(),
            fecha_prestamo=now,
            devolucion_esperada=now + timedelta(days=7),
            devolucion_real=None,
            id_usuario_solicitante=user_codigo,
            id_elemento=elemento.id_elemento,
            id_estado_prestamo=estado_act.id_estado,
            motivo=payload.motivo,
        )
        elemento.id_estado_elemento = estado_prestado.id_estado
        self.repo.create(prestamo)
        self.repo.save(elemento)
        return {
            "id_prestamo": prestamo.id_prestamo,
            "elemento": {"id_elemento": elemento.id_elemento, "nombre": elemento.nombre},
            "fecha_prestamo": prestamo.fecha_prestamo.isoformat() + "Z",
            "devolucion_esperada": prestamo.devolucion_esperada.isoformat() + "Z",
            "estado": "ACTIVO",
        }

    def return_loan(self, prestamo_id: str, user_codigo: str):
        prestamo = self.repo.get_by_id(prestamo_id)
        if not prestamo or prestamo.id_usuario_solicitante != user_codigo:
            raise not_found()
        estado_dev = self.repo.get_estado_prestamo("DEV")
        estado_disp = self.repo.get_estado_elemento("DISP")
        if not estado_dev or not estado_disp:
            raise AppException(500, "Configuración de estados inválida", "CONFIG_ERROR")
        now = utcnow()
        prestamo.devolucion_real = now
        prestamo.id_estado_prestamo = estado_dev.id_estado
        prestamo.elemento.id_estado_elemento = estado_disp.id_estado
        self.repo.save(prestamo)
        self.repo.save(prestamo.elemento)
        multa = None
        if now > prestamo.devolucion_esperada:
            multa = {"tipo": "RETARDO", "monto": 20000}
        return {
            "id_prestamo": prestamo.id_prestamo,
            "estado": "DEVUELTO",
            "devolucion_real": now.isoformat() + "Z",
            "multa": multa,
        }

    def my_loans(self, user_codigo: str):
        loans = self.repo.get_my_active(user_codigo)
        now = utcnow()
        active_loans = []
        for loan in loans:
            days = (loan.devolucion_esperada.date() - now.date()).days
            active_loans.append({
                "id_prestamo": loan.id_prestamo,
                "elemento": loan.elemento.nombre,
                "fecha_prestamo": loan.fecha_prestamo.isoformat() + "Z",
                "devolucion_esperada": loan.devolucion_esperada.isoformat() + "Z",
                "dias_restantes": max(days, 0),
            })
        return {"total": len(active_loans), "active_loans": active_loans}
