from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/objects')
async def list_objects():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
