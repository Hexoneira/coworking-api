from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.auth import get_current_user, require_csrf
from app.core.pagination import paginate
from app.db.session import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.inventory import Category, CreateCategoryRequest, UpdateCategoryRequest
from app.services.inventory_service import InventoryService
router=APIRouter()
@router.get('/categories', response_model=PaginatedResponse[Category])
async def list_categories(page:int=1,pageSize:int=20,db:Session=Depends(get_db),user=Depends(get_current_user)):
    items=InventoryService(db).list_categories(); return paginate([i.model_dump() for i in items], page, pageSize)
@router.post('/categories', response_model=Category, status_code=201)
async def create_category(payload:CreateCategoryRequest,db:Session=Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return InventoryService(db).create_category(user,payload)
@router.patch('/categories/{categoryId}', response_model=Category)
async def patch_category(categoryId:str,payload:UpdateCategoryRequest,db:Session=Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return InventoryService(db).patch_category(user,categoryId,payload)
