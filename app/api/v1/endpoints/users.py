from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_csrf
from app.core.idempotency import begin_idempotent_request, store_idempotent_response
from app.core.pagination import paginate
from app.core.problem import AppError
from app.db.session import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.users import CreateUserRequest, UpdateProfileRequest, UpdateUserRequest, UserResponse
from app.services.users_service import UsersService

router = APIRouter()


@router.get('/users/me', response_model=UserResponse)
async def get_me(user=Depends(get_current_user)):
    from app.services.users_service import user_to_schema
    return user_to_schema(user)


@router.patch('/users/me', response_model=UserResponse)
async def patch_me(payload: UpdateProfileRequest, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return UsersService(db).patch_me(user, payload)


@router.get('/users', response_model=PaginatedResponse[UserResponse])
async def list_users(page: int = 1, pageSize: int = 20, query: str | None = None, role: str | None = None, groupId: str | None = None, active: bool | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    items = UsersService(db).list_users(user, query=query, role=role, group_id=groupId, active=active)
    return paginate([i.model_dump() for i in items], page, pageSize)


@router.post('/users', response_model=UserResponse, status_code=201)
async def create_user(request: Request, payload: CreateUserRequest, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    cached = await begin_idempotent_request(request, user.codigo, 'POST:/users')
    if cached and cached.get('status') == 'done':
        return cached['payload']
    result = await UsersService(db).create_user(user, payload)
    body = result.model_dump()
    await store_idempotent_response(request, 201, body)
    return body


@router.get('/users/{userId}', response_model=UserResponse)
async def get_user(userId: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return UsersService(db).get_user(user, userId)


@router.patch('/users/{userId}', response_model=UserResponse)
async def patch_user(userId: str, payload: UpdateUserRequest, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return await UsersService(db).patch_user(user, userId, payload)


@router.post('/users/{userId}/deactivate', response_model=UserResponse)
async def deactivate_user(userId: str, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return await UsersService(db).deactivate(user, userId)


@router.post('/users/{userId}/reactivate', response_model=UserResponse)
async def reactivate_user(userId: str, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return await UsersService(db).reactivate(user, userId)


@router.post('/users/{userId}/password-reset')
async def password_reset_user(userId: str, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return await UsersService(db).password_reset(user, userId)
