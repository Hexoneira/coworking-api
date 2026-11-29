from jose import ExpiredSignatureError, JWTError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppException
from app.core.security import create_access_token, decode_token, generate_totp_secret, hash_password, verify_password, verify_totp
from app.modules.auth.models import Usuario
from app.modules.auth.repository import AuthRepository

ROLE_API_MAP = {"R02": "MEMB", "MEMB": "MEMB", "R01": "ADMIN", "R03": "AUDIT", "R04": "COORD", "R05": "SUPER"}


class AuthService:
    def __init__(self, db: Session):
        self.repo = AuthRepository(db)

    def register(self, payload):
        if self.repo.get_by_codigo(payload.codigo) or self.repo.get_by_correo(payload.correo):
            raise AppException(400, "El código de usuario ya existe", "USER_EXISTS")

        grupo = self.repo.get_grupo(payload.grupo_id)
        if not grupo:
            raise AppException(404, "Recurso no encontrado", "NOT_FOUND")

        rol = self.repo.get_rol("MEMB") or self.repo.get_rol("R02")
        rol_id = rol.id_rol if rol else "MEMB"

        user = Usuario(
            codigo=payload.codigo,
            contrasena=hash_password(payload.contrasena),
            nombres=payload.nombres,
            apellidos=payload.apellidos,
            correo=payload.correo,
            totp_secret=generate_totp_secret(),
            estado_activo=True,
            id_rol=rol_id,
            grupo_trabajo_id_grupo=payload.grupo_id,
        )
        created = self.repo.create_user(user)
        return {
            "codigo": created.codigo,
            "nombres": created.nombres,
            "apellidos": created.apellidos,
            "correo": created.correo,
            "estado_activo": created.estado_activo,
            "id_rol": ROLE_API_MAP.get(created.id_rol, created.id_rol),
            "grupo_trabajo_id_grupo": created.grupo_trabajo_id_grupo,
        }

    def login(self, payload):
        user = self.repo.get_by_codigo(payload.codigo)
        if not user or not user.estado_activo or not verify_password(payload.contrasena, user.contrasena):
            raise AppException(401, "Credenciales inválidas", "INVALID_CREDENTIALS")

        if user.totp_secret:
            pending = create_access_token(user.codigo, expires_in=300, extra={"type": "2fa_pending"})
            return {
                "requires_2fa": True,
                "user_id": user.codigo,
                "access_token": pending,
                "token_type": "bearer",
            }

        token = create_access_token(user.codigo)
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": settings.jwt_expires_in,
            "requires_2fa": False,
        }

    def verify_2fa(self, authorization: str | None, payload):
        if not authorization or not authorization.lower().startswith("bearer "):
            raise AppException(401, "Token inválido", "INVALID_CREDENTIALS")
        token = authorization.split(" ", 1)[1].strip()
        try:
            decoded = decode_token(token)
        except ExpiredSignatureError:
            raise AppException(401, "Token expirado", "TOKEN_EXPIRED")
        except JWTError:
            raise AppException(401, "Token inválido", "INVALID_CREDENTIALS")

        user_code = decoded.get("sub")
        if decoded.get("type") != "2fa_pending" or not user_code:
            raise AppException(401, "Token inválido", "INVALID_CREDENTIALS")

        user = self.repo.get_by_codigo(user_code)
        if not user or not user.estado_activo or not verify_totp(user.totp_secret, payload.codigo):
            raise AppException(401, "Código TOTP inválido", "INVALID_CREDENTIALS")

        access = create_access_token(user.codigo)
        return {
            "access_token": access,
            "user": {"codigo": user.codigo, "nombres": user.nombres},
        }
