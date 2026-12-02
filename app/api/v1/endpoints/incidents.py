from fastapi import APIRouter, Depends, Request
from app.core.auth import get_current_user, require_csrf
from app.core.idempotency import begin_idempotent_request, store_idempotent_response, idempotent_replay
from app.core.pagination import paginate
from app.db.connection import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.incidents import ActivateIncidentRequest, CreateIncidentRequest, Incident, SettleOrAnnulIncidentRequest
from app.services.incidents_service import IncidentsService
router=APIRouter()

@router.get('/incidents', response_model=PaginatedResponse[Incident])
async def list_incidents(page:int=1,pageSize:int=20,responsibleUserId:str|None=None,status:str|None=None,active:bool|None=None,db = Depends(get_db),user=Depends(get_current_user)):
    items=IncidentsService(db).list_incidents(user, subject_user_id=responsibleUserId, status=status, active=active)
    return paginate([i.model_dump() for i in items],page,pageSize)

@router.post('/incidents', response_model=Incident, status_code=201)
async def create_incident(request:Request,payload:CreateIncidentRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    cached=await begin_idempotent_request(request,user["codigo"],'POST:/incidents')
    if cached and cached.get('status')=='done': return idempotent_replay(cached['payload'], cached.get('status_code', 200))
    body=IncidentsService(db).create(user,payload).model_dump(); await store_idempotent_response(request,201,body); return body

@router.get('/incidents/{incidentId}', response_model=Incident)
async def get_incident(incidentId:str,db = Depends(get_db),user=Depends(get_current_user)):
    return IncidentsService(db).get(user,incidentId)

@router.post('/incidents/{incidentId}/activate', response_model=Incident)
async def activate_incident(incidentId:str,payload:ActivateIncidentRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return IncidentsService(db).activate(user,incidentId,payload.sanctionEndsAt)

@router.post('/incidents/{incidentId}/settle', response_model=Incident)
async def settle_incident(incidentId:str,payload:SettleOrAnnulIncidentRequest|None=None,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return IncidentsService(db).settle(user,incidentId)

@router.post('/incidents/{incidentId}/annul', response_model=Incident)
async def annul_incident(incidentId:str,payload:SettleOrAnnulIncidentRequest|None=None,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return IncidentsService(db).annul(user,incidentId)
