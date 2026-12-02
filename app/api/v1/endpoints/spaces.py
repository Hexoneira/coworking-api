from datetime import datetime
from fastapi import APIRouter, Depends, Query, Request

from app.core.auth import get_current_user, require_csrf
from app.core.idempotency import begin_idempotent_request, store_idempotent_response, idempotent_replay
from app.core.pagination import paginate
from app.db.connection import get_db
from app.schemas.spaces import AvailabilityResponse, CreateSpaceRequest, Space, UpdateSpaceRequest
from app.schemas.common import PaginatedResponse
from app.services.spaces_service import SpacesService

router = APIRouter()


@router.get('/spaces', response_model=PaginatedResponse[Space])
async def list_spaces(page:int=1,pageSize:int=20,type:str|None=None,usageMode:str|None=None,operationalStatus:str|None=None,minCapacity:int|None=None,db = Depends(get_db),user=Depends(get_current_user)):
    items=SpacesService(db).list(type=type,usageMode=usageMode,operationalStatus=operationalStatus,minCapacity=minCapacity)
    return paginate([i.model_dump() for i in items],page,pageSize)


@router.post('/spaces', response_model=Space, status_code=201)
async def create_space(request:Request,payload:CreateSpaceRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    cached=await begin_idempotent_request(request,user["codigo"],'POST:/spaces')
    if cached and cached.get('status')=='done': return idempotent_replay(cached['payload'], cached.get('status_code', 200))
    body=SpacesService(db).create(user,payload).model_dump()
    await store_idempotent_response(request,201,body)
    return body


@router.get('/spaces/availability', response_model=AvailabilityResponse)
async def availability(startsAt:datetime=Query(...), endsAt:datetime=Query(...), spaceId:str|None=None, db = Depends(get_db), user=Depends(get_current_user)):
    return SpacesService(db).availability(startsAt, endsAt, spaceId)

@router.get('/spaces/{spaceId}', response_model=Space)
async def get_space(spaceId:str,db = Depends(get_db),user=Depends(get_current_user)):
    return SpacesService(db).get(spaceId)


@router.patch('/spaces/{spaceId}', response_model=Space)
async def patch_space(spaceId:str,payload:UpdateSpaceRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return SpacesService(db).patch(user,spaceId,payload)
