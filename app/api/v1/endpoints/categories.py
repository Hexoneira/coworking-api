from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/categories')
async def list_categories():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
