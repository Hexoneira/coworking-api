from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.response import success_response
from app.db.session import get_db
from app.modules.incidents.schemas import IncidentRequest
from app.modules.incidents.service import IncidentsService

router = APIRouter(prefix="/api/incident", tags=["incidents"])


@router.post("/create", status_code=status.HTTP_201_CREATED)
def create_incident(payload: IncidentRequest, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    data = IncidentsService(db).create_incident(current_user.codigo, payload)
    return success_response("Incidente registrado", data)
