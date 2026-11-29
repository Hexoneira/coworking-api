from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/access-events/current')
async def current():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
