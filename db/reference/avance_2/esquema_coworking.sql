-- =====================================================================
-- ESQUEMA COWORKING - BASE DE DATOS
-- Grupo: GLUD (Coworking)
-- Universidad Distrital Francisco José de Caldas
-- =====================================================================

-- =====================================================================
-- DROP TABLE IF EXISTS - Orden inverso según dependencias
-- =====================================================================

DROP TABLE IF EXISTS "Rol_Operaciones";
DROP TABLE IF EXISTS "Membresia_Grupo";
DROP TABLE IF EXISTS "Incidente";
DROP TABLE IF EXISTS "Prestamo";
DROP TABLE IF EXISTS "ReservaEspacio";
DROP TABLE IF EXISTS "Visita";
DROP TABLE IF EXISTS "AccesoMiembro";
DROP TABLE IF EXISTS "EstadoEspacio";
DROP TABLE IF EXISTS "DireccionComplementaria";
DROP TABLE IF EXISTS "TipoComplementoLinea2";
DROP TABLE IF EXISTS "Complemento";
DROP TABLE IF EXISTS "DireccionPrincipal";
DROP TABLE IF EXISTS "Direccion";
DROP TABLE IF EXISTS "TipoLinea1";
DROP TABLE IF EXISTS "EstadoMulta";
DROP TABLE IF EXISTS "EstadoPrestamo";
DROP TABLE IF EXISTS "EstadoReserva";
DROP TABLE IF EXISTS "EstadoElemento";
DROP TABLE IF EXISTS "HistorialEstadoObjeto";
DROP TABLE IF EXISTS "Elemento";
DROP TABLE IF EXISTS "TipoEspacio";
DROP TABLE IF EXISTS "CategoriaObjeto";
DROP TABLE IF EXISTS "TipoFalta";
DROP TABLE IF EXISTS "Operaciones";
DROP TABLE IF EXISTS "Modulo";
DROP TABLE IF EXISTS "Rol";
DROP TABLE IF EXISTS "Externo";
DROP TABLE IF EXISTS "Espacio";
DROP TABLE IF EXISTS "GrupoTrabajo";
DROP TABLE IF EXISTS "AccesoMiembro";
DROP TABLE IF EXISTS "Usuario";

-- =====================================================================
-- CREACIÓN DE TABLAS
-- =====================================================================

-- Tabla: Usuario
CREATE TABLE "Usuario" (
  "codigo" VARCHAR PRIMARY KEY,
  "contrasena" VARCHAR NOT NULL,
  "nombres" VARCHAR NOT NULL,
  "apellidos" VARCHAR NOT NULL,
  "correo" VARCHAR NOT NULL,
  "totp_secret" VARCHAR NOT NULL,
  "estado_activo" BOOLEAN,
  "id_rol" VARCHAR NOT NULL,
  "grupo_trabajo_id_grupo" VARCHAR NOT NULL,
  CONSTRAINT "uk_usuario_correo" UNIQUE ("correo")
);

-- Tabla: GrupoTrabajo
CREATE TABLE "GrupoTrabajo" (
  "id_grupo" VARCHAR PRIMARY KEY,
  "nombre" VARCHAR NOT NULL,
  "descripcion" TEXT,
  "fecha_creacion" TIMESTAMP,
  "estado_activo" BOOLEAN,
  CONSTRAINT "chk_grupo_activo" CHECK ("estado_activo" IN (TRUE, FALSE))
);

-- Tabla: Externo (Invitado)
CREATE TABLE "Externo" (
  "codigo" VARCHAR PRIMARY KEY,
  "nombres" VARCHAR NOT NULL,
  "apellidos" VARCHAR NOT NULL,
  "correo" VARCHAR,
  "telefono" VARCHAR,
  CONSTRAINT "uk_externo_telefono" UNIQUE ("telefono")
);

-- Tabla: Espacio
CREATE TABLE "Espacio" (
  "id_espacio" VARCHAR PRIMARY KEY,
  "nombre" VARCHAR NOT NULL,
  "capacidad_maxima" INTEGER NOT NULL CHECK ("capacidad_maxima" > 0),
  "modalidad_uso" VARCHAR NOT NULL,
  "id_tipo_espacio" VARCHAR NOT NULL,
  "id_direccion" VARCHAR NOT NULL,
  "id_estado_espacio" VARCHAR NOT NULL
);

