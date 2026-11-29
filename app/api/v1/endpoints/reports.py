from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.auth import get_current_user
from app.db.session import get_db
from app.schemas.reports import ExternalLoansReportResponse, GuestEntriesReportResponse, PresenceReportResponse, ReservationConflictsReportResponse
from app.services.reports_service import ReportsService
router=APIRouter()

@router.get('/reports/guest-entries', response_model=GuestEntriesReportResponse)
async def guest_entries(hostId:str, from_:datetime=Query(alias='from'), to:datetime=Query(), db:Session=Depends(get_db), user=Depends(get_current_user)):
    return ReportsService(db).guest_entries(user, hostId, from_, to)

@router.get('/reports/reservation-conflicts', response_model=ReservationConflictsReportResponse)
async def reservation_conflicts(spaceId:str, from_:datetime=Query(alias='from'), to:datetime=Query(), db:Session=Depends(get_db), user=Depends(get_current_user)):
    return ReportsService(db).reservation_conflicts(user, spaceId, from_, to)

@router.get('/reports/presence', response_model=PresenceReportResponse)
async def presence(from_:datetime=Query(alias='from'), to:datetime=Query(), db:Session=Depends(get_db), user=Depends(get_current_user)):
    return ReportsService(db).presence(user, from_, to)

@router.get('/groups/{groupId}/reports/external-loans', response_model=ExternalLoansReportResponse)
async def external_loans(groupId:str, db:Session=Depends(get_db), user=Depends(get_current_user)):
    return ReportsService(db).external_loans(user, groupId)
