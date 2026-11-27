from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.orm import Session

from app.core.response import success_response
from app.db.session import get_db
from app.modules.auth.schemas import LoginRequest, RegisterRequest, Verify2FARequest
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    data = AuthService(db).register(payload)
    return success_response("Usuario registrado exitosamente", data)


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    data = AuthService(db).login(payload)
    if data.get("requires_2fa"):
        return success_response("Auth requiere códigos TOTP", {
            "requires_2fa": True,
            "user_id": data["user_id"],
            "access_token": data.get("access_token"),
            "token_type": data.get("token_type", "bearer"),
        })
    return success_response("Login exitoso", data)


@router.post("/verify-2fa")
def verify_2fa(payload: Verify2FARequest, authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    data = AuthService(db).verify_2fa(authorization, payload)
    return success_response("Autenticación exitosa", data)