-- Tabla: TipoEspacio
CREATE TABLE "TipoEspacio" (
  "id_tipo_espacio" VARCHAR PRIMARY KEY,
  "codigo" VARCHAR NOT NULL UNIQUE,
  "descripcion" TEXT
);

-- Tabla: CategoriaObjeto
CREATE TABLE "CategoriaObjeto" (
  "id_categoria" VARCHAR PRIMARY KEY,
  "nombre" VARCHAR NOT NULL,
  "descripcion" TEXT
);

-- Tabla: Elemento (Objeto)
CREATE TABLE "Elemento" (
  "id_elemento" VARCHAR PRIMARY KEY,
  "nombre" VARCHAR NOT NULL,
  "nro_serie" VARCHAR NOT NULL UNIQUE,
  "permite_prestamo_externo" BOOLEAN NOT NULL,
  "valor_estimado" DECIMAL(12,2) NOT NULL CHECK ("valor_estimado" >= 0),
  "id_categoria" VARCHAR NOT NULL,
  "id_grupo_trabajo" VARCHAR NOT NULL,
  "id_estado_elemento" VARCHAR NOT NULL
);

-- Tabla: HistorialEstadoObjeto
CREATE TABLE "HistorialEstadoObjeto" (
  "id_historial" VARCHAR PRIMARY KEY,
  "id_objeto" VARCHAR NOT NULL,
  "fecha_cambio" TIMESTAMP NOT NULL,
  "estado_anterior" VARCHAR NOT NULL,
  "nuevo_estado" VARCHAR NOT NULL,
  "observaciones" TEXT,
  "id_usuario_reporta" VARCHAR NOT NULL
);

-- Tabla: HistoricoMembresia
CREATE TABLE "HistoricoMembresia" (
  "id_historico" VARCHAR PRIMARY KEY,
  "codigo_usuario" VARCHAR NOT NULL,
  "id_grupo" VARCHAR NOT NULL,
  "id_rol" VARCHAR NOT NULL,
  "fecha_ingreso" TIMESTAMP NOT NULL,
  "fecha_fin" TIMESTAMP,
  "estado" VARCHAR NOT NULL
);

-- Tabla: Rol
CREATE TABLE "Rol" (
  "id_rol" VARCHAR PRIMARY KEY,
  "nombre" VARCHAR NOT NULL,
  "descripcion" TEXT
);

-- Tabla: Modulo
CREATE TABLE "Modulo" (
  "id_modulo" VARCHAR PRIMARY KEY,
  "nombre" VARCHAR NOT NULL,
  "descripcion" TEXT
);

-- Tabla: Operaciones
CREATE TABLE "Operaciones" (
  "id_operacion" VARCHAR PRIMARY KEY,
  "nombre" VARCHAR NOT NULL,
  "descripcion" TEXT,
  "id_modulo" VARCHAR NOT NULL
);

-- Tabla: TipoFalta
CREATE TABLE "TipoFalta" (
  "id_tipo_falta" VARCHAR PRIMARY KEY,
  "codigo" VARCHAR NOT NULL UNIQUE,
  "descripcion" TEXT
);

-- Tabla: Incidente (Amonestacion)
CREATE TABLE "Incidente" (
  "id_multa" VARCHAR PRIMARY KEY,
  "id_tipo_falta" VARCHAR NOT NULL,
  "descripcion" TEXT NOT NULL,
  "fecha_falta" TIMESTAMP NOT NULL,
  "fin_sancion" TIMESTAMP,
  "id_usuario" VARCHAR NOT NULL,
  "id_estado_multa" VARCHAR NOT NULL,
  "id_prestamo_relacionado" VARCHAR,
  "id_visita_relacionada" VARCHAR,
  "id_elemento_involucrado" VARCHAR,
  "id_espacio_involucrado" VARCHAR
);

-- Tabla: EstadoElemento
CREATE TABLE "EstadoElemento" (
  "id_estado" VARCHAR PRIMARY KEY,
  "codigo" VARCHAR NOT NULL UNIQUE,
  "descripcion" TEXT
);

-- Tabla: EstadoReserva
CREATE TABLE "EstadoReserva" (
  "id_estado" VARCHAR PRIMARY KEY,
  "codigo" VARCHAR NOT NULL UNIQUE,
  "descripcion" TEXT
);

