from datetime import datetime
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_csrf
from app.core.idempotency import begin_idempotent_request, store_idempotent_response
from app.core.pagination import paginate
from app.db.session import get_db
from app.schemas.groups import CreateGroupRequest, CreateMembershipRequest, Group, GroupAdministrator, Membership, MembershipHistorySegment, UpdateGroupRequest, UpdateMembershipRequest
from app.schemas.common import PaginatedResponse
from app.services.groups_service import GroupsService

router = APIRouter()


@router.get('/groups', response_model=PaginatedResponse[Group])
async def list_groups(page: int = 1, pageSize: int = 20, db: Session = Depends(get_db), user=Depends(get_current_user)):
    items = GroupsService(db).list_groups(user)
    return paginate([i.model_dump() for i in items], page, pageSize)


@router.post('/groups', response_model=Group, status_code=201)
async def create_group(request: Request, payload: CreateGroupRequest, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    cached = await begin_idempotent_request(request, user.codigo, 'POST:/groups')
    if cached and cached.get('status') == 'done':
        return cached['payload']
    result = GroupsService(db).create_group(user, payload)
    body = result.model_dump()
    await store_idempotent_response(request, 201, body)
    return body


@router.get('/groups/{groupId}', response_model=Group)
async def get_group(groupId: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return GroupsService(db).get_group(groupId)


@router.patch('/groups/{groupId}', response_model=Group)
async def patch_group(groupId: str, payload: UpdateGroupRequest, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return GroupsService(db).patch_group(user, groupId, payload)


@router.get('/groups/{groupId}/administrators', response_model=list[GroupAdministrator])
async def list_admins(groupId: str, at: datetime | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return GroupsService(db).list_administrators(user, groupId, at)


@router.get('/groups/{groupId}/memberships', response_model=PaginatedResponse[Membership])
async def list_memberships(groupId: str, page: int = 1, pageSize: int = 20, status: str | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    items = GroupsService(db).list_memberships(user, groupId, status)
    return paginate([i.model_dump() for i in items], page, pageSize)


@router.post('/groups/{groupId}/memberships', response_model=Membership, status_code=201)
async def create_membership(groupId: str, payload: CreateMembershipRequest, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return GroupsService(db).create_membership(user, groupId, payload)


@router.get('/groups/{groupId}/memberships/{userId}', response_model=Membership)
async def get_membership(groupId: str, userId: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return GroupsService(db).get_membership(user, groupId, userId)


@router.patch('/groups/{groupId}/memberships/{userId}', response_model=Membership)
async def patch_membership(groupId: str, userId: str, payload: UpdateMembershipRequest, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return GroupsService(db).patch_membership(user, groupId, userId, payload)


@router.get('/groups/{groupId}/memberships/{userId}/history', response_model=list[MembershipHistorySegment])
async def membership_history(groupId: str, userId: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return GroupsService(db).membership_history(user, groupId, userId)
