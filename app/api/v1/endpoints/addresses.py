from fastapi import APIRouter, Depends

from app.core.auth import get_current_user
from app.db.connection import get_db
from app.repositories import addresses_repo
from app.schemas.address import AddressCatalogs, CatalogItem

router = APIRouter()


@router.get('/address/catalogs', response_model=AddressCatalogs)
async def get_catalogs(db=Depends(get_db), user=Depends(get_current_user)):
    return AddressCatalogs(
        tiposLinea1=[CatalogItem(**r) for r in addresses_repo.list_tipos_linea1(db)],
        complementos=[CatalogItem(**r) for r in addresses_repo.list_complementos(db)],
        tiposComplemento=[CatalogItem(**r) for r in addresses_repo.list_tipos_complemento(db)],
    )