-- Tabla: EstadoPrestamo
CREATE TABLE "EstadoPrestamo" (
  "id_estado" VARCHAR PRIMARY KEY,
  "codigo" VARCHAR NOT NULL UNIQUE,
  "descripcion" TEXT
);

-- Tabla: EstadoMulta
CREATE TABLE "EstadoMulta" (
  "id_estado" VARCHAR PRIMARY KEY,
  "codigo" VARCHAR NOT NULL UNIQUE,
  "descripcion" TEXT
);

-- Tabla: EstadoEspacio
CREATE TABLE "EstadoEspacio" (
  "id_estado" VARCHAR PRIMARY KEY,
  "codigo" VARCHAR NOT NULL UNIQUE,
  "descripcion" TEXT
);

-- Tabla: Visita (para registros de acceso de invitados)
CREATE TABLE "Visita" (
  "id_invitacion" VARCHAR PRIMARY KEY,
  "fecha_creacion" TIMESTAMP NOT NULL,
  "fecha_hora_ingreso" TIMESTAMP,
  "fecha_hora_salida" TIMESTAMP,
  "estado" VARCHAR NOT NULL,
  "id_usuario_anfitrion" VARCHAR NOT NULL,
  "id_externo" VARCHAR NOT NULL,
  "id_espacio" VARCHAR NOT NULL
);

-- Tabla: AccesoMiembro
CREATE TABLE "AccesoMiembro" (
  "id_acceso" VARCHAR PRIMARY KEY,
  "codigo_usuario" VARCHAR NOT NULL,
  "fecha_hora_ingreso" TIMESTAMP NOT NULL,
  "fecha_hora_salida" TIMESTAMP,
  "estado" VARCHAR NOT NULL
);

-- Tabla: ReservaEspacio
CREATE TABLE "ReservaEspacio" (
  "id_reserva" VARCHAR PRIMARY KEY,
  "fecha_hora_inicio" TIMESTAMP NOT NULL,
  "fecha_hora_fin" TIMESTAMP NOT NULL CHECK ("fecha_hora_fin" > "fecha_hora_inicio"),
  "id_usuario" VARCHAR NOT NULL,
  "id_espacio" VARCHAR NOT NULL,
  "id_estado_reserva" VARCHAR NOT NULL
);

-- Tabla: Prestamo
CREATE TABLE "Prestamo" (
  "id_prestamo" VARCHAR PRIMARY KEY,
  "fecha_prestamo" TIMESTAMP NOT NULL,
  "devolucion_esperada" TIMESTAMP NOT NULL CHECK ("devolucion_esperada" > "fecha_prestamo"),
  "devolucion_real" TIMESTAMP,
  "id_usuario_solicitante" VARCHAR NOT NULL,
  "id_elemento" VARCHAR NOT NULL,
  "id_estado_prestamo" VARCHAR NOT NULL
);

-- Tabla: Rol_Operaciones (relación N:M)
CREATE TABLE "Rol_Operaciones" (
  "id_rol" VARCHAR NOT NULL,
  "id_operacion" VARCHAR NOT NULL,
  PRIMARY KEY ("id_rol", "id_operacion")
);

-- Tabla: Membresia_Grupo
CREATE TABLE "Membresia_Grupo" (
  "id_codgrupo" VARCHAR NOT NULL,
  "codigo_usuario" VARCHAR NOT NULL,
  "estado" VARCHAR NOT NULL CHECK ("estado" IN ('activo', 'inactivo')),
  "periodo" VARCHAR NOT NULL,
  PRIMARY KEY ("id_codgrupo", "codigo_usuario")
);

-- Tabla: Direccion (sobrediseño temporal)
CREATE TABLE "Direccion" (
  "id_direccion" VARCHAR PRIMARY KEY,
  "ciudad" VARCHAR NOT NULL,
  "departamento" VARCHAR NOT NULL
);

-- Tabla: DireccionPrincipal (sobrediseño temporal)
CREATE TABLE "DireccionPrincipal" (
  "id_direccion" VARCHAR PRIMARY KEY,
  "numero1" VARCHAR,
  "numero2" VARCHAR,
  "numero3" VARCHAR,
  "id_tipo_linea1" VARCHAR NOT NULL,
  "id_complemento1" VARCHAR,
  "id_complemento2" VARCHAR,
  "id_complemento3" VARCHAR
);

