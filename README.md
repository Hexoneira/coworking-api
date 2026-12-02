# Backend Coworking-UD — FastAPI + PostgreSQL (sin ORM)

API REST del contrato v1 (`../coworking-docs/openapi/openapi.yaml`, base `/api/v1`).

**Regla del curso:** el navegador nunca toca la base. Esta API se conecta a PostgreSQL
con el controlador **psycopg 3** y **SQL escrito a mano** — no hay ORM ni generadores de SQL.
Todo el SQL vive en la capa de datos (`app/db/connection.py` + `app/repositories/*.py`),
separada de los servicios y la interfaz. Las sentencias con datos del usuario usan
parámetros (`%(nombre)s`) con sentencias preparadas (`prepare=True`); nunca concatenación.
La cadena de conexión y la contraseña van solo en `DATABASE_URL` (variable de entorno o
`.env`, que está en `.gitignore`); `.env.example` trae un ejemplo sin datos reales.

## Estructura

- `app/main.py`: aplicación FastAPI y routers.
- `app/api/v1/endpoints/*`: capa HTTP (rutas, dependencias, códigos de estado).
- `app/services/*`: lógica de negocio (sin SQL; llaman a los repositorios).
- `app/repositories/*`: **toda la SQL** como constantes con placeholders + funciones por dominio.
- `app/db/connection.py`: conexión psycopg desde `DATABASE_URL`, dependencia `get_db`
  (commit/rollback/close por petición), helpers `execute/fetch_all/fetch_one/fetch_scalar`
  con `prepare=True` y traducción de errores UNIQUE/CHECK/FK a `application/problem+json`.
- `app/core/*`: configuración (env), seguridad (Argon2/bcrypt), sesiones/CSRF/idempotencia en Redis, RBAC, problemas.
- `app/schemas/*`: modelos Pydantic de request/response.
- `db/reference/avance_2/*.sql`: esquema, datos, vistas/roles, consultas y pruebas (los de la entrega).
- `app/scripts/apply_sql.py`: aplica un `.sql` con psycopg (muestra host/db destino; nunca ejecutes `esquema_` sobre la nube, hace drops).
- `app/scripts/bootstrap_admin.py`: crea el admin global inicial (CLI).
- `tests/`: contrato (`tests/contract`) + inyección SQL (`tests/security/test_sql_injection.py`).

## Requisitos

- Python 3.12+ (probado con 3.13), PostgreSQL 17, Redis 7.
- Dependencias: `pip install -r requirements.txt` (psycopg, fastapi, uvicorn, redis, pydantic, argon2, passlib/bcrypt; **sin sqlalchemy**).

## Configuración

```bash
cp .env.example .env   # edita DATABASE_URL y REDIS_URL; .env nunca se entrega
```

- `DATABASE_URL`: cadena de conexión PostgreSQL (ej. Neon con `?sslmode=require`, o local).
- `REDIS_URL`: obligatorio (sesiones, CSRF, idempotencia, QR/pases, rate limits).

## Base de datos (orden de aplicación)

```bash
# BD nueva (local): crea la base y aplica los scripts en orden
psql -h localhost -U postgres -c "CREATE DATABASE coworking"
python -m app.scripts.apply_sql db/reference/avance_2/esquema_coworking.sql
python -m app.scripts.apply_sql db/reference/avance_2/poblar_coworking.sql
python -m app.scripts.apply_sql db/reference/avance_2/vistas_permisos_coworking.sql
# consultas_coworking.sql y pruebas_coworking.sql son de validación del curso, opcionales en runtime
```

Equivalente con psql: `psql -d coworking -f db/reference/avance_2/esquema_coworking.sql` (etc.).
Los scripts son idempotentes en la parte v1 (`CREATE TABLE IF NOT EXISTS`, `ADD COLUMN IF NOT EXISTS`,
inserciones de catálogo con `WHERE NOT EXISTS`); `esquema_` hace drop de las tablas base igual que en el Avance 2.

## Ejecutar

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
# o con Docker: docker compose up --build  (necesita PostgreSQL y Redis externos)
```

- API: `http://localhost:8000/api/v1/...`
- Health: `http://localhost:8000/health/live` y `/health/ready` (raíz; el BFF del frontend los mapea a `/api/v1/health/*`).

## Pruebas

```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # Windows
DATABASE_URL=postgresql://usuario@localhost:5432/coworking REDIS_URL=redis://localhost:6379/0 .venv/Scripts/python -m pytest -q
```

Las pruebas usan PostgreSQL real (con `fakeredis` para Redis) y limpian los datos que crean.
`tests/security/test_sql_injection.py` demuestra la inyección (concatenada vs preparada) aparte del producto.

## Usuarios de prueba (seed)

`U001`–`U008`, contraseña `password123` (hashes bcrypt en `poblar_coworking.sql`).
`U002`/`U008` son administrador global (R01); `U004` es coordinador de grupo (R04).

## Roles de base de datos (requisito 7)

`vistas_permisos_coworking.sql` crea `rol_consulta` (solo lectura) y `rol_operacion`
(escritura en tablas operativas) sobre la base `coworking`. La app usa usuarios LOGIN
asociados a esos roles vía variables de entorno si se despliega con ellos.
