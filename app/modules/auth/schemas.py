from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    codigo: str
    nombres: str
    apellidos: str
    correo: str
    contrasena: str
    grupo_id: str


class LoginRequest(BaseModel):
    codigo: str
    contrasena: str


class Verify2FARequest(BaseModel):
    codigo: str = Field(min_length=6, max_length=6)
