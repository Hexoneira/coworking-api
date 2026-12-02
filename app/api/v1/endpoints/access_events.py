from fastapi import APIRouter, Depends, Request
from app.core.auth import get_current_user, require_csrf
from app.core.idempotency import begin_idempotent_request, store_idempotent_response, idempotent_replay
from app.core.pagination import paginate
from app.db.connection import get_db
from app.schemas.access import AccessEvent, CurrentOccupancy, ManualAccessRequest, ScanAccessRequest
from app.schemas.common import PaginatedResponse
from app.services.access_service import AccessService
router=APIRouter()

@router.post('/access-events/scan', response_model=AccessEvent, status_code=201)
async def scan(request:Request,payload:ScanAccessRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    cached=await begin_idempotent_request(request,user["codigo"],'POST:/access-events/scan')
    if cached and cached.get('status')=='done': return idempotent_replay(cached['payload'], cached.get('status_code', 200))
    body=(await AccessService(db).scan(user,payload.qrToken,payload.direction)).model_dump(); await store_idempotent_response(request,201,body); return body

@router.post('/access-events/manual', response_model=AccessEvent, status_code=201)
async def manual(request:Request,payload:ManualAccessRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    cached=await begin_idempotent_request(request,user["codigo"],'POST:/access-events/manual')
    if cached and cached.get('status')=='done': return idempotent_replay(cached['payload'], cached.get('status_code', 200))
    body=AccessService(db).manual(user,payload.subjectType,payload.subjectId,payload.direction,payload.reason).model_dump(); await store_idempotent_response(request,201,body); return body

@router.get('/access-events/current', response_model=CurrentOccupancy)
async def current(db = Depends(get_db),user=Depends(get_current_user)):
    return AccessService(db).current_occupancy(user)

@router.get('/access-events', response_model=PaginatedResponse[AccessEvent])
async def list_events(page:int=1,pageSize:int=20,subjectType:str|None=None,subjectId:str|None=None,db = Depends(get_db),user=Depends(get_current_user)):
    items=AccessService(db).list_events(user,subject_type=subjectType,subject_id=subjectId)
    return paginate([i.model_dump() for i in items],page,pageSize)
