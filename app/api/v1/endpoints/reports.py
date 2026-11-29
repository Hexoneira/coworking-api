from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/reports/guest-entries')
async def guest_entries():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
