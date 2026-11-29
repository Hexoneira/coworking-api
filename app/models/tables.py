from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Rol(Base):
    __tablename__ = "Rol"

    id_rol: Mapped[str] = mapped_column(String, primary_key=True)
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)


class GrupoTrabajo(Base):
    __tablename__ = "GrupoTrabajo"

    id_grupo: Mapped[str] = mapped_column(String, primary_key=True)
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    fecha_creacion: Mapped[datetime | None] = mapped_column(DateTime)
    estado_activo: Mapped[bool | None] = mapped_column(Boolean)


class Usuario(Base):
    __tablename__ = "Usuario"

    codigo: Mapped[str] = mapped_column(String, primary_key=True)
    contrasena: Mapped[str] = mapped_column(String, nullable=False)
    nombres: Mapped[str] = mapped_column(String, nullable=False)
    apellidos: Mapped[str] = mapped_column(String, nullable=False)
    correo: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    totp_secret: Mapped[str] = mapped_column(String, nullable=False)
    estado_activo: Mapped[bool | None] = mapped_column(Boolean)
    id_rol: Mapped[str] = mapped_column(ForeignKey("Rol.id_rol"), nullable=False)
    grupo_trabajo_id_grupo: Mapped[str] = mapped_column(ForeignKey("GrupoTrabajo.id_grupo"), nullable=False)

    rol: Mapped[Rol] = relationship()
    grupo_trabajo: Mapped[GrupoTrabajo] = relationship()


class Externo(Base):
    __tablename__ = "Externo"

    codigo: Mapped[str] = mapped_column(String, primary_key=True)
    nombres: Mapped[str] = mapped_column(String, nullable=False)
    apellidos: Mapped[str] = mapped_column(String, nullable=False)
    correo: Mapped[str | None] = mapped_column(String)
    telefono: Mapped[str | None] = mapped_column(String, unique=True)


class TipoEspacio(Base):
    __tablename__ = "TipoEspacio"

    id_tipo_espacio: Mapped[str] = mapped_column(String, primary_key=True)
    codigo: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text)


class EstadoEspacio(Base):
    __tablename__ = "EstadoEspacio"

    id_estado: Mapped[str] = mapped_column(String, primary_key=True)
    codigo: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text)


class Direccion(Base):
    __tablename__ = "Direccion"

    id_direccion: Mapped[str] = mapped_column(String, primary_key=True)
    ciudad: Mapped[str] = mapped_column(String, nullable=False)
    departamento: Mapped[str] = mapped_column(String, nullable=False)


class Espacio(Base):
    __tablename__ = "Espacio"

    id_espacio: Mapped[str] = mapped_column(String, primary_key=True)
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    capacidad_maxima: Mapped[int] = mapped_column(Integer, nullable=False)
    modalidad_uso: Mapped[str] = mapped_column(String, nullable=False)
    id_tipo_espacio: Mapped[str] = mapped_column(ForeignKey("TipoEspacio.id_tipo_espacio"), nullable=False)
    id_direccion: Mapped[str] = mapped_column(ForeignKey("Direccion.id_direccion"), nullable=False)
    id_estado_espacio: Mapped[str] = mapped_column(ForeignKey("EstadoEspacio.id_estado"), nullable=False)

    tipo_espacio: Mapped[TipoEspacio] = relationship()
    estado_espacio: Mapped[EstadoEspacio] = relationship()


class EstadoReserva(Base):
    __tablename__ = "EstadoReserva"

    id_estado: Mapped[str] = mapped_column(String, primary_key=True)
    codigo: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text)


class ReservaEspacio(Base):
    __tablename__ = "ReservaEspacio"

    id_reserva: Mapped[str] = mapped_column(String, primary_key=True)
    fecha_hora_inicio: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fecha_hora_fin: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    id_usuario: Mapped[str] = mapped_column(ForeignKey("Usuario.codigo"), nullable=False)
    id_espacio: Mapped[str] = mapped_column(ForeignKey("Espacio.id_espacio"), nullable=False)
    id_estado_reserva: Mapped[str] = mapped_column(ForeignKey("EstadoReserva.id_estado"), nullable=False)

    usuario: Mapped[Usuario] = relationship()
    espacio: Mapped[Espacio] = relationship()
    estado_reserva: Mapped[EstadoReserva] = relationship()


class CategoriaObjeto(Base):
    __tablename__ = "CategoriaObjeto"

    id_categoria: Mapped[str] = mapped_column(String, primary_key=True)
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)


class EstadoElemento(Base):
    __tablename__ = "EstadoElemento"

    id_estado: Mapped[str] = mapped_column(String, primary_key=True)
    codigo: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text)


class Elemento(Base):
    __tablename__ = "Elemento"

    id_elemento: Mapped[str] = mapped_column(String, primary_key=True)
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    nro_serie: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    permite_prestamo_externo: Mapped[bool] = mapped_column(Boolean, nullable=False)
    valor_estimado: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    id_categoria: Mapped[str] = mapped_column(ForeignKey("CategoriaObjeto.id_categoria"), nullable=False)
    id_grupo_trabajo: Mapped[str] = mapped_column(ForeignKey("GrupoTrabajo.id_grupo"), nullable=False)
    id_estado_elemento: Mapped[str] = mapped_column(ForeignKey("EstadoElemento.id_estado"), nullable=False)

    categoria: Mapped[CategoriaObjeto] = relationship()
    grupo_trabajo: Mapped[GrupoTrabajo] = relationship()
    estado_elemento: Mapped[EstadoElemento] = relationship()


