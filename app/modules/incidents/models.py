from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.base import Base


class TipoFalta(Base):
    __tablename__ = "TipoFalta"
    id_tipo_falta = Column(String, primary_key=True)
    codigo = Column(String, nullable=False)
    descripcion = Column(Text)


class EstadoMulta(Base):
    __tablename__ = "EstadoMulta"
    id_estado = Column(String, primary_key=True)
    codigo = Column(String, nullable=False)
    descripcion = Column(Text)


class Incidente(Base):
    __tablename__ = "Incidente"
    id_multa = Column(String, primary_key=True)
    id_tipo_falta = Column(String, ForeignKey("TipoFalta.id_tipo_falta"), nullable=False)
    descripcion = Column(Text, nullable=False)
    fecha_falta = Column(DateTime, nullable=False)
    fin_sancion = Column(DateTime)
    id_usuario = Column(String, ForeignKey("Usuario.codigo"), nullable=False)
    id_estado_multa = Column(String, ForeignKey("EstadoMulta.id_estado"), nullable=False)
    id_prestamo_relacionado = Column(String)
    id_visita_relacionada = Column(String)
    id_elemento_involucrado = Column(String)
    id_espacio_involucrado = Column(String)
    punto_cantidad = Column(Integer)
    objeto_tipo = Column(String)
    objeto_id = Column(String)

    tipo_falta = relationship("TipoFalta", lazy="joined")
    estado = relationship("EstadoMulta", lazy="joined")
