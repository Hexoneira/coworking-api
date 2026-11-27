from sqlalchemy.orm import Session

from app.modules.auth.models import GrupoTrabajo, Rol, Usuario


class AuthRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_codigo(self, codigo: str) -> Usuario | None:
        return self.db.query(Usuario).filter(Usuario.codigo == codigo).first()

    def get_by_correo(self, correo: str) -> Usuario | None:
        return self.db.query(Usuario).filter(Usuario.correo == correo).first()

    def get_rol(self, rol_id: str) -> Rol | None:
        return self.db.query(Rol).filter(Rol.id_rol == rol_id).first()

    def get_grupo(self, grupo_id: str) -> GrupoTrabajo | None:
        return self.db.query(GrupoTrabajo).filter(GrupoTrabajo.id_grupo == grupo_id).first()

    def create_user(self, user: Usuario) -> Usuario:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
