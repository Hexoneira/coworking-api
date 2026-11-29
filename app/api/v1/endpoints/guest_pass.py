from fastapi import APIRouter
from app.core.problem import AppError
router=APIRouter()
@router.get('/guest-pass')
async def get_guest_pass():
    raise AppError(501,'Not Implemented','Pendiente','NOT_IMPLEMENTED')
