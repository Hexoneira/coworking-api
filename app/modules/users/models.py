from sqlalchemy import Column, String

from app.db.base import Base


class MembresiaGrupo(Base):
    __tablename__ = "Membresia_Grupo"

    id_codgrupo = Column(String, primary_key=True)
    codigo_usuario = Column(String, primary_key=True)
    estado = Column(String, nullable=False)
    periodo = Column(String, nullable=False)
