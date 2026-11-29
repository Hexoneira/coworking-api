from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/invitations')
async def list_invitations():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
