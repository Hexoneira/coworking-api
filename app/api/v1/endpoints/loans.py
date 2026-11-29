from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/loans')
async def list_loans():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
