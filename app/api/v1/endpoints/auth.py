from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.auth import get_current_session, get_current_user, require_csrf
from app.core.config import settings
from app.core.redis import dumps, get_redis
from app.core.security import generate_opaque_token, hash_token
from app.db.session import get_db
from app.schemas.auth import AuthSessionResponse, ChangePasswordRequest, LoginRequest, LogoutAllRequest
from app.services import auth_service
from app.services.sessions import get_session

router = APIRouter(prefix="/auth")


def _set_session_cookie(response: Response, sid: str) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=sid,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
        max_age=settings.session_ttl_seconds,
    )


def _set_csrf_cookie(response: Response, csrf_token: str) -> None:
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
        max_age=settings.session_ttl_seconds,
    )


@router.post("/login", response_model=AuthSessionResponse)
async def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    session_response, sid = await auth_service.login(db, payload.documentNumber, payload.password)
    _set_session_cookie(response, sid)
    _set_csrf_cookie(response, session_response.csrfToken)
    return session_response


@router.get("/session", response_model=AuthSessionResponse)
async def session(request: Request, response: Response, db: Session = Depends(get_db), user=Depends(get_current_user), sess=Depends(get_current_session)):
    cookie_csrf = request.cookies.get(settings.csrf_cookie_name)
    body = await auth_service.get_session_response(db, user, sess, cookie_csrf)
    _set_session_cookie(response, request.state.session_id)
    _set_csrf_cookie(response, body.csrfToken)
    return body


@router.post("/logout", status_code=204)
async def logout(response: Response, _=Depends(require_csrf), sess=Depends(get_current_session)):
    await auth_service.logout(sess["sid"])
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    response.status_code = 204
    return response


@router.post("/change-password", status_code=204)
async def change_password(payload: ChangePasswordRequest, request: Request, response: Response, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf), sess=Depends(get_current_session)):
    new_sid = await auth_service.change_password(db, user, payload.currentPassword, payload.newPassword, sess["sid"])
    new_session = await get_session(new_sid)
    csrf = generate_opaque_token(32)
    if new_session:
        new_session["csrf_hash"] = hash_token(csrf)
        await get_redis().set(f"session:{hash_token(new_sid)}", dumps(new_session), ex=settings.session_ttl_seconds)
    _set_session_cookie(response, new_sid)
    _set_csrf_cookie(response, csrf)
    response.status_code = 204
    return response


@router.post("/logout-all", status_code=204)
async def logout_all(payload: LogoutAllRequest, response: Response, db: Session = Depends(get_db), user=Depends(get_current_user), _=Depends(require_csrf)):
    await auth_service.logout_all(db, user, payload.password)
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    response.status_code = 204
    return response
