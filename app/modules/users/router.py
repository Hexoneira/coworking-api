from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.response import success_response
from app.db.session import get_db
from app.modules.users.service import UsersService

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/{codigo}/profile")
def profile(codigo: str, db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    data = UsersService(db).profile(codigo)
    return success_response("Perfil obtenido", data)


@router.get("/{codigo}/access-card")
def access_card(codigo: str, db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    data = UsersService(db).access_card(codigo)
    return success_response("Carnet obtenido", data)


@router.get("/me/membership")
def membership(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    data = UsersService(db).membership(current_user.codigo)
    return success_response("Membresía obtenida", data)
