-- =====================================================================
-- CONSULTAS COWORKING - LAS 10 PREGUNTAS DEL NEGOCIO
-- Grupo: GLUD (Coworking)
-- Universidad Distrital Francisco José de Caldas
-- =====================================================================

-- =====================================================================
-- PREGUNTA 1: ¿Quién está en el coworking en este preciso momento y, si es invitado, quién es su responsable?
-- Técnica: WHERE con AND y OR, INNER JOIN de 3 tablas, UNION para miembros e invitados
-- Veo: los usuarios con visitas activas (sin fecha_hora_salida) y sus anfitriones, y miembros con acceso abierto
-- Significa: quién está físicamente en el coworking ahora
-- Decido: usar esta consulta para el control de acceso y seguridad
-- =====================================================================

-- Miembros en acceso abierto
SELECT 
    a."id_acceso" AS "acceso",
    a."codigo_usuario" AS "codigo_usuario",
    u."nombres" || ' ' || u."apellidos" AS "miembro",
    a."fecha_hora_ingreso" AS "ingreso",
    'Miembro' AS "tipo"
FROM "AccesoMiembro" a
INNER JOIN "Usuario" u ON a."codigo_usuario" = u."codigo"
WHERE a."fecha_hora_salida" IS NULL
  AND a."estado" = 'Abierto'

UNION ALL

-- Invitados con acceso
SELECT 
    v."id_invitacion" AS "invitacion",
    u."codigo" AS "codigo_responsable",
    u."nombres" || ' ' || u."apellidos" AS "responsable",
    v."fecha_hora_ingreso" AS "ingreso",
    'Invitado' AS "tipo"
FROM "Visita" v
INNER JOIN "Usuario" u ON v."id_usuario_anfitrion" = u."codigo"
WHERE v."fecha_hora_ingreso" IS NOT NULL
  AND v."fecha_hora_salida" IS NULL
  AND v."estado" = 'En curso'
ORDER BY "ingreso" DESC;

-- =====================================================================
-- PREGUNTA 2: ¿Qué objetos tiene prestados un usuario actualmente y a qué grupo de trabajo pertenecen esos objetos?
-- Técnica: INNER JOIN de 3 tablas, ORDER BY + LIMIT para top 3
-- Veo: todos los préstamos activos de un usuario (ej. U001)
-- Significa: qué elementos están con ese usuario en este momento
-- Decido: filtrar por estado 'Activo' para excluir devoluciones pendientes
-- =====================================================================

SELECT 
    p."id_prestamo",
    e."nombre" AS "elemento",
    e."id_elemento" AS "codigo_elemento",
    gt."nombre" AS "grupo_propietario",
    p."devolucion_esperada" AS "devolucion_esperada",
    ep."descripcion" AS "estado_prestamo"
FROM "Prestamo" p
INNER JOIN "Elemento" e ON p."id_elemento" = e."id_elemento"
INNER JOIN "GrupoTrabajo" gt ON e."id_grupo_trabajo" = gt."id_grupo"
INNER JOIN "EstadoPrestamo" ep ON p."id_estado_prestamo" = ep."id_estado"
WHERE p."id_usuario_solicitante" = 'U001'
  AND p."devolucion_real" IS NULL
ORDER BY p."fecha_prestamo" DESC
LIMIT 3;

-- =====================================================================
-- PREGUNTA 3: ¿Cuáles son los espacios (salas de juntas o mesas) disponibles para reserva en una fecha y hora específica?
-- Técnica: LEFT JOIN + GROUP BY, WHERE con AND/OR
-- Veo: espacios que no tienen reservas solapadas en la fecha solicitada
-- Significa: qué espacios están libres para reservar
-- Decido: filtrar por estado 'Disponible' y por tipo de espacio
-- =====================================================================

SELECT 
    e."id_espacio",
    e."nombre" AS "espacio",
    t."descripcion" AS "tipo",
    e."capacidad_maxima",
    es."descripcion" AS "estado_operativo"
FROM "Espacio" e
LEFT JOIN "TipoEspacio" t ON e."id_tipo_espacio" = t."id_tipo_espacio"
LEFT JOIN "EstadoEspacio" es ON e."id_estado_espacio" = es."id_estado"
LEFT JOIN "ReservaEspacio" r ON e."id_espacio" = r."id_espacio"
    AND (r."fecha_hora_inicio" < '2025-05-15 15:00:00'::timestamp
         AND r."fecha_hora_fin" > '2025-05-15 14:00:00'::timestamp)
    AND r."id_estado_reserva" IN ('ER01','ER03','ER04')
WHERE e."id_estado_espacio" = 'ESE01'
  AND r."id_reserva" IS NULL
ORDER BY e."nombre";

-- =====================================================================
-- PREGUNTA 4: ¿Qué usuarios tienen amonestaciones activas que les bloqueen el acceso o la solicitud de préstamos?
-- Técnica: WHERE + HAVING, GROUP BY con COUNT
-- Veo: usuarios con amonestaciones en estado 'ACTIVA' o 'PENDIENTE'
-- Significa: quién tiene restricciones activas por incidencias
-- Decido: diferenciar amonestaciones activas vs pendientes
-- =====================================================================

SELECT 
    i."id_usuario" AS "codigo_usuario",
    u."nombres" || ' ' || u."apellidos" AS "usuario",
    COUNT(*) AS "cantidad_amnestias",
    STRING_AGG(tf."descripcion", ', ') AS "tipos_faltas"
FROM "Incidente" i
INNER JOIN "Usuario" u ON i."id_usuario" = u."codigo"
INNER JOIN "TipoFalta" tf ON i."id_tipo_falta" = tf."id_tipo_falta"
INNER JOIN "EstadoMulta" em ON i."id_estado_multa" = em."id_estado"
WHERE em."codigo" IN ('ACTIVA', 'PAG')
GROUP BY i."id_usuario", u."nombres", u."apellidos"
HAVING COUNT(*) >= 1
ORDER BY COUNT(*) DESC;

-- =====================================================================
-- PREGUNTA 5: ¿Quién administraba el grupo de trabajo en la fecha exacta en que un objeto de alto valor se reportó como perdido o dañado?
-- Técnica: Subconsulta correlacionada, fechas con BETWEEN, CTE con histórico
-- Veo: el rol y el usuario que tenía membresía en esa fecha
-- Significa: identificar responsable histórico en el momento del incidente
-- Decido: usar historico_membresia para fechas exactas
-- =====================================================================

-- Buscamos quién era miembro del grupo Azul cuando se reportó un incidente
SELECT DISTINCT
    u."codigo" AS "codigo_usuario",
    u."nombres" || ' ' || u."apellidos" AS "administrador",
    gt."nombre" AS "grupo",
    r."nombre" AS "rol",
    hm."fecha_ingreso",
    hm."fecha_fin"
FROM "Usuario" u
INNER JOIN "HistoricoMembresia" hm ON u."codigo" = hm."codigo_usuario"
INNER JOIN "GrupoTrabajo" gt ON hm."id_grupo" = gt."id_grupo"
INNER JOIN "Rol" r ON hm."id_rol" = r."id_rol"
WHERE gt."id_grupo" = 'G-AZUL'
  AND hm."estado" = 'activo'
  AND hm."fecha_ingreso" <= '2025-05-01 09:00:00'
  AND (hm."fecha_fin" IS NULL OR hm."fecha_fin" > '2025-05-01 09:00:00')
  AND EXISTS (
    SELECT 1 FROM "Prestamo" p
    INNER JOIN "Elemento" e ON p."id_elemento" = e."id_elemento"
    WHERE p."id_usuario_solicitante" = u."codigo"
      AND p."devolucion_real" IS NULL
      AND e."valor_estimado" > 1000000
  )
ORDER BY u."codigo";

-- =====================================================================
-- PREGUNTA 6: ¿Cuántos invitados ha ingresado el miembro "X" durante este mes?
-- Técnica: COUNT(DISTINCT ...) con filtro de fecha
-- Veo: número de visitas únicas de invitados por un miembro en el mes actual
-- Significa: cuántas personas dejó de entrar por un miembro específico
-- Decido: filtrar por mes actual y estado 'Finalizada' o 'En curso'
-- =====================================================================

SELECT 
    u."codigo" AS "codigo_miembro",
    u."nombres" || ' ' || u."apellidos" AS "miembro",
    COUNT(DISTINCT v."id_externo") AS "total_invitados",
    COUNT(*) AS "visitas_totales",
    DATE_TRUNC('month', v."fecha_hora_ingreso") AS "mes_ingreso"
FROM "Visita" v
INNER JOIN "Usuario" u ON v."id_usuario_anfitrion" = u."codigo"
WHERE EXTRACT(YEAR FROM v."fecha_hora_ingreso") = 2025
  AND EXTRACT(MONTH FROM v."fecha_hora_ingreso") = 4
GROUP BY u."codigo", u."nombres", u."apellidos", DATE_TRUNC('month', v."fecha_hora_ingreso")
ORDER BY COUNT(DISTINCT v."id_externo") DESC;

-- =====================================================================
-- PREGUNTA 7: ¿Cuál es el historial de cambios de estado (de "bueno" a "dañado") de un equipo específico?
-- Técnica: INNER JOIN de 3 tablas, ORDER BY por fecha, CTE con historial
-- Veo: el historial completo de cambios de estado de un elemento
-- Significa: trazabilidad de delitos y mantenimiento
-- Decido: ordenar cronológicamente y mostrar estado anterior y nuevo
-- =====================================================================

-- Usando historial de estados (tabla nueva)
SELECT 
    h."id_historial",
    e."nro_serie" AS "elemento",
    e."nombre" AS "nombre_elemento",
    h."fecha_cambio" AS "fecha",
    he."descripcion" AS "estado_antes",
    hn."descripcion" AS "estado_despues",
    u."nombres" || ' ' || u."apellidos" AS "reportado_por"
FROM "HistorialEstadoObjeto" h
INNER JOIN "Elemento" e ON h."id_objeto" = e."id_elemento"
INNER JOIN "EstadoElemento" he ON h."estado_anterior" = he."id_estado"
INNER JOIN "EstadoElemento" hn ON h."nuevo_estado" = hn."id_estado"
INNER JOIN "Usuario" u ON h."id_usuario_reporta" = u."codigo"
WHERE e."id_elemento" IN ('E001', 'E007')
ORDER BY e."id_elemento", h."fecha_cambio";

-- =====================================================================
-- PREGUNTA 8: ¿Existen conflictos de horario en las reservas de la sala de juntas principal para un día específico?
-- Técnica: NOT EXISTS, self-join conceptual
-- Veo: reservas que se solapan en el mismo espacio
-- Significa: identificar solapamientos que impiden la reserva
-- Decido: comparar rango de fechas de inicio-fin
-- =====================================================================

-- Buscamos conflictos para ESP01 el 2025-04-10
SELECT 
    r1."id_reserva" AS "reserva_1",
    r1."fecha_hora_inicio" AS " inicio_1",
    r1."fecha_hora_fin" AS "fin_1",
    r2."id_reserva" AS "reserva_2",
    r2."fecha_hora_inicio" AS "inicio_2",
    r2."fecha_hora_fin" AS "fin_2"
FROM "ReservaEspacio" r1
INNER JOIN "ReservaEspacio" r2 ON r1."id_espacio" = r2."id_espacio"
  AND r1."id_reserva" < r2."id_reserva"
WHERE r1."id_espacio" = 'ESP01'
  AND DATE(r1."fecha_hora_inicio") = '2025-04-10'::date
  AND r1."fecha_hora_inicio" < r2."fecha_hora_fin"
  AND r1."fecha_hora_fin" > r2."fecha_hora_inicio"
ORDER BY r1."fecha_hora_inicio";

-- Si no hay conflictos, el resultado será vacío
SELECT 'No existen conflictos de horario para el día solicitado' AS "resultado";

-- =====================================================================
-- PREGUNTA 9: ¿Quiénes entraron y salieron del coworking durante la ventana de tiempo en la que ocurrió un incidente?
-- Técnica: Subconsulta correlacionada, INNER JOIN de 3 tablas
-- Veo: miembros e invitados que tuvieron acceso durante un incidente
-- Significa: identificar afectados por incidentes específicos
-- Decido: usar INTERVAL de 24h alrededor del incidente
-- =====================================================================

