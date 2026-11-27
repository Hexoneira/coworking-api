from sqlalchemy import Column, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.db.base import Base


class EstadoPrestamo(Base):
    __tablename__ = "EstadoPrestamo"
    id_estado = Column(String, primary_key=True)
    codigo = Column(String, nullable=False)
    descripcion = Column(Text)


class EstadoElemento(Base):
    __tablename__ = "EstadoElemento"
    id_estado = Column(String, primary_key=True)
    codigo = Column(String, nullable=False)
    descripcion = Column(Text)


class Elemento(Base):
    __tablename__ = "Elemento"
    id_elemento = Column(String, primary_key=True)
    nombre = Column(String, nullable=False)
    nro_serie = Column(String, nullable=False)
    id_estado_elemento = Column(String, ForeignKey("EstadoElemento.id_estado"), nullable=False)
    estado = relationship("EstadoElemento", lazy="joined")


class Prestamo(Base):
    __tablename__ = "Prestamo"
    id_prestamo = Column(String, primary_key=True)
    fecha_prestamo = Column(DateTime, nullable=False)
    devolucion_esperada = Column(DateTime, nullable=False)
    devolucion_real = Column(DateTime)
    id_usuario_solicitante = Column(String, ForeignKey("Usuario.codigo"), nullable=False)
    id_elemento = Column(String, ForeignKey("Elemento.id_elemento"), nullable=False)
    id_estado_prestamo = Column(String, ForeignKey("EstadoPrestamo.id_estado"), nullable=False)
    motivo = Column(Text)

    elemento = relationship("Elemento", lazy="joined")
    estado = relationship("EstadoPrestamo", lazy="joined")
