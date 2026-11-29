from __future__ import annotations
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from app.models.tables import Usuario, MembresiaGrupo, GrupoTrabajo

class UsersRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, user_id: str) -> Usuario | None:
        return self.db.get(Usuario, user_id)

    def by_email(self, email: str) -> Usuario | None:
        return self.db.execute(select(Usuario).where(func.lower(Usuario.correo) == email.lower())).scalar_one_or_none()

    def list(self, *, query: str | None, role: str | None, group_id: str | None, active: bool | None):
        stmt = select(Usuario)
        if query:
            q = f"%{query.lower()}%"
            stmt = stmt.where(or_(func.lower(Usuario.nombres).like(q), func.lower(Usuario.apellidos).like(q), func.lower(Usuario.correo).like(q), func.lower(Usuario.codigo).like(q)))
        if role:
            stmt = stmt.where(Usuario.id_rol == role)
        if group_id:
            stmt = stmt.where(Usuario.grupo_trabajo_id_grupo == group_id)
        if active is not None:
            stmt = stmt.where(Usuario.estado_activo == active)
        return self.db.execute(stmt.order_by(Usuario.codigo)).scalars().all()

    def save(self, user: Usuario) -> Usuario:
        self.db.add(user)
        self.db.flush()
        return user
