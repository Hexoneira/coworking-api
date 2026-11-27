from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.db.base import Base


class Espacio(Base):
    __tablename__ = "Espacio"
    id_espacio = Column(String, primary_key=True)
    nombre = Column(String, nullable=False)


class EstadoReserva(Base):
    __tablename__ = "EstadoReserva"
    id_estado = Column(String, primary_key=True)
    codigo = Column(String, nullable=False)
    descripcion = Column(Text)


class ReservaEspacio(Base):
    __tablename__ = "ReservaEspacio"
    id_reserva = Column(String, primary_key=True)
    fecha_hora_inicio = Column(DateTime, nullable=False)
    fecha_hora_fin = Column(DateTime, nullable=False)
    id_usuario = Column(String, ForeignKey("Usuario.codigo"), nullable=False)
    id_espacio = Column(String, ForeignKey("Espacio.id_espacio"), nullable=False)
    id_estado_reserva = Column(String, ForeignKey("EstadoReserva.id_estado"), nullable=False)

    espacio = relationship("Espacio", lazy="joined")
    estado = relationship("EstadoReserva", lazy="joined")
