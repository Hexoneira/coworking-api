from fastapi import APIRouter, Depends, Query, Request, Response

from app.core.auth import get_current_user, require_csrf
from app.core.idempotency import begin_idempotent_request, store_idempotent_response, idempotent_replay
from app.core.pagination import paginate
from app.db.connection import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.users import CreateUserRequest, UpdateProfileRequest, UpdateUserRequest, UserResponse
from app.services.users_service import UsersService

router = APIRouter()


@router.get('/users/me', response_model=UserResponse)
async def get_me(db = Depends(get_db), user=Depends(get_current_user)):
    from app.services.users_service import user_to_schema
    return user_to_schema(db, user)


@router.patch('/users/me', response_model=UserResponse)
async def patch_me(payload: UpdateProfileRequest, db = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return UsersService(db).patch_me(user, payload)


@router.get('/users/me/loans')
async def my_loans(page: int = 1, pageSize: int = 20, db = Depends(get_db), user=Depends(get_current_user)):
    from app.services.loans_service import LoansService
    items = LoansService(db).list_loans(user, borrower_user_id=user["codigo"])
    return paginate([i.model_dump() for i in items], page, pageSize)


@router.get('/users/me/reservations')
async def my_reservations(page: int = 1, pageSize: int = 20, db = Depends(get_db), user=Depends(get_current_user)):
    from app.services.reservations_service import ReservationsService
    items = ReservationsService(db).list_reservations(user, requester_id=user["codigo"])
    return paginate([i.model_dump() for i in items], page, pageSize)


@router.get('/users/me/invitations')
async def my_invitations(page: int = 1, pageSize: int = 20, db = Depends(get_db), user=Depends(get_current_user)):
    from app.services.invitations_service import InvitationsService
    items = InvitationsService(db).list_invitations(user, host_id=user["codigo"])
    return paginate([i.model_dump() for i in items], page, pageSize)


@router.get('/users/me/incidents')
async def my_incidents(page: int = 1, pageSize: int = 20, db = Depends(get_db), user=Depends(get_current_user)):
    from app.services.incidents_service import IncidentsService
    items = IncidentsService(db).list_incidents(user, subject_user_id=user["codigo"])
    return paginate([i.model_dump() for i in items], page, pageSize)


@router.post('/users/me/access-credential')
async def my_access_credential(db = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    from app.services.access_service import AccessService
    return await AccessService(db).issue_member_credential(user)


@router.get('/users/me/access-events')
async def my_access_events(page: int = 1, pageSize: int = 20, db = Depends(get_db), user=Depends(get_current_user)):
    from app.services.access_service import AccessService
    items = AccessService(db).list_events(user, subject_type='MEMBER', subject_id=user["codigo"])
    return paginate([i.model_dump() for i in items], page, pageSize)


@router.get('/users', response_model=PaginatedResponse[UserResponse])
async def list_users(page: int = 1, pageSize: int = 20, query: str | None = None, role: str | None = None, groupId: str | None = None, active: bool | None = None, db = Depends(get_db), user=Depends(get_current_user)):
    items = UsersService(db).list_users(user, query=query, role=role, group_id=groupId, active=active)
    return paginate([i.model_dump() for i in items], page, pageSize)


@router.post('/users', response_model=UserResponse, status_code=201)
async def create_user(request: Request, payload: CreateUserRequest, db = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    cached = await begin_idempotent_request(request, user["codigo"], 'POST:/users')
    if cached and cached.get('status') == 'done':
        return idempotent_replay(cached['payload'], cached.get('status_code', 200))
    result = await UsersService(db).create_user(user, payload)
    body = result.model_dump()
    await store_idempotent_response(request, 201, body)
    return body


@router.get('/users/{userId}', response_model=UserResponse)
async def get_user(userId: str, db = Depends(get_db), user=Depends(get_current_user)):
    return UsersService(db).get_user(user, userId)


@router.get('/users/{userId}/details', response_model=UserResponse)
async def get_user_detail(userId: str, db = Depends(get_db), user=Depends(get_current_user)):
    """Detalle de usuario con joins de 3+ tablas y LEFT JOIN para mostrar ceros."""
    return UsersService(db).get_user_with_details(user, userId)
async def patch_user(userId: str, payload: UpdateUserRequest, db = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return await UsersService(db).patch_user(user, userId, payload)


@router.post('/users/{userId}/deactivate', response_model=UserResponse)
async def deactivate_user(userId: str, db = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return await UsersService(db).deactivate(user, userId)


@router.post('/users/{userId}/reactivate', response_model=UserResponse)
async def reactivate_user(userId: str, db = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    return await UsersService(db).reactivate(user, userId)


@router.post('/users/{userId}/password-reset', status_code=204)
async def password_reset_user(userId: str, response: Response, db = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    await UsersService(db).password_reset(user, userId)
    response.status_code = 204
    return response


@router.get('/users/{userId}', response_model=UserResponse)
async def get_user_detail(userId: str, db = Depends(get_db), user=Depends(get_current_user)):
    """Detalle de usuario con joins de 3+ tablas y LEFT JOIN para mostrar ceros."""
    return UsersService(db).get_user_with_details(user, userId)


@router.delete('/users/{userId}', response_model=UserResponse)
async def delete_user(userId: str, db = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    """Borrar usuario - muestra cuántas filas se afectaron."""
    return await UsersService(db).delete_user(user, userId)
