from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/reservations')
async def list_reservations():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
