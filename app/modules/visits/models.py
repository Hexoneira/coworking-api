from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.db.base import Base


class Externo(Base):
    __tablename__ = "Externo"
    codigo = Column(String, primary_key=True)
    nombres = Column(String, nullable=False)
    apellidos = Column(String, nullable=False)
    correo = Column(String)
    telefono = Column(String)


class Visita(Base):
    __tablename__ = "Visita"
    id_invitacion = Column(String, primary_key=True)
    fecha_creacion = Column(DateTime, nullable=False)
    fecha_hora_ingreso = Column(DateTime)
    fecha_hora_salida = Column(DateTime)
    estado = Column(String, nullable=False)
    id_usuario_anfitrion = Column(String, ForeignKey("Usuario.codigo"), nullable=False)
    id_externo = Column(String, ForeignKey("Externo.codigo"), nullable=False)
    id_espacio = Column(String, ForeignKey("Espacio.id_espacio"), nullable=False)
    codigo_acceso = Column(String)
    qr_payload = Column(Text)
    fecha_caducidad = Column(DateTime)
    motivo = Column(Text)

    externo = relationship("Externo", lazy="joined")
