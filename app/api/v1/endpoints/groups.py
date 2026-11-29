from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/groups')
async def list_groups():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
