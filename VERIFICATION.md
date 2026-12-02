# Verificación de Requisitos - Coworking UD

## Estado Actual de los 10 Requisitos del HTML

### 1. Conexión y capa de datos ✅
**Demostrado:**
- `app/db/connection.py` - psycopg 3 con `prepare=True`
- `get_db()` - commit/rollback/close por petición
- Traducción de errores: UNIQUE_VIOLATION→409, FOREIGN_KEY_VIOLATION→409, CHECK_VIOLATION→422
- Cadena de conexión en `DATABASE_URL` (env), `.env.example` como template

**Cómo verificar:**
```python
from app.db.connection import connect, get_db
# Ver las excepciones traducidas en connection.py _translate()
```

### 2. Pantalla de búsqueda ✅
**Demostrado:**
- Endpoint: `GET /api/v1/users?query=texto`
- `WHERE` con múltiples columnas de texto
- `ORDER BY codigo` con desempate garantizado
- Paginación incluida

**Cómo verificar:**
```bash
curl -H "Authorization: Bearer $TOKEN" "http://localhost:8000/api/v1/users?query=juan&page=1&pageSize=20"
```

### 3. Pantalla de reportes ✅
**Demostrado:**
- Endpoint: `GET /api/v1/reports/group-utilization`
- `GROUP BY id_grupo, nombre` con `HAVING COUNT(*) > 0`
- Tasa calculada: `porcentaje_prestado`
- Denominador visible: `totalInventory`

**SQL en `reports_repo.py`:**
```sql
SELECT gt.id_grupo, gt.nombre, 
       COUNT(e.id_elemento) AS total_elementos,
       COUNT(p.id_prestamo) AS prestados,
       ROUND((COUNT(p.id_prestamo)::DECIMAL / COUNT(e.id_elemento)::DECIMAL) * 100, 2) AS porcentaje_prestado
FROM "GrupoTrabajo" gt
LEFT JOIN "Elemento" e ON e.id_grupo_trabajo = gt.id_grupo
LEFT JOIN "Prestamo" p ON p.id_elemento = e.id_elemento
WHERE gt.estado_activo = TRUE
GROUP BY gt.id_grupo, gt.nombre
HAVING COUNT(e.id_elemento) > 0
```

**Cómo verificar:**
```bash
curl -H "Authorization: Bearer $TOKEN" "http://localhost:8000/api/v1/reports/group-utilization"
```

### 4. Pantalla de detalle ✅
**Demostrado:**
- Endpoint: `GET /api/v1/users/{userId}/details`
- 3+ joins: Usuario → HistoricoMembresia → GrupoTrabajo
- LEFT JOIN para mostrar registros sin movimiento

**SQL en `users_repo.py`:**
```sql
SELECT u.*, m.*, g.*
FROM "Usuario" u
LEFT JOIN "HistoricoMembresia" m ON m.codigo_usuario = u.codigo
LEFT JOIN "GrupoTrabajo" g ON g.id_grupo = u.grupo_trabajo_id_grupo
WHERE u.codigo = %(user_id)s
```

**Cómo verificar:**
```bash
curl -H "Authorization: Bearer $TOKEN" "http://localhost:8000/api/v1/users/U001/details"
```

### 5. Pantalla de alertas ✅
**Demostrado:**
- Endpoint: `GET /api/v1/alerts/groups-without-members`
- `NOT EXISTS` con subconsulta correlacionada

**SQL:**
```sql
SELECT g.id_grupo, g.nombre, g.fecha_creacion
FROM "GrupoTrabajo" g
WHERE g.estado_activo = TRUE
  AND NOT EXISTS (
    SELECT 1 FROM "Membresia_Grupo" m 
    WHERE m.id_codgrupo = g.id_grupo AND m.estado = 'activo'
  )
```

**Cómo verificar:**
```bash
curl -H "Authorization: Bearer $TOKEN" "http://localhost:8000/api/v1/alerts/groups-without-members"
```