-- Tabla: DireccionComplementaria (sobrediseño temporal)
CREATE TABLE "DireccionComplementaria" (
  "id_complemento" VARCHAR PRIMARY KEY,
  "id_direccion" VARCHAR NOT NULL,
  "orden" INTEGER NOT NULL CHECK ("orden" >= 1),
  "id_tipo_complemento" VARCHAR NOT NULL,
  "texto" VARCHAR NOT NULL
);

-- Tabla: TipoLinea1 (sobrediseño temporal)
CREATE TABLE "TipoLinea1" (
  "id_tipo_linea1" VARCHAR PRIMARY KEY,
  "codigo" VARCHAR NOT NULL UNIQUE,
  "descripcion" TEXT
);

-- Tabla: TipoComplementoLinea2 (sobrediseño temporal)
CREATE TABLE "TipoComplementoLinea2" (
  "id_tipo_complemento" VARCHAR PRIMARY KEY,
  "codigo" VARCHAR NOT NULL UNIQUE,
  "descripcion" TEXT
);

-- Tabla: Complemento (sobrediseño temporal)
CREATE TABLE "Complemento" (
  "id_complemento" VARCHAR PRIMARY KEY,
  "codigo" VARCHAR NOT NULL UNIQUE,
  "descripcion" TEXT
);

-- =====================================================================
-- CLAVES FORÁNEAS (FKs)
-- =====================================================================

ALTER TABLE "Usuario" ADD FOREIGN KEY ("id_rol") REFERENCES "Rol" ("id_rol") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Usuario" ADD FOREIGN KEY ("grupo_trabajo_id_grupo") REFERENCES "GrupoTrabajo" ("id_grupo") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "Espacio" ADD FOREIGN KEY ("id_tipo_espacio") REFERENCES "TipoEspacio" ("id_tipo_espacio") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Espacio" ADD FOREIGN KEY ("id_direccion") REFERENCES "Direccion" ("id_direccion") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Espacio" ADD FOREIGN KEY ("id_estado_espacio") REFERENCES "EstadoEspacio" ("id_estado") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "Elemento" ADD FOREIGN KEY ("id_categoria") REFERENCES "CategoriaObjeto" ("id_categoria") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Elemento" ADD FOREIGN KEY ("id_grupo_trabajo") REFERENCES "GrupoTrabajo" ("id_grupo") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Elemento" ADD FOREIGN KEY ("id_estado_elemento") REFERENCES "EstadoElemento" ("id_estado") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "Operaciones" ADD FOREIGN KEY ("id_modulo") REFERENCES "Modulo" ("id_modulo") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "Incidente" ADD FOREIGN KEY ("id_usuario") REFERENCES "Usuario" ("codigo") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Incidente" ADD FOREIGN KEY ("id_tipo_falta") REFERENCES "TipoFalta" ("id_tipo_falta") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Incidente" ADD FOREIGN KEY ("id_estado_multa") REFERENCES "EstadoMulta" ("id_estado") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Incidente" ADD FOREIGN KEY ("id_prestamo_relacionado") REFERENCES "Prestamo" ("id_prestamo") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Incidente" ADD FOREIGN KEY ("id_visita_relacionada") REFERENCES "Visita" ("id_invitacion") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Incidente" ADD FOREIGN KEY ("id_elemento_involucrado") REFERENCES "Elemento" ("id_elemento") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Incidente" ADD FOREIGN KEY ("id_espacio_involucrado") REFERENCES "Espacio" ("id_espacio") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "Visita" ADD FOREIGN KEY ("id_usuario_anfitrion") REFERENCES "Usuario" ("codigo") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Visita" ADD FOREIGN KEY ("id_externo") REFERENCES "Externo" ("codigo") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Visita" ADD FOREIGN KEY ("id_espacio") REFERENCES "Espacio" ("id_espacio") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "ReservaEspacio" ADD FOREIGN KEY ("id_usuario") REFERENCES "Usuario" ("codigo") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "ReservaEspacio" ADD FOREIGN KEY ("id_espacio") REFERENCES "Espacio" ("id_espacio") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "ReservaEspacio" ADD FOREIGN KEY ("id_estado_reserva") REFERENCES "EstadoReserva" ("id_estado") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "Prestamo" ADD FOREIGN KEY ("id_usuario_solicitante") REFERENCES "Usuario" ("codigo") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Prestamo" ADD FOREIGN KEY ("id_elemento") REFERENCES "Elemento" ("id_elemento") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Prestamo" ADD FOREIGN KEY ("id_estado_prestamo") REFERENCES "EstadoPrestamo" ("id_estado") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "Direccion" ADD FOREIGN KEY ("id_direccion") REFERENCES "DireccionPrincipal" ("id_direccion") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "DireccionComplementaria" ADD FOREIGN KEY ("id_direccion") REFERENCES "Direccion" ("id_direccion") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "DireccionPrincipal" ADD FOREIGN KEY ("id_tipo_linea1") REFERENCES "TipoLinea1" ("id_tipo_linea1") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "DireccionPrincipal" ADD FOREIGN KEY ("id_complemento1") REFERENCES "Complemento" ("id_complemento") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "DireccionPrincipal" ADD FOREIGN KEY ("id_complemento2") REFERENCES "Complemento" ("id_complemento") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "DireccionPrincipal" ADD FOREIGN KEY ("id_complemento3") REFERENCES "Complemento" ("id_complemento") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "DireccionComplementaria" ADD FOREIGN KEY ("id_tipo_complemento") REFERENCES "TipoComplementoLinea2" ("id_tipo_complemento") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "Rol_Operaciones" ADD FOREIGN KEY ("id_rol") REFERENCES "Rol" ("id_rol") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Rol_Operaciones" ADD FOREIGN KEY ("id_operacion") REFERENCES "Operaciones" ("id_operacion") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "Membresia_Grupo" ADD FOREIGN KEY ("codigo_usuario") REFERENCES "Usuario" ("codigo") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "Membresia_Grupo" ADD FOREIGN KEY ("id_codgrupo") REFERENCES "GrupoTrabajo" ("id_grupo") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "HistorialEstadoObjeto" ADD FOREIGN KEY ("id_objeto") REFERENCES "Elemento" ("id_elemento") DEFERRABLE INITIALLY IMMEDIATE;
ALTER TABLE "HistorialEstadoObjeto" ADD FOREIGN KEY ("id_usuario_reporta") REFERENCES "Usuario" ("codigo") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "AccesoMiembro" ADD FOREIGN KEY ("codigo_usuario") REFERENCES "Usuario" ("codigo") DEFERRABLE INITIALLY IMMEDIATE;

-- =====================================================================

-- =====================================================================
-- SOPORTE V1 (aplicación web): auditoría y metadatos. Idempotente, sin drops.
-- =====================================================================

CREATE TABLE IF NOT EXISTS audit_log (
    id VARCHAR PRIMARY KEY,
    request_id VARCHAR,
    actor_user_id VARCHAR,
    action VARCHAR NOT NULL,
    resource_type VARCHAR NOT NULL,
    resource_id VARCHAR,
    status_code INTEGER,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_security_state (
    user_id VARCHAR PRIMARY KEY,
    password_change_required BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS reservation_reason (
    reservation_id VARCHAR PRIMARY KEY,
    reason TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS invitation_meta (
    invitation_id VARCHAR PRIMARY KEY,
    purpose TEXT,
    valid_until TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Columnas de compatibilidad v1 sobre tablas del Avance 2 (idempotente)
ALTER TABLE "Prestamo" ADD COLUMN IF NOT EXISTS "motivo" TEXT;
ALTER TABLE "Visita" ADD COLUMN IF NOT EXISTS "codigo_acceso" VARCHAR;
ALTER TABLE "Visita" ADD COLUMN IF NOT EXISTS "qr_payload" TEXT;
ALTER TABLE "Visita" ADD COLUMN IF NOT EXISTS "fecha_caducidad" TIMESTAMP;
ALTER TABLE "Visita" ADD COLUMN IF NOT EXISTS "motivo" TEXT;
ALTER TABLE "Incidente" ADD COLUMN IF NOT EXISTS "punto_cantidad" INTEGER;
ALTER TABLE "Incidente" ADD COLUMN IF NOT EXISTS "objeto_tipo" VARCHAR;
ALTER TABLE "Incidente" ADD COLUMN IF NOT EXISTS "objeto_id" VARCHAR;