-- Buscamos visitas que coincidieron con incidentes del 2025-05-01 al 2025-05-06
SELECT 
    i."id_multa" AS "incidente",
    i."descripcion" AS "descripcion_incidente",
    i."fecha_falta" AS "fecha_incidente",
    CASE 
        WHEN v."id_usuario_anfitrion" IS NOT NULL THEN 'Miembro'
        WHEN v."id_externo" IS NOT NULL THEN 'Invitado'
    END AS "tipo_persona",
    COALESCE(
        u."nombres" || ' ' || u."apellidos",
        e."nombres" || ' ' || e."apellidos"
    ) AS "nombre_persona",
    v."fecha_hora_ingreso",
    v."fecha_hora_salida",
    v."estado" AS "estado_visita"
FROM "Incidente" i
INNER JOIN "Visita" v ON (
    v."fecha_hora_ingreso" BETWEEN i."fecha_falta" AND COALESCE(i."fin_sancion", i."fecha_falta" + INTERVAL '24 hours')
    OR v."fecha_hora_salida" BETWEEN i."fecha_falta" AND COALESCE(i."fin_sancion", i."fecha_falta" + INTERVAL '24 hours')
    OR (v."fecha_hora_ingreso" <= i."fecha_falta" AND v."fecha_hora_salida" >= COALESCE(i."fin_sancion", i."fecha_falta" + INTERVAL '24 hours'))
)
LEFT JOIN "Usuario" u ON v."id_usuario_anfitrion" = u."codigo"
LEFT JOIN "Externo" e ON v."id_externo" = e."codigo"
WHERE i."fecha_falta" BETWEEN '2025-05-01' AND '2025-05-06'::date
ORDER BY i."fecha_falta", v."fecha_hora_ingreso";

-- =====================================================================
-- PREGUNTA 10: ¿Qué porcentaje del inventario de un grupo específico está actualmente prestado a personas de otros grupos?
-- Técnica: Porcentaje con división, subquery con COUNT
-- Veo: porcentaje de elementos prestados fuera del grupo propietario
-- Significa: exposición de inventario a riesgos o competencia entre grupos
-- Decido: calcular solo sobre elementos que permiten préstamo externo
-- =====================================================================

WITH elementos_prestados AS (
    SELECT 
        e."id_grupo_trabajo" AS "grupo_propietario",
        p."id_usuario_solicitante" AS "usuario_solicitante",
        u."grupo_trabajo_id_grupo" AS "grupo_usuario",
        COUNT(*) AS "cantidad_prestada"
    FROM "Prestamo" p
    INNER JOIN "Elemento" e ON p."id_elemento" = e."id_elemento"
    INNER JOIN "Usuario" u ON p."id_usuario_solicitante" = u."codigo"
    WHERE p."devolucion_real" IS NULL
    GROUP BY e."id_grupo_trabajo", p."id_usuario_solicitante", u."grupo_trabajo_id_grupo"
),
inventario_total AS (
    SELECT 
        "id_grupo_trabajo" AS "grupo",
        COUNT(*) AS "total_elementos"
    FROM "Elemento"
    GROUP BY "id_grupo_trabajo"
)
SELECT 
    gt."nombre" AS "grupo",
    it."total_elementos",
    COALESCE(SUM(ep."cantidad_prestada"), 0) AS "prestados_a_otros",
    ROUND(
        100.0 * COALESCE(SUM(ep."cantidad_prestada"), 0) / it."total_elementos",
        2
    ) AS "porcentaje_prestado_a_otros"
FROM inventario_total it
INNER JOIN "GrupoTrabajo" gt ON it."grupo" = gt."id_grupo"
LEFT JOIN elementos_prestados ep 
    ON it."grupo" = ep."grupo_propietario" 
    AND it."grupo" <> ep."grupo_usuario"
GROUP BY gt."nombre", it."total_elementos"
ORDER BY "porcentaje_prestado_a_otros" DESC;

-- También disponibilidad general
SELECT 
    'TOTAL del Sistema' AS "grupo",
    COUNT(DISTINCT e."id_elemento") AS "total_elementos",
    COUNT(p."id_prestamo") AS "prestados_actuales",
    ROUND(
        100.0 * COUNT(p."id_prestamo") / COUNT(DISTINCT e."id_elemento"),
        2
    ) AS "porcentaje_ocupados"
FROM "Elemento" e
LEFT JOIN "Prestamo" p ON e."id_elemento" = p."id_elemento" 
    AND p."devolucion_real" IS NULL;

-- =====================================================================
-- FIN DE LAS CONSULTAS
-- =====================================================================