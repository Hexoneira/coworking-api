from fastapi import APIRouter, Depends, Request
from app.core.auth import get_current_user, require_csrf
from app.core.idempotency import begin_idempotent_request, store_idempotent_response, idempotent_replay
from app.core.pagination import paginate
from app.db.connection import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.inventory import ChangeObjectStatusRequest, CreateObjectRequest, Object, ObjectHistoryEntry, UpdateObjectRequest
from app.services.inventory_service import InventoryService
router=APIRouter()
@router.get('/objects', response_model=PaginatedResponse[Object])
async def list_objects(page:int=1,pageSize:int=20,categoryId:str|None=None,ownerGroupId:str|None=None,status:str|None=None,db = Depends(get_db),user=Depends(get_current_user)):
    items=InventoryService(db).list_objects(category_id=categoryId,owner_group_id=ownerGroupId,status=status); return paginate([i.model_dump() for i in items],page,pageSize)
@router.post('/groups/{groupId}/objects', response_model=Object, status_code=201)
async def create_object(request:Request,groupId:str,payload:CreateObjectRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    cached=await begin_idempotent_request(request,user["codigo"],f'POST:/groups/{groupId}/objects')
    if cached and cached.get('status')=='done': return idempotent_replay(cached['payload'], cached.get('status_code', 200))
    body=InventoryService(db).create_object(user,groupId,payload).model_dump(); await store_idempotent_response(request,201,body); return body
@router.get('/objects/{objectId}', response_model=Object)
async def get_object(objectId:str,db = Depends(get_db),user=Depends(get_current_user)):
    return InventoryService(db).get_object(objectId)
@router.patch('/objects/{objectId}', response_model=Object)
async def patch_object(objectId:str,payload:UpdateObjectRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return InventoryService(db).patch_object(user,objectId,payload)
@router.post('/objects/{objectId}/status', response_model=Object)
async def change_object_status(objectId:str,payload:ChangeObjectStatusRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return InventoryService(db).change_status(user,objectId,payload)
@router.get('/objects/{objectId}/history', response_model=PaginatedResponse[ObjectHistoryEntry])
async def object_history(objectId:str,page:int=1,pageSize:int=20,db = Depends(get_db),user=Depends(get_current_user)):
    items=InventoryService(db).history(user,objectId); return paginate([i.model_dump() for i in items],page,pageSize)
