from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/incidents')
async def list_incidents():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
