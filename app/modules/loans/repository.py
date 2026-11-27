from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.loans.models import Elemento, EstadoElemento, EstadoPrestamo, Prestamo


class LoansRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_elemento(self, elemento_id: str):
        return self.db.query(Elemento).filter(Elemento.id_elemento == elemento_id).first()

    def get_estado_prestamo(self, codigo: str):
        return self.db.query(EstadoPrestamo).filter(EstadoPrestamo.codigo == codigo).first()

    def get_estado_elemento(self, codigo: str):
        return self.db.query(EstadoElemento).filter(EstadoElemento.codigo == codigo).first()

    def count_active_loans(self, user_codigo: str) -> int:
        return (
            self.db.query(func.count(Prestamo.id_prestamo))
            .join(EstadoPrestamo, Prestamo.id_estado_prestamo == EstadoPrestamo.id_estado)
            .filter(Prestamo.id_usuario_solicitante == user_codigo, EstadoPrestamo.codigo.in_(["ACT", "ACTIVO"]))
            .scalar()
            or 0
        )

    def next_id(self) -> str:
        count = self.db.query(func.count(Prestamo.id_prestamo)).scalar() or 0
        return f"PRE{count + 1:03d}"

    def create(self, prestamo: Prestamo):
        self.db.add(prestamo)
        self.db.commit()
        self.db.refresh(prestamo)
        return prestamo

    def get_by_id(self, prestamo_id: str):
        return self.db.query(Prestamo).filter(Prestamo.id_prestamo == prestamo_id).first()

    def save(self, obj):
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_my_active(self, user_codigo: str):
        return (
            self.db.query(Prestamo)
            .join(EstadoPrestamo, Prestamo.id_estado_prestamo == EstadoPrestamo.id_estado)
            .filter(Prestamo.id_usuario_solicitante == user_codigo, EstadoPrestamo.codigo.in_(["ACT", "ACTIVO"]))
            .order_by(Prestamo.fecha_prestamo.desc())
            .all()
        )
