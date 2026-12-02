from fastapi import APIRouter, Depends, Request
from app.core.auth import get_current_user, require_csrf
from app.core.idempotency import begin_idempotent_request, store_idempotent_response, idempotent_replay
from app.core.pagination import paginate
from app.db.connection import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.reservations import CreateReservationRequest, Reservation, ReviewReservationRequest
from app.services.reservations_service import ReservationsService

router = APIRouter()

@router.get('/reservations', response_model=PaginatedResponse[Reservation])
async def list_reservations(page:int=1,pageSize:int=20,spaceId:str|None=None,status:str|None=None,db = Depends(get_db),user=Depends(get_current_user)):
    items=ReservationsService(db).list_reservations(user, space_id=spaceId, status=status)
    return paginate([i.model_dump() for i in items], page, pageSize)

@router.post('/reservations', response_model=Reservation, status_code=201)
async def create_reservation(request:Request,payload:CreateReservationRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    cached=await begin_idempotent_request(request,user["codigo"],'POST:/reservations')
    if cached and cached.get('status')=='done': return idempotent_replay(cached['payload'], cached.get('status_code', 200))
    body=ReservationsService(db).create(user,payload).model_dump()
    await store_idempotent_response(request,201,body)
    return body

@router.get('/reservations/{reservationId}', response_model=Reservation)
async def get_reservation(reservationId:str,db = Depends(get_db),user=Depends(get_current_user)):
    return ReservationsService(db).get(user,reservationId)

@router.post('/reservations/{reservationId}/review', response_model=Reservation)
async def review_reservation(reservationId:str,payload:ReviewReservationRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return ReservationsService(db).review(user,reservationId,payload)

@router.post('/reservations/{reservationId}/cancel', response_model=Reservation)
async def cancel_reservation(reservationId:str,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return ReservationsService(db).cancel(user,reservationId)
