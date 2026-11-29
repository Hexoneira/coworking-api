from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session
from app.core.problem import AppError
from app.core.redis import get_redis
from app.core.security import hash_token
from app.db.session import get_db
from app.models.tables import Visita, Externo, Espacio, Usuario, GrupoTrabajo
from app.schemas.invitations import GuestPassData, QRCredential
from app.services.access_service import AccessService

router=APIRouter()

async def _guest_invitation(authorization: str | None):
    if not authorization or not authorization.lower().startswith('bearer '):
        raise AppError(401,'Authentication Required','Token de pase requerido','AUTHENTICATION_REQUIRED')
    token=authorization.split(' ',1)[1].strip()
    r=get_redis()
    inv_id=await r.get(f"guestpass:{hash_token(token)}")
    if not inv_id:
        raise AppError(401,'Authentication Required','Pase inválido','AUTHENTICATION_REQUIRED')
    active=await r.get(f"guestpass:active:{inv_id}")
    if active and active != hash_token(token):
        raise AppError(401,'Authentication Required','Pase rotado','AUTHENTICATION_REQUIRED')
    return inv_id

@router.get('/guest-pass', response_model=GuestPassData)
async def get_guest_pass(db:Session=Depends(get_db), authorization: str | None = Header(default=None)):
    inv_id=await _guest_invitation(authorization)
    v=db.get(Visita, inv_id)
    if not v: raise AppError(404,'Not Found','Invitación no encontrada','NOT_FOUND')
    ex=db.get(Externo,v.id_externo); sp=db.get(Espacio,v.id_espacio); host=db.get(Usuario,v.id_usuario_anfitrion)
    host_group=db.get(GrupoTrabajo, host.grupo_trabajo_id_grupo) if host else None
    meta=db.execute(__import__('sqlalchemy').text('SELECT valid_until FROM invitation_meta WHERE invitation_id=:id'),{'id':inv_id}).mappings().first()
    valid_until=meta['valid_until'] if meta and meta['valid_until'] else (v.fecha_creacion + __import__('datetime').timedelta(hours=2))
    return GuestPassData(guestName=f"{ex.nombres} {ex.apellidos}" if ex else 'Invitado', spaceName=sp.nombre if sp else v.id_espacio, hostName=f"{host.nombres} {host.apellidos}" if host else 'Host', hostGroup=host_group.nombre if host_group else '-', validUntil=valid_until)

@router.post('/guest-pass/access-credential', response_model=QRCredential)
async def guest_access_credential(db:Session=Depends(get_db), authorization: str | None = Header(default=None)):
    inv_id=await _guest_invitation(authorization)
    return await AccessService(db).issue_guest_credential(inv_id)