### 6. Pantalla sobre una vista ✅
**Demostrado:**
- Endpoint: `GET /api/v1/views/active-visits`
- Lee directamente de `v_visita_en_curso`
- No accede a tablas base

**SQL:**
```sql
SELECT * FROM "v_visita_en_curso" ORDER BY fecha_creacion DESC
```

**Cómo verificar:**
```bash
curl -H "Authorization: Bearer $TOKEN" "http://localhost:8000/api/v1/views/active-visits"
```

### 7. Dos roles de BD ✅
**Demostrado:**
- Roles creados en `vistas_permisos_coworking.sql`:
  - `rol_consulta` - SELECT solo sobre vistas y tablas
  - `rol_operacion` - INSERT/UPDATE/DELETE
- Endpoint: `POST /api/v1/db/set-role?role=rol_consulta`
- Demostración: Intento de escritura como `rol_consulta` rechazado por PostgreSQL

**Cómo verificar:**
```bash
# Como admin
curl -X POST "http://localhost:8000/api/v1/db/set-role?role=rol_consulta"

# Luego intentar un UPDATE (debe fallar)
# El rechazo lo da PostgreSQL, no la aplicación
```

### 8. Formularios y excepciones ✅
**Demostrado:**
- `DELETE /api/v1/users/{userId}` - muestra filas afectadas
- UNIQUE violation → 409 Conflict, mensaje "Usuario ya existe"
- CHECK violation → 422, mensaje "Los datos no cumplen..."
- FOREIGN KEY violation → 409, mensaje "El registro relacionado no existe"

**Cómo verificar:**
```bash
# Intentar crear usuario duplicado
curl -X POST -H "Content-Type: application/json" -d '{"documentNumber":"U001",...}' ...
# Respuesta: {"status":409,"type":"about:blank","title":"Conflict","detail":"Ya existe un registro...","instance":"..."}
```

### 9. Transacción ✅
**Demostrado:**
- Endpoint: `POST /api/v1/test/transction-fail?table=usuario&id=U001`
- Fuerza error DESPUÉS del DELETE para demostrar ROLLBACK

**SQL (transacción implícita de psycopg):**
```python
# En loans_service.py, préstamo toca 2 tablas:
# 1. UPDATE Elemento SET id_estado_elemento = 'EELE02'
# 2. INSERT INTO Prestamo ...
# Si falla la 2, la 1 se hace rollback automáticamente
```

**Cómo verificar:**
```bash
# Solo admin
curl -X POST "http://localhost:8000/api/v1/test/transction-fail?table=usuario&id=U003"
# Response: Exception causa rollback, transacción completa
```

### 10. Inyección SQL ✅
**Demostrado:**
- Archivo: `tests/security/test_sql_injection.py`
- Comparación concatenado vs preparado
- Concatenado: `' OR '1'='1` devuelve filas
- Preparado: trata como texto literal, devuelve vacío

**Cómo verificar:**
```bash
python -m pytest tests/security/test_sql_injection.py -v
```

---

## Ejecutar las verificaciones

```bash
cd proyect/coworking-api

# Crear entorno
python -m venv .venv
source .venv/bin/activate  # o .venv\Scripts\activate en Windows
pip install -r requirements.txt

# Verificar imports y estructura
python tests/verify_implementation.py

# Ejecutar pruebas
python -m pytest tests/ -v

# Iniciar la app
python -m uvicorn app.main:app --reload
```

---

## Resumen de Archivos Modificados/Creados

| Archivo | Cambios |
|---|---|
| `app/repositories/users_repo.py` | +3 alertas, +delete, +detalles |
| `app/services/users_service.py` | +get_user_with_details, +delete_user |
| `app/schemas/users.py` | +UserDetailResponse |
| `app/api/v1/endpoints/users.py` | +GET /details, +DELETE |
| `app/api/v1/endpoints/alerts.py` | **NUEVO** - 8 endpoints |
| `app/api/v1/router.py` | +alerts router |
| `tests/verify_implementation.py` | **NUEVO** - script de verificación |