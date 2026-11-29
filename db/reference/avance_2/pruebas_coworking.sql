-- =====================================================================
-- PRUEBAS COWORKING - RESTRICCIONES Y OPERACIONES
-- Grupo: GLUD (Coworking)
-- Universidad Distrital Francisco José de Caldas
-- =====================================================================

-- =====================================================================
-- RECHAZOS POR CADA TIPO DE RESTRICCIÓN DECLARADA
-- Cada bloque intenta insertar un valor inválido y captura la excepción.
-- =====================================================================

-- [PK] Usuario.codigo duplicado: U001 ya existe desde poblar_coworking.sql
DO $$ BEGIN
  INSERT INTO "Usuario" ("codigo","contrasena","nombres","apellidos","correo","totp_secret","estado_activo","id_rol","grupo_trabajo_id_grupo")
  VALUES ('U001','otro_hash','Duplicado','Test','dup@coworking.com','X',true,'R01','G-AZUL');
EXCEPTION WHEN unique_violation THEN
  RAISE NOTICE '[OK] Rechazo PK: Usuario.codigo U001 ya existe'; END $$;

-- [PK compuesta] Rol_Operaciones (R01, OP01) ya existe desde poblar_coworking.sql
DO $$ BEGIN
  INSERT INTO "Rol_Operaciones" ("id_rol","id_operacion") VALUES ('R01','OP01');
EXCEPTION WHEN unique_violation THEN
  RAISE NOTICE '[OK] Rechazo PK compuesta: Rol_Operaciones (R01, OP01) ya existe'; END $$;

-- [NOT NULL] Usuario.correo llega NULL, y la columna es NOT NULL
DO $$ BEGIN
  INSERT INTO "Usuario" ("codigo","contrasena","nombres","apellidos","correo","totp_secret","estado_activo","id_rol","grupo_trabajo_id_grupo")
  VALUES ('UNULL1','x','Sin','Correo',NULL,'X',true,'R01','G-AZUL');
EXCEPTION WHEN not_null_violation THEN
  RAISE NOTICE '[OK] Rechazo NOT NULL: Usuario.correo'; END $$;

-- [CHECK] Membresia_Grupo.estado solo acepta 'activo' o 'inactivo'
DO $$ BEGIN
  INSERT INTO "Membresia_Grupo" ("id_codgrupo","codigo_usuario","estado","periodo")
  VALUES ('G-AZUL','U002','suspendido','2025-2');
EXCEPTION WHEN check_violation THEN
  RAISE NOTICE '[OK] Rechazo CHECK: Membresia_Grupo.estado IN (activo, inactivo)'; END $$;

-- [CHECK] Prestamo: la devolucion_esperada no puede ser anterior al prestamo
DO $$ BEGIN
  INSERT INTO "Prestamo" ("id_prestamo","fecha_prestamo","devolucion_esperada","devolucion_real","id_usuario_solicitante","id_elemento","id_estado_prestamo")
  VALUES ('PFAIL4', NOW(), NOW() - INTERVAL '5 days', NULL, 'U001', 'E001', 'EP01');
EXCEPTION WHEN check_violation THEN
  RAISE NOTICE '[OK] Rechazo CHECK: Prestamo (devolucion_esperada > fecha_prestamo)'; END $$;

-- [CHECK] Elemento: valor_estimado no puede ser negativo
DO $$ BEGIN
  INSERT INTO "Elemento" ("id_elemento","nombre","nro_serie","permite_prestamo_externo","valor_estimado","id_categoria","id_grupo_trabajo","id_estado_elemento")
  VALUES ('EFNEG','Papel','PP-001',true,-100.00,'C08','G-AZUL','EELE01');
EXCEPTION WHEN check_violation THEN
  RAISE NOTICE '[OK] Rechazo CHECK: Elemento (valor_estimado >= 0)'; END $$;

-- [CHECK] Visita: capacidad_maxima debe ser > 0 (en Espacio)
-- Nota: El CHECK está en Espacio, no en Visita. Probamos con un espacio inválido.
DO $$ BEGIN
  INSERT INTO "Espacio" ("id_espacio","nombre","capacidad_maxima","modalidad_uso","id_tipo_espacio","id_direccion","id_estado_espacio")
  VALUES ('ESPFAIL','Sala Fail',0,'Reserva','TE01','D001','ESE01');
EXCEPTION WHEN check_violation THEN
  RAISE NOTICE '[OK] Rechazo CHECK: Espacio (capacidad_maxima > 0)'; END $$;

-- [FK] Usuario.id_rol -> Rol inexistente
DO $$ BEGIN
  INSERT INTO "Usuario" ("codigo","contrasena","nombres","apellidos","correo","totp_secret","estado_activo","id_rol","grupo_trabajo_id_grupo")
  VALUES ('UFAIL01','x','F','F','f@f.com','X',true,'ROL_NOEXISTE','G-AZUL');
EXCEPTION WHEN foreign_key_violation THEN
  RAISE NOTICE '[OK] Rechazo FK: Usuario.id_rol'; END $$;

-- [FK] Prestamo.id_elemento -> Elemento inexistente
DO $$ BEGIN
  INSERT INTO "Prestamo" ("id_prestamo","fecha_prestamo","devolucion_esperada","devolucion_real","id_usuario_solicitante","id_elemento","id_estado_prestamo")
  VALUES ('PFAIL5',NOW(),NOW()+INTERVAL '5 days',NULL,'U001','E_NOEXISTE','EP01');
EXCEPTION WHEN foreign_key_violation THEN
  RAISE NOTICE '[OK] Rechazo FK: Prestamo.id_elemento'; END $$;

-- [FK] Visita.id_usuario_anfitrion -> Usuario inexistente
DO $$ BEGIN
  INSERT INTO "Visita" ("id_invitacion","fecha_creacion","fecha_hora_ingreso","fecha_hora_salida","estado","id_usuario_anfitrion","id_externo","id_espacio")
  VALUES ('VFAIL1',NOW(),NOW(),NULL,'X','USR_NOEXISTE','X001','ESP01');
EXCEPTION WHEN foreign_key_violation THEN
  RAISE NOTICE '[OK] Rechazo FK: Visita.id_usuario_anfitrion'; END $$;

-- [FK] ReservaEspacio.id_espacio -> Espacio inexistente
DO $$ BEGIN
  INSERT INTO "ReservaEspacio" ("id_reserva","fecha_hora_inicio","fecha_hora_fin","id_usuario","id_espacio","id_estado_reserva")
  VALUES ('RFAIL1',NOW(),NOW(),'U001','ESP_NOEXISTE','ER01');
EXCEPTION WHEN foreign_key_violation THEN
  RAISE NOTICE '[OK] Rechazo FK: ReservaEspacio.id_espacio'; END $$;

-- [FK] Membresia_Grupo.codigo_usuario -> Usuario inexistente
DO $$ BEGIN
  INSERT INTO "Membresia_Grupo" ("id_codgrupo","codigo_usuario","estado","periodo")
  VALUES ('G-AZUL','USR_NOEXISTE','activo','2025-1');
EXCEPTION WHEN foreign_key_violation THEN
  RAISE NOTICE '[OK] Rechazo FK: Membresia_Grupo.codigo_usuario'; END $$;

-- [FK] DireccionComplementaria.id_tipo_complemento -> TipoComplementoLinea2 inexistente
DO $$ BEGIN
  INSERT INTO "DireccionComplementaria" ("id_complemento","id_direccion","orden","id_tipo_complemento","texto")
  VALUES ('DCFAIL','D001',1,'TCL_NOEXISTE','X');
EXCEPTION WHEN foreign_key_violation THEN
  RAISE NOTICE '[OK] Rechazo FK: DireccionComplementaria.id_tipo_complemento'; END $$;

-- =====================================================================
-- UPDATE CON CONTADOR ANTES Y DESPUÉS
-- =====================================================================

-- Conteo previo: 3 usuarios de Azul y Verde (U001, U002, U004)
SELECT COUNT(*) AS "filas_a_tocar" FROM "Usuario"
WHERE "grupo_trabajo_id_grupo" IN ('G-AZUL','G-VERDE');

-- UPDATE: invierte estado_activo a los usuarios de los grupos Azul y Verde
UPDATE "Usuario"
SET "estado_activo" = NOT "estado_activo"
WHERE "grupo_trabajo_id_grupo" IN ('G-AZUL','G-VERDE');

-- Verificación: deben coincidir los contadores
SELECT COUNT(*) AS "filas_tocadas" FROM "Usuario"
WHERE "grupo_trabajo_id_grupo" IN ('G-AZUL','G-VERDE');

-- =====================================================================
-- DELETE BLOQUEADO POR FK Y LUEGO DELETE EN ORDEN CORRECTO
-- =====================================================================

-- Intento de DELETE bloqueado por FK (M001 -> P003)
DO $$ BEGIN
  DELETE FROM "Prestamo" WHERE "id_prestamo" = 'P003';
EXCEPTION WHEN foreign_key_violation THEN
  RAISE NOTICE '[OK] DELETE bloqueado: Incidente M001 referencia Prestamo P003';
END $$;

-- Eliminación correcta: primero libera la referencia en el hijo
UPDATE "Incidente" SET "id_prestamo_relacionado" = NULL
WHERE "id_prestamo_relacionado" = 'P003';

-- Ahora sí se elimina el préstamo
DELETE FROM "Prestamo" WHERE "id_prestamo" = 'P003';

-- Verificación (debe dar 0)
SELECT COUNT(*) AS "p003_restantes" FROM "Prestamo" WHERE "id_prestamo" = 'P003';

-- =====================================================================
-- BEGIN / ROLLBACK: LA TABLA VUELVE A SU CONTEO ORIGINAL
-- =====================================================================

-- Conteo inicial de Usuario (debe dar 8 si no hubo DELETE previo)
SELECT COUNT(*) AS "conteo_inicial_usuario" FROM "Usuario";

BEGIN;

-- Inserta 3 usuarios temporales dentro de la transacción
INSERT INTO "Usuario" ("codigo","contrasena","nombres","apellidos","correo","totp_secret","estado_activo","id_rol","grupo_trabajo_id_grupo") VALUES
('UTMP1','t1','T1','T1','t1@t.com','S1',true,'R01','G-AZUL'),
('UTMP2','t2','T2','T2','t2@t.com','S2',true,'R01','G-AZUL'),
('UTMP3','t3','T3','T3','t3@t.com','S3',true,'R01','G-AZUL');

-- Conteo DENTRO de la transacción (debe dar 11)
SELECT COUNT(*) AS "conteo_dentro_tx" FROM "Usuario";

-- Se revierte todo
ROLLBACK;

-- Conteo DESPUÉS del ROLLBACK (debe volver a 8)
SELECT COUNT(*) AS "conteo_post_rollback" FROM "Usuario";

-- =====================================================================
-- VERIFICACIÓN FINAL (conteos por tabla)
-- =====================================================================

SELECT 'Usuario'               AS "tabla", COUNT(*) FROM "Usuario"
UNION ALL SELECT 'GrupoTrabajo',           COUNT(*) FROM "GrupoTrabajo"
UNION ALL SELECT 'Externo',                COUNT(*) FROM "Externo"
UNION ALL SELECT 'Espacio',                COUNT(*) FROM "Espacio"
UNION ALL SELECT 'TipoEspacio',            COUNT(*) FROM "TipoEspacio"
UNION ALL SELECT 'CategoriaObjeto',        COUNT(*) FROM "CategoriaObjeto"
UNION ALL SELECT 'Elemento',               COUNT(*) FROM "Elemento"
UNION ALL SELECT 'Rol',                    COUNT(*) FROM "Rol"
UNION ALL SELECT 'Modulo',                 COUNT(*) FROM "Modulo"
UNION ALL SELECT 'Operaciones',            COUNT(*) FROM "Operaciones"
UNION ALL SELECT 'TipoFalta',              COUNT(*) FROM "TipoFalta"
UNION ALL SELECT 'Incidente',              COUNT(*) FROM "Incidente"
UNION ALL SELECT 'Direccion',              COUNT(*) FROM "Direccion"
UNION ALL SELECT 'DireccionPrincipal',     COUNT(*) FROM "DireccionPrincipal"
UNION ALL SELECT 'DireccionComplementaria',COUNT(*) FROM "DireccionComplementaria"
UNION ALL SELECT 'TipoLinea1',             COUNT(*) FROM "TipoLinea1"
UNION ALL SELECT 'TipoComplementoLinea2',  COUNT(*) FROM "TipoComplementoLinea2"
UNION ALL SELECT 'Complemento',            COUNT(*) FROM "Complemento"
UNION ALL SELECT 'EstadoElemento',         COUNT(*) FROM "EstadoElemento"
UNION ALL SELECT 'EstadoReserva',          COUNT(*) FROM "EstadoReserva"
UNION ALL SELECT 'EstadoPrestamo',         COUNT(*) FROM "EstadoPrestamo"
UNION ALL SELECT 'EstadoMulta',            COUNT(*) FROM "EstadoMulta"
UNION ALL SELECT 'EstadoEspacio',          COUNT(*) FROM "EstadoEspacio"
UNION ALL SELECT 'Visita',                 COUNT(*) FROM "Visita"
UNION ALL SELECT 'ReservaEspacio',         COUNT(*) FROM "ReservaEspacio"
UNION ALL SELECT 'Prestamo',               COUNT(*) FROM "Prestamo"
UNION ALL SELECT 'Rol_Operaciones',        COUNT(*) FROM "Rol_Operaciones"
UNION ALL SELECT 'Membresia_Grupo',        COUNT(*) FROM "Membresia_Grupo"
UNION ALL SELECT 'HistorialEstadoObjeto',   COUNT(*) FROM "HistorialEstadoObjeto"
UNION ALL SELECT 'AccesoMiembro',          COUNT(*) FROM "AccesoMiembro"
UNION ALL SELECT 'HistoricoMembresia',     COUNT(*) FROM "HistoricoMembresia";

-- =====================================================================
-- PRUEBAS ADICIONALES: TABLAS NUEVAS
-- HistorialEstadoObjeto, AccesoMiembro, HistoricoMembresia
-- =====================================================================

-- [FK] HistorialEstadoObjeto.id_objeto -> Elemento inexistente
DO $$ BEGIN
  INSERT INTO "HistorialEstadoObjeto" 
  ("id_historial","id_objeto","fecha_cambio","estado_anterior","nuevo_estado","observaciones","id_usuario_reporta")
  VALUES ('HFAIL1','E_NOEXISTE',NOW(),'Disponible','Prestado','Test FK','U001');
  EXCEPTION WHEN foreign_key_violation THEN
    RAISE NOTICE '[OK] Rechazo FK: HistorialEstadoObjeto.id_objeto'; 
END $$;

-- [FK] HistorialEstadoObjeto.id_usuario_reporta -> Usuario inexistente
DO $$ BEGIN
  INSERT INTO "HistorialEstadoObjeto" 
  ("id_historial","id_objeto","fecha_cambio","estado_anterior","nuevo_estado","observaciones","id_usuario_reporta")
  VALUES ('HFAIL2','E001',NOW(),'Disponible','Prestado','Test FK','U_NOEXISTE');
  EXCEPTION WHEN foreign_key_violation THEN
    RAISE NOTICE '[OK] Rechazo FK: HistorialEstadoObjeto.id_usuario_reporta'; 
END $$;

-- [FK] AccesoMiembro.codigo_usuario -> Usuario inexistente
DO $$ BEGIN
  INSERT INTO "AccesoMiembro" 
  ("id_acceso","codigo_usuario","fecha_hora_ingreso","fecha_hora_salida","estado")
  VALUES ('AFA1','U_NOEXISTE',NOW(),NULL,'Abierto');
  EXCEPTION WHEN foreign_key_violation THEN
    RAISE NOTICE '[OK] Rechazo FK: AccesoMiembro.codigo_usuario'; 
END $$;

-- [CHECK] HistoricoMembresia.estado solo acepta 'activo' o 'inactivo'
DO $$ BEGIN
  INSERT INTO "HistoricoMembresia" 
  ("id_historico","codigo_usuario","id_grupo","id_rol","fecha_ingreso","fecha_fin","estado")
  VALUES ('HMF1','U001','G-AZUL','R02',NOW(),NOW()+INTERVAL '30 days','suspendido');
  EXCEPTION WHEN check_violation THEN
    RAISE NOTICE '[OK] Rechazo CHECK: HistoricoMembresia.estado IN (activo, inactivo)'; 
END $$;

-- [FK] HistoricoMembresia.codigo_usuario -> Usuario inexistente
DO $$ BEGIN
  INSERT INTO "HistoricoMembresia" 
  ("id_historico","codigo_usuario","id_grupo","id_rol","fecha_ingreso","estado")
  VALUES ('HMF2','U_NOEXISTE','G-AZUL','R02',NOW(),'activo');
  EXCEPTION WHEN foreign_key_violation THEN
    RAISE NOTICE '[OK] Rechazo FK: HistoricoMembresia.codigo_usuario'; 
END $$;

-- =====================================================================
-- PRUEBA DE FLUJO: AccesoMiembro (ingreso y salida)
-- =====================================================================

-- INSERT de acceso válido
INSERT INTO "AccesoMiembro" 
("id_acceso","codigo_usuario","fecha_hora_ingreso","fecha_hora_salida","estado")
VALUES ('AM001','U001',NOW(),NULL,'Abierto');
SELECT 'INSERT AccesoMiembro: acceso abierto creado';

-- UPDATE de salida (cierre de acceso)
UPDATE "AccesoMiembro" 
SET "fecha_hora_salida" = NOW() + INTERVAL '2 hours',
    "estado" = 'Cerrado'
WHERE "id_acceso" = 'AM001' AND "estado" = 'Abierto';
SELECT 'UPDATE AccesoMiembro: salida registrada correctamente';

-- Verificación del acceso cerrado
SELECT "id_acceso","estado","fecha_hora_ingreso","fecha_hora_salida" 
FROM "AccesoMiembro" WHERE "id_acceso" = 'AM001';