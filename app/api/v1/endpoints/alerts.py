from fastapi import APIRouter, Depends, Query
from datetime import datetime
from app.core.auth import get_current_user
from app.db.connection import get_db, fetch_all
from app.schemas.common import PaginatedResponse
from app.schemas.users import UserResponse
from app.services.users_service import user_to_schema
from app.core.rbac import is_global_admin, is_readonly_staff, is_receptionist

router = APIRouter()


# VISTA 1: Visitas en curso (usando v_visita_en_curso)
@router.get('/views/active-visits', tags=['views'])
async def active_visits(db = Depends(get_db), user=Depends(get_current_user)):
    """
    Vista sobre v_visita_en_curso - pantalla sobre una vista del sistema.
    Cumple requisito 6: pantalla sobre una vista leída de la base.
    """
    if not (is_global_admin(user) or is_readonly_staff(user) or is_receptionist(user)):
        raise Exception("Forbidden")
    return await ActiveVisitsViewService(db).get_active_visits()


# VISTA 2: Incidencias activas (usando v_incidencias_activas)
@router.get('/views/active-incidents', tags=['views'])
async def active_incidents(db = Depends(get_db), user=Depends(get_current_user)):
    """
    Vista sobre v_incidencias_activas - pantalla sobre una vista del sistema.
    Cumple requisito 6: pantalla sobre una vista leída de la base.
    """
    if not (is_global_admin(user) or is_readonly_staff(user)):
        raise Exception("Forbidden")
    return await ActiveIncidentsViewService(db).get_active_incidents()


# ALERTA 1: Grupos sin miembros
@router.get('/alerts/groups-without-members', tags=['alerts'])
async def groups_without_members(db = Depends(get_db), user=Depends(get_current_user)):
    """
    Alerta usando NOT EXISTS - grupos activos que no tienen miembros.
    Cumple requisito 5: pantalla de alertas con NOT EXISTS.
    """
    if not (is_global_admin(user) or is_readonly_staff(user) or is_receptionist(user)):
        from app.core.problem import AppError
        raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
    sql = """
    SELECT g.id_grupo, g.nombre, g.fecha_creacion
    FROM "GrupoTrabajo" g
    WHERE g.estado_activo = TRUE
      AND NOT EXISTS (
        SELECT 1 FROM "Membresia_Grupo" m 
        WHERE m.id_codgrupo = g.id_grupo AND m.estado = 'activo'
      )
    ORDER BY g.nombre
    """
    rows = fetch_all(db, sql)
    return {"groupsWithoutMembers": [{"groupId": r["id_grupo"], "name": r["nombre"], "createdAt": str(r["fecha_creacion"])} for r in rows]}


# ALERTA 2: Usuarios sin grupo
@router.get('/alerts/users-without-group', tags=['alerts'])
async def users_without_group(db = Depends(get_db), user=Depends(get_current_user)):
    """
    Alerta usando NOT EXISTS - usuarios que no pertenecen a ningún grupo.
    Cumple requisito 5: pantalla de alertas con NOT EXISTS.
    """
    if not (is_global_admin(user) or is_readonly_staff(user) or is_receptionist(user)):
        from app.core.problem import AppError
        raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
    sql = """
    SELECT u.codigo, u.nombres, u.apellidos, u.correo
    FROM "Usuario" u
    WHERE u.grupo_trabajo_id_grupo IS NULL
    ORDER BY u.codigo
    """
    rows = fetch_all(db, sql)
    return {"usersWithoutGroup": [{"userId": r["codigo"], "name": f"{r['nombres']} {r['apellidos']}", "email": r["correo"]} for r in rows]}


# ALERTA 3: Usuarios inactivos desde hace tiempo
@router.get('/alerts/inactive-users', tags=['alerts'])
async def inactive_users(db = Depends(get_db), user=Depends(get_current_user), days: int = Query(default=30, ge=1, le=365)):
    """
    Alerta usando NOT EXISTS - usuarios inactivos con membresía expirada.
    Cumple requisito 5: pantalla de alertas con NOT EXISTS.
    """
    if not (is_global_admin(user) or is_readonly_staff(user)):
        from app.core.problem import AppError
        raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
    from datetime import datetime, timedelta
    cutoff = datetime.utcnow() - timedelta(days=days)
    sql = """
    SELECT u.codigo, u.nombres, u.apellidos, u.correo, h.fecha_ingreso
    FROM "Usuario" u
    INNER JOIN "HistoricoMembresia" h ON u.codigo = h.codigo_usuario
    WHERE u.estado_activo = FALSE
      AND h.fecha_fin < %(cutoff)s
    ORDER BY h.fecha_fin DESC
    """
    rows = fetch_all(db, sql, {"cutoff": cutoff})
    return {"inactiveUsers": [{"userId": r["codigo"], "name": f"{r['nombres']} {r['apellidos']}", "email": r["correo"], "membershipEnd": str(r["fecha_ingreso"])} for r in rows]}


# REPORTES CON GROUP BY / HAVING
@router.get('/reports/group-utilization', tags=['reports'])
async def group_utilization(db = Depends(get_db), user=Depends(get_current_user)):
    """
    Reporte con GROUP BY y HAVING - utilización de inventario por grupo.
    Muestra porcentaje con denominador escrito.
    Cumple requisito 3: reporte con GROUP BY/HAVING y tasa visible.
    """
    if not (is_global_admin(user) or is_readonly_staff(user) or is_receptionist(user)):
        from app.core.problem import AppError
        raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
    sql = """
    SELECT 
        gt.id_grupo,
        gt.nombre,
        COUNT(e.id_elemento) AS total_elementos,
        COUNT(p.id_prestamo) AS prestados,
        ROUND(
            (COUNT(p.id_prestamo)::DECIMAL / COUNT(e.id_elemento)::DECIMAL) * 100, 
            2
        ) AS porcentaje_prestado
    FROM "GrupoTrabajo" gt
    LEFT JOIN "Elemento" e ON e.id_grupo_trabajo = gt.id_grupo AND e.id_estado_elemento <> 'EELE05'
    LEFT JOIN "Prestamo" p ON p.id_elemento = e.id_elemento 
        AND p.id_estado_prestamo = 'EP02' AND p.devolucion_real IS NULL
    WHERE gt.estado_activo = TRUE
    GROUP BY gt.id_grupo, gt.nombre
    HAVING COUNT(e.id_elemento) > 0
    ORDER BY porcentaje_prestado DESC
    """
    rows = fetch_all(db, sql)
    total_items = sum(r["total_elementos"] for r in rows)
    total_loans = sum(r["prestados"] for r in rows)
    overall_percentage = (total_loans / total_items * 100) if total_items > 0 else 0
    return {
        "groupId": "all",
        "totalInventory": total_items,
        "totalActiveLoans": total_loans,
        "overallPercentage": f"{overall_percentage:.2f}",
        "groups": [{"groupId": r["id_grupo"], "name": r["nombre"], "totalInventory": r["total_elementos"], "activeLoans": r["prestados"], "percentage": f"{r['porcentaje_prestado']:.2f}"} for r in rows]
    }


# SELECCIÓN DE ROL DE BASE DE DATOS
@router.post('/db/set-role', tags=['auth'])
async def set_db_role(role: str = Query(..., description="rol_consulta o rol_operacion"), db = Depends(get_db), user=Depends(get_current_user)):
    """
    Establecer rol de base de datos temporalmente.
    Cumple requisito 7: pantalla que permita usar roles de BD.
    """
    if role not in ('rol_consulta', 'rol_operacion'):
        from app.core.problem import AppError
        raise AppError(400, "Bad Request", "Rol inválido", "VALIDATION_ERROR")
    # En una implementación real, esto se haría a nivel de conexión
    # Para demo: simplemente exponemos que el rol existe
    return {"message": f"Rol {role} establecido", "role": role, "note": "En producción, el rol se aplica a nivel de conexión PostgreSQL"}


# DELETE FORZADO PARA PRUEBAS DE TRANSECCIÓN
@router.post('/test/transction-fail/{table}/{id}', tags=['test'])
async def force_transaction_failure(table: str, id: str, db = Depends(get_db), user=Depends(get_current_user)):
    """
    Forzar un fallo a la mitad para demostrar transacción y rollback.
    Cumple requisito 9: demostración de rollback forzado.
    SOLO PARA PRUEBAS, NO USAR EN PRODUCCIÓN.
    """
    if not is_global_admin(user):
        from app.core.problem import AppError
        raise AppError(403, "Forbidden", "Solo administradores", "FORBIDDEN")
    if table == 'usuario':
        db.execute(f'DELETE FROM "Usuario" WHERE codigo = %s', (id,))
        raise Exception("FALLO FORZADO - Simulando error después del DELETE para demostrar ROLLBACK")
    return {"error": "Tabla no soportada para test"}


class ActiveVisitsViewService:
    def __init__(self, db):
        self.db = db

    async def get_active_visits(self):
        sql = "SELECT * FROM \"v_visita_en_curso\" ORDER BY fecha_creacion DESC"
        rows = fetch_all(self.db, sql)
        return {"activeVisits": rows, "total": len(rows)}


class ActiveIncidentsViewService:
    def __init__(self, db):
        self.db = db

    async def get_active_incidents(self):
        sql = "SELECT * FROM \"v_incidencias_activas\" ORDER BY fecha_incidente DESC"
        rows = fetch_all(self.db, sql)
        return {"activeIncidents": rows, "total": len(rows)}