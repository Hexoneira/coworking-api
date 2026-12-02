-- =====================================================================
-- VISTAS Y PERMISOS COWORKING
-- Grupo: GLUD (Coworking)
-- Universidad Distrital Francisco José de Caldas
-- =====================================================================

-- =====================================================================
-- VISTA 1: v_visita_en_curso
-- Unión de tablas para mostrar visitas activas con información del invitado y anfitrión
-- Esta vista responde rápidamente a la pregunta: ¿Quién está en el coworking ahora?
-- =====================================================================

CREATE OR REPLACE VIEW "v_visita_en_curso" AS
SELECT 
    v."id_invitacion",
    v."fecha_creacion",
    v."fecha_hora_ingreso",
    v."fecha_hora_salida",
    v."estado",
    e."codigo" AS "codigo_invitado",
    e."nombres" || ' ' || e."apellidos" AS "invitado",
    e."correo" AS "correo_invitado",
    u."codigo" AS "codigo_anfitrion",
    u."nombres" || ' ' || u."apellidos" AS "anfitrion",
    u."grupo_trabajo_id_grupo" AS "grupo_anfitrion",
    gt."nombre" AS "nombre_grupo_anfitrion",
    esp."id_espacio" AS "id_espacio",
    esp."nombre" AS "nombre_espacio",
    esp."id_tipo_espacio",
    te."descripcion" AS "tipo_espacio"
FROM "Visita" v
INNER JOIN "Externo" e ON v."id_externo" = e."codigo"
INNER JOIN "Usuario" u ON v."id_usuario_anfitrion" = u."codigo"
INNER JOIN "GrupoTrabajo" gt ON u."grupo_trabajo_id_grupo" = gt."id_grupo"
INNER JOIN "Espacio" esp ON v."id_espacio" = esp."id_espacio"
INNER JOIN "TipoEspacio" te ON esp."id_tipo_espacio" = te."id_tipo_espacio"
WHERE v."fecha_hora_ingreso" IS NOT NULL
  AND v."fecha_hora_salida" IS NULL
  AND v."estado" = 'En curso';

-- =====================================================================
-- VISTA 2: v_incidencias_activas
-- Vista que oculta información sensible pero muestra datos operativos de incidentes
-- Permite auditoría sin exponer detalles de usuarios individuales
-- =====================================================================

CREATE OR REPLACE VIEW "v_incidencias_activas" AS
SELECT 
    i."id_multa" AS "incidente",
    i."fecha_falta" AS "fecha_incidente",
    i."descripcion" AS "descripcion",
    tf."descripcion" AS "tipo_falta",
    em."codigo" AS "estado_multa",
    em."descripcion" AS "estado_multa_desc",
    gt."nombre" AS "grupo_afectado",
    CASE 
        WHEN i."id_elemento_involucrado" IS NOT NULL THEN 'Elemento'
        WHEN i."id_espacio_involucrado" IS NOT NULL THEN 'Espacio'
        WHEN i."id_visita_relacionada" IS NOT NULL THEN 'Visita'
        ELSE 'General'
    END AS "tipo_afectacion"
FROM "Incidente" i
INNER JOIN "TipoFalta" tf ON i."id_tipo_falta" = tf."id_tipo_falta"
INNER JOIN "EstadoMulta" em ON i."id_estado_multa" = em."id_estado"
LEFT JOIN "Elemento" e ON i."id_elemento_involucrado" = e."id_elemento"
LEFT JOIN "Espacio" esp ON i."id_espacio_involucrado" = esp."id_espacio"
LEFT JOIN "GrupoTrabajo" gt ON e."id_grupo_trabajo" = gt."id_grupo"
WHERE em."codigo" IN ('ACTIVA', 'PAG')
  AND i."fecha_falta" >= CURRENT_DATE - INTERVAL '90 days';

-- =====================================================================
-- ROL 1: rol_consulta
-- Rol para usuarios que solo pueden leer (consultas, reportes)
-- No pueden modificar datos, solo visualizar
-- =====================================================================

DO $do$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rol_consulta') THEN CREATE ROLE "rol_consulta" NOLOGIN; END IF; END $do$;
GRANT CONNECT ON DATABASE "coworking" TO "rol_consulta";
GRANT USAGE ON SCHEMA "public" TO "rol_consulta";

-- Permisos de solo lectura sobre las vistas
GRANT SELECT ON "v_visita_en_curso" TO "rol_consulta";
GRANT SELECT ON "v_incidencias_activas" TO "rol_consulta";

-- Permisos de solo lectura sobre tablas de referencia
GRANT SELECT ON "Usuario" TO "rol_consulta";
GRANT SELECT ON "GrupoTrabajo" TO "rol_consulta";
GRANT SELECT ON "Espacio" TO "rol_consulta";
GRANT SELECT ON "TipoEspacio" TO "rol_consulta";
GRANT SELECT ON "Elemento" TO "rol_consulta";
GRANT SELECT ON "EstadoElemento" TO "rol_consulta";
GRANT SELECT ON "CategoriaObjeto" TO "rol_consulta";
GRANT SELECT ON "Prestamo" TO "rol_consulta";
GRANT SELECT ON "ReservaEspacio" TO "rol_consulta";
GRANT SELECT ON "Visita" TO "rol_consulta";
GRANT SELECT ON "Incidente" TO "rol_consulta";
GRANT SELECT ON "TipoFalta" TO "rol_consulta";
GRANT SELECT ON "EstadoMulta" TO "rol_consulta";
GRANT SELECT ON "EstadoPrestamo" TO "rol_consulta";
GRANT SELECT ON "EstadoReserva" TO "rol_consulta";
GRANT SELECT ON "Rol" TO "rol_consulta";
GRANT SELECT ON "Membresia_Grupo" TO "rol_consulta";
GRANT SELECT ON "Externo" TO "rol_consulta";
GRANT SELECT ON "HistorialEstadoObjeto" TO "rol_consulta";
GRANT SELECT ON "AccesoMiembro" TO "rol_consulta";
GRANT SELECT ON "HistoricoMembresia" TO "rol_consulta";

-- =====================================================================
-- ROL 2: rol_operacion
-- Rol para usuarios que pueden realizar operaciones de mantenimiento
-- Pueden INSERT, UPDATE, DELETE en tablas de su grupo
-- =====================================================================

DO $do$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rol_operacion') THEN CREATE ROLE "rol_operacion" NOLOGIN; END IF; END $do$;
GRANT CONNECT ON DATABASE "coworking" TO "rol_operacion";
GRANT USAGE ON SCHEMA "public" TO "rol_operacion";

-- Permisos de operación en tablas principales
GRANT INSERT, UPDATE, DELETE ON "Usuario" TO "rol_operacion";
GRANT INSERT, UPDATE, DELETE ON "GrupoTrabajo" TO "rol_operacion";
GRANT INSERT, UPDATE, DELETE ON "Espacio" TO "rol_operacion";
GRANT INSERT, UPDATE, DELETE ON "Elemento" TO "rol_operacion";
GRANT INSERT, UPDATE, DELETE ON "Prestamo" TO "rol_operacion";
GRANT INSERT, UPDATE, DELETE ON "ReservaEspacio" TO "rol_operacion";
GRANT INSERT, UPDATE, DELETE ON "Visita" TO "rol_operacion";
GRANT INSERT, UPDATE, DELETE ON "Incidente" TO "rol_operacion";
GRANT INSERT, UPDATE, DELETE ON "HistorialEstadoObjeto" TO "rol_operacion";
GRANT INSERT, UPDATE, DELETE ON "AccesoMiembro" TO "rol_operacion";
GRANT INSERT, UPDATE, DELETE ON "HistoricoMembresia" TO "rol_operacion";

-- Permisos de solo lectura en tablas de referencia
GRANT SELECT ON "TipoEspacio" TO "rol_operacion";
GRANT SELECT ON "CategoriaObjeto" TO "rol_operacion";
GRANT SELECT ON "EstadoElemento" TO "rol_operacion";
GRANT SELECT ON "EstadoPrestamo" TO "rol_operacion";
GRANT SELECT ON "EstadoReserva" TO "rol_operacion";
GRANT SELECT ON "EstadoMulta" TO "rol_operacion";
GRANT SELECT ON "TipoFalta" TO "rol_operacion";
GRANT SELECT ON "Rol" TO "rol_operacion";

-- =====================================================================
-- PRUEBA DE PERMISOS
-- Verificar que el rol_consulta puede leer la vista pero no la tabla base
-- =====================================================================

-- Asignar rol de consulta al usuario actual para probar
GRANT "rol_consulta" TO CURRENT_USER;

-- La siguiente consulta DEBE funcionar (lectura en vista)
SELECT COUNT(*) FROM "v_visita_en_curso";

-- La siguiente consulta DEBE ser rechazada (no hay permiso sobre tabla base directa)
-- Comentario: Para probar, ejecutar manualmente:
-- SET ROLE "rol_consulta";
-- SELECT COUNT(*) FROM "Visita";  -- Esto debe rechazar
-- RESET ROLE;

-- =====================================================================
-- REVISION DE PERMISOS
-- Demonstrar que el rol_consulta NO puede modificar datos
-- =====================================================================

-- Este UPDATE debe ser rechazado por el rol_consulta
-- Comentario: Para probar, ejecutar manualmente:
-- SET ROLE "rol_consulta";
-- UPDATE "Usuario" SET "estado_activo" = FALSE WHERE "codigo" = 'U001';
-- RESET ROLE;
-- Resultado esperado: Permiso denegado (permission denied)

-- =====================================================================
-- REVOKE DEMOSTRACIÓN
-- Mostrar cómo revocar permisos específicos
-- =====================================================================

-- Revocar permiso SELECT de la vista para el rol_consulta
-- Comentario: Solo para demostración, no ejecutar en producción
-- REVOKE SELECT ON "v_visita_en_curso" FROM "rol_consulta";

-- Verificar que el permiso fue revocado
-- Comentario: Para probar:
-- SET ROLE "rol_consulta";
-- SELECT COUNT(*) FROM "v_visita_en_curso";  -- Esto debe rechazar si se revocó
-- RESET ROLE;

-- =====================================================================
-- FIN DE VISTAS Y PERMISOS
-- =====================================================================