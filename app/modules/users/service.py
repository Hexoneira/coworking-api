from datetime import datetime, timedelta, timezone
import secrets

from sqlalchemy.orm import Session

from app.core.exceptions import not_found
from app.modules.users.repository import UsersRepository


class UsersService:
    def __init__(self, db: Session):
        self.repo = UsersRepository(db)

    def profile(self, codigo: str):
        user = self.repo.get_user(codigo)
        if not user:
            raise not_found()
        return {
            "codigo": user.codigo,
            "nombres": user.nombres,
            "apellidos": user.apellidos,
            "correo": user.correo,
            "estado_activo": user.estado_activo,
            "rol": {
                "id_rol": "MEMB" if user.id_rol in {"R02", "MEMB"} else user.id_rol,
                "nombre": "Miembro" if user.id_rol in {"R02", "MEMB"} else user.rol.nombre,
                "descripcion": user.rol.descripcion or "Usuario miembro del coworking",
            },
            "grupo_trabajo": {
                "id_grupo": user.grupo_trabajo.id_grupo,
                "nombre": user.grupo_trabajo.nombre,
                "descripcion": user.grupo_trabajo.descripcion,
            },
        }

    def access_card(self, codigo: str):
        user = self.repo.get_user(codigo)
        if not user:
            raise not_found()
        now = datetime.now(timezone.utc)
        apellido = (user.apellidos or "").strip()
        initial = f"{apellido.split()[0][0]}." if apellido else "U."
        qr_token = secrets.token_urlsafe(32)
        return {
            "codigo": user.codigo,
            "nombre": f"{user.nombres} {initial}",
            "grupo": user.grupo_trabajo_id_grupo,
            "rol": "MIEMBRE" if user.id_rol in {"R02", "MEMB"} else user.id_rol,
            "qr_payload": f"COWORKING|{user.codigo}|{qr_token}",
            "valid_until": (now + timedelta(minutes=15)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        }

    def membership(self, codigo: str):
        user = self.repo.get_user(codigo)
        if not user:
            raise not_found()
        membership = self.repo.get_membership(codigo)
        now = datetime.now(timezone.utc)
        estado = membership.estado if membership else ("activo" if user.estado_activo else "inactivo")
        return {
            "codigo_usuario": user.codigo,
            "estado": estado,
            "grupo": user.grupo_trabajo_id_grupo,
            "rol_actual": "MEMB" if user.id_rol in {"R02", "MEMB"} else user.id_rol,
            "fecha_ingreso": now.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "fecha_fin": (now + timedelta(days=365)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        }
