from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.response import success_response
from app.db.session import get_db
from app.modules.visits.schemas import VisitRequest
from app.modules.visits.service import VisitsService

router = APIRouter(prefix="/api/visit", tags=["visits"])


@router.post("/room", status_code=status.HTTP_201_CREATED)
def create_visit(payload: VisitRequest, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    data = VisitsService(db).create_visit(current_user.codigo, payload)
    return success_response("Invitación generada exitosamente", data)
