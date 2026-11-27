from sqlalchemy import Boolean, Column, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.db.base import Base


class Rol(Base):
    __tablename__ = "Rol"

    id_rol = Column(String, primary_key=True)
    nombre = Column(String, nullable=False)
    descripcion = Column(Text)


class GrupoTrabajo(Base):
    __tablename__ = "GrupoTrabajo"

    id_grupo = Column(String, primary_key=True)
    nombre = Column(String, nullable=False)
    descripcion = Column(Text)
    estado_activo = Column(Boolean)


class Usuario(Base):
    __tablename__ = "Usuario"

    codigo = Column(String, primary_key=True)
    contrasena = Column(String, nullable=False)
    nombres = Column(String, nullable=False)
    apellidos = Column(String, nullable=False)
    correo = Column(String, nullable=False, unique=True)
    totp_secret = Column(String, nullable=False)
    estado_activo = Column(Boolean)
    id_rol = Column(String, ForeignKey("Rol.id_rol"), nullable=False)
    grupo_trabajo_id_grupo = Column(String, ForeignKey("GrupoTrabajo.id_grupo"), nullable=False)

    rol = relationship("Rol", lazy="joined")
    grupo_trabajo = relationship("GrupoTrabajo", lazy="joined")
