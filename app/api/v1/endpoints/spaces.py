from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/spaces')
async def list_spaces():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
