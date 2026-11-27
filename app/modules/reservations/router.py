from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.response import success_response
from app.db.session import get_db
from app.modules.reservations.schemas import ReservationRequest
from app.modules.reservations.service import ReservationsService

router = APIRouter(prefix="/api/reservation", tags=["reservations"])


@router.post("/request", status_code=status.HTTP_201_CREATED)
def request_reservation(payload: ReservationRequest, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    data = ReservationsService(db).request_reservation(current_user.codigo, payload)
    return success_response("Reserva solicitada exitosamente", data)