class EstadoPrestamo(Base):
    __tablename__ = "EstadoPrestamo"

    id_estado: Mapped[str] = mapped_column(String, primary_key=True)
    codigo: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text)


class Prestamo(Base):
    __tablename__ = "Prestamo"

    id_prestamo: Mapped[str] = mapped_column(String, primary_key=True)
    fecha_prestamo: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    devolucion_esperada: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    devolucion_real: Mapped[datetime | None] = mapped_column(DateTime)
    id_usuario_solicitante: Mapped[str] = mapped_column(ForeignKey("Usuario.codigo"), nullable=False)
    id_elemento: Mapped[str] = mapped_column(ForeignKey("Elemento.id_elemento"), nullable=False)
    id_estado_prestamo: Mapped[str] = mapped_column(ForeignKey("EstadoPrestamo.id_estado"), nullable=False)

    usuario: Mapped[Usuario] = relationship()
    elemento: Mapped[Elemento] = relationship()
    estado_prestamo: Mapped[EstadoPrestamo] = relationship()


class Visita(Base):
    __tablename__ = "Visita"

    id_invitacion: Mapped[str] = mapped_column(String, primary_key=True)
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fecha_hora_ingreso: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_hora_salida: Mapped[datetime | None] = mapped_column(DateTime)
    estado: Mapped[str] = mapped_column(String, nullable=False)
    id_usuario_anfitrion: Mapped[str] = mapped_column(ForeignKey("Usuario.codigo"), nullable=False)
    id_externo: Mapped[str] = mapped_column(ForeignKey("Externo.codigo"), nullable=False)
    id_espacio: Mapped[str] = mapped_column(ForeignKey("Espacio.id_espacio"), nullable=False)

    anfitrion: Mapped[Usuario] = relationship()
    externo: Mapped[Externo] = relationship()
    espacio: Mapped[Espacio] = relationship()


class AccesoMiembro(Base):
    __tablename__ = "AccesoMiembro"

    id_acceso: Mapped[str] = mapped_column(String, primary_key=True)
    codigo_usuario: Mapped[str] = mapped_column(ForeignKey("Usuario.codigo"), nullable=False)
    fecha_hora_ingreso: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fecha_hora_salida: Mapped[datetime | None] = mapped_column(DateTime)
    estado: Mapped[str] = mapped_column(String, nullable=False)

    usuario: Mapped[Usuario] = relationship()


class TipoFalta(Base):
    __tablename__ = "TipoFalta"

    id_tipo_falta: Mapped[str] = mapped_column(String, primary_key=True)
    codigo: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text)


class EstadoMulta(Base):
    __tablename__ = "EstadoMulta"

    id_estado: Mapped[str] = mapped_column(String, primary_key=True)
    codigo: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text)


class Incidente(Base):
    __tablename__ = "Incidente"

    id_multa: Mapped[str] = mapped_column(String, primary_key=True)
    id_tipo_falta: Mapped[str] = mapped_column(ForeignKey("TipoFalta.id_tipo_falta"), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    fecha_falta: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fin_sancion: Mapped[datetime | None] = mapped_column(DateTime)
    id_usuario: Mapped[str] = mapped_column(ForeignKey("Usuario.codigo"), nullable=False)
    id_estado_multa: Mapped[str] = mapped_column(ForeignKey("EstadoMulta.id_estado"), nullable=False)
    id_prestamo_relacionado: Mapped[str | None] = mapped_column(ForeignKey("Prestamo.id_prestamo"))
    id_visita_relacionada: Mapped[str | None] = mapped_column(ForeignKey("Visita.id_invitacion"))
    id_elemento_involucrado: Mapped[str | None] = mapped_column(ForeignKey("Elemento.id_elemento"))
    id_espacio_involucrado: Mapped[str | None] = mapped_column(ForeignKey("Espacio.id_espacio"))


class MembresiaGrupo(Base):
    __tablename__ = "Membresia_Grupo"

    id_codgrupo: Mapped[str] = mapped_column(ForeignKey("GrupoTrabajo.id_grupo"), primary_key=True)
    codigo_usuario: Mapped[str] = mapped_column(ForeignKey("Usuario.codigo"), primary_key=True)
    estado: Mapped[str] = mapped_column(String, nullable=False)
    periodo: Mapped[str] = mapped_column(String, nullable=False)


class HistoricoMembresia(Base):
    __tablename__ = "HistoricoMembresia"

    id_historico: Mapped[str] = mapped_column(String, primary_key=True)
    codigo_usuario: Mapped[str] = mapped_column(String, nullable=False)
    id_grupo: Mapped[str] = mapped_column(String, nullable=False)
    id_rol: Mapped[str] = mapped_column(String, nullable=False)
    fecha_ingreso: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fecha_fin: Mapped[datetime | None] = mapped_column(DateTime)
    estado: Mapped[str] = mapped_column(String, nullable=False)


class HistorialEstadoObjeto(Base):
    __tablename__ = "HistorialEstadoObjeto"

    id_historial: Mapped[str] = mapped_column(String, primary_key=True)
    id_objeto: Mapped[str] = mapped_column(ForeignKey("Elemento.id_elemento"), nullable=False)
    fecha_cambio: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    estado_anterior: Mapped[str] = mapped_column(String, nullable=False)
    nuevo_estado: Mapped[str] = mapped_column(String, nullable=False)
    observaciones: Mapped[str | None] = mapped_column(Text)
    id_usuario_reporta: Mapped[str] = mapped_column(ForeignKey("Usuario.codigo"), nullable=False)
