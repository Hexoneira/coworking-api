from fastapi import APIRouter, Depends, Request
from app.core.auth import get_current_user, require_csrf
from app.core.idempotency import begin_idempotent_request, store_idempotent_response, idempotent_replay
from app.core.pagination import paginate
from app.db.connection import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.invitations import CancelInvitationRequest, CreateInvitationRequest, GuestPass, Invitation, RenewInvitationRequest, RotatePassRequest
from app.services.invitations_service import InvitationsService
router=APIRouter()

@router.get('/invitations', response_model=PaginatedResponse[Invitation])
async def list_invitations(page:int=1,pageSize:int=20,hostId:str|None=None,status:str|None=None,db = Depends(get_db),user=Depends(get_current_user)):
    host = user["codigo"] if hostId == "me" else hostId
    items=InvitationsService(db).list_invitations(user, host_id=host, status=status)
    return paginate([i.model_dump() for i in items],page,pageSize)

@router.post('/invitations', response_model=GuestPass, status_code=201)
async def create_invitation(request:Request,payload:CreateInvitationRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    cached=await begin_idempotent_request(request,user["codigo"],'POST:/invitations')
    if cached and cached.get('status')=='done': return idempotent_replay(cached['payload'], cached.get('status_code', 200))
    body=(await InvitationsService(db).create(user,payload)).model_dump(); await store_idempotent_response(request,201,body); return body

@router.get('/invitations/{invitationId}', response_model=Invitation)
async def get_invitation(invitationId:str,db = Depends(get_db),user=Depends(get_current_user)):
    return InvitationsService(db).get(user,invitationId)

@router.post('/invitations/{invitationId}/cancel', response_model=Invitation)
async def cancel_invitation(invitationId:str,payload:CancelInvitationRequest|None=None,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return InvitationsService(db).cancel(user,invitationId)

@router.post('/invitations/{invitationId}/renew', response_model=Invitation)
async def renew_invitation(invitationId:str,payload:RenewInvitationRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return InvitationsService(db).renew(user,invitationId,payload.validUntil)

@router.post('/invitations/{invitationId}/rotate-pass', response_model=GuestPass)
async def rotate_pass(invitationId:str,payload:RotatePassRequest|None=None,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return await InvitationsService(db).rotate_pass(user,invitationId)
