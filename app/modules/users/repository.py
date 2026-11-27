from sqlalchemy.orm import Session

from app.modules.auth.models import Usuario
from app.modules.users.models import MembresiaGrupo


class UsersRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_user(self, codigo: str) -> Usuario | None:
        return self.db.query(Usuario).filter(Usuario.codigo == codigo).first()

    def get_membership(self, codigo: str) -> MembresiaGrupo | None:
        return (
            self.db.query(MembresiaGrupo)
            .filter(MembresiaGrupo.codigo_usuario == codigo)
            .order_by(MembresiaGrupo.periodo.desc())
            .first()
        )
