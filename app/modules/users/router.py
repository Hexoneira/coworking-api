from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.exceptions import access_denied
from app.core.response import success_response
from app.db.session import get_db
from app.modules.users.service import UsersService

router = APIRouter(prefix="/api/users", tags=["users"])

PRIVILEGED_ROLES = {"R01", "R03", "R05", "ADMIN", "AUDIT", "SUPER"}


def _authorize_user_access(codigo: str, current_user) -> None:
    if current_user.codigo == codigo:
        return
    if current_user.id_rol in PRIVILEGED_ROLES:
        return
    raise access_denied()


@router.get("/{codigo}/profile")
def profile(codigo: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    _authorize_user_access(codigo, current_user)
    data = UsersService(db).profile(codigo)
    return success_response("Perfil obtenido", data)


@router.get("/{codigo}/access-card")
def access_card(codigo: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    _authorize_user_access(codigo, current_user)
    data = UsersService(db).access_card(codigo)
    return success_response("Carnet obtenido", data)


@router.get("/me/membership")
def membership(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    data = UsersService(db).membership(current_user.codigo)
    return success_response("Membresía obtenida", data)
