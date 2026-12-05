from pydantic import BaseModel, Field


class CatalogItem(BaseModel):
    id: str
    codigo: str
    descripcion: str | None = None


class AddressCatalogs(BaseModel):
    tiposLinea1: list[CatalogItem]
    complementos: list[CatalogItem]
    tiposComplemento: list[CatalogItem]


class AddressExtraInput(BaseModel):
    tipoComplementoId: str = Field(min_length=1)
    texto: str = Field(min_length=1)


class AddressInput(BaseModel):
    ciudad: str = Field(min_length=1)
    departamento: str = Field(min_length=1)
    tipoLinea1Id: str = Field(min_length=1)
    numero1: str | None = None
    complemento1Id: str | None = None
    numero2: str | None = None
    complemento2Id: str | None = None
    numero3: str | None = None
    complemento3Id: str | None = None
    extras: list[AddressExtraInput] = Field(default_factory=list)


class AddressExtra(BaseModel):
    orden: int
    tipoComplementoId: str
    tipoCodigo: str
    texto: str


class Address(BaseModel):
    id: str
    ciudad: str
    departamento: str
    tipoLinea1Id: str
    tipoLinea1Codigo: str
    numero1: str | None = None
    complemento1Id: str | None = None
    complemento1Codigo: str | None = None
    numero2: str | None = None
    complemento2Id: str | None = None
    complemento2Codigo: str | None = None
    numero3: str | None = None
    complemento3Id: str | None = None
    complemento3Codigo: str | None = None
    extras: list[AddressExtra] = Field(default_factory=list)
