<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:7aa2f7,100:bb9af7&height=190&section=header&text=Coworking-UD&fontSize=54&fontColor=ffffff&animation=fadeIn" alt="Coworking-UD" />
</p>

<p align="center">
  <img src="docs/assets/logo-principal.svg" width="150" alt="Logotipo de Coworking-UD" />
</p>

<p align="center">
  <a href="https://git.io/typing-svg"><img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=500&size=20&pause=1000&color=7AA2F7&center=true&vCenter=true&width=720&lines=Backend+de+Coworking-UD;FastAPI+%C2%B7+psycopg+%C2%B7+SQL+a+mano;Sin+ORM+%C2%B7+transacciones+seguras" alt="Presentación de Coworking-UD API" /></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-24283b?style=for-the-badge&logo=python&logoColor=7dcfff" alt="Python 3.13" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-24283b?style=for-the-badge&logo=fastapi&logoColor=9ece6a" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PostgreSQL-17-24283b?style=for-the-badge&logo=postgresql&logoColor=7aa2f7" alt="PostgreSQL 17" />
  <img src="https://img.shields.io/badge/psycopg-3-24283b?style=for-the-badge&logo=postgresql&logoColor=bb9af7" alt="psycopg 3 (driver directo, sin ORM)" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Redis-7-24283b?style=for-the-badge&logo=redis&logoColor=f7768e" alt="Redis 7" />
  <img src="https://img.shields.io/badge/pytest-8-24283b?style=for-the-badge&logo=pytest&logoColor=7dcfff" alt="pytest" />
  <img src="https://img.shields.io/badge/SQL-a-mano%2C-preparado-24283b?style=for-the-badge&logo=databricks&logoColor=e0af68" alt="SQL escrito a mano con sentencias preparadas" />
  <img src="https://img.shields.io/badge/Licencia-MIT-24283b?style=for-the-badge&logo=opensourceinitiative&logoColor=bb9af7" alt="Licencia MIT" />
</p>

<p align="center">
  <a href="https://github.com/GLUD"><img src="https://img.shields.io/badge/GLUD-24283b?style=for-the-badge&logo=linux&logoColor=73daca" alt="GLUD" /></a>
  <a href="https://github.com/Hexoneira"><img src="https://img.shields.io/badge/Hexoneira-Coding%20the%20dream%2C%20engineering%20the%20reality-24283b?style=for-the-badge&logo=github&logoColor=7aa2f7" alt="Hexoneira" /></a>
</p>

> Backend del sistema integral de espacios y recursos compartidos de la Universidad Distrital

API REST del contrato v1 (`../coworking-docs/openapi/openapi.yaml`, base `/api/v1`). **Sin ORM ni generadores de SQL**: se conecta a PostgreSQL con el controlador **psycopg 3** y todo el SQL está escrito a mano en la capa de datos (`app/db/connection.py` + `app/repositories/*.py`), separado de servicios e interfaz. Las sentencias con datos del usuario usan parámetros con sentencias preparadas (`prepare=True`); nunca concatenación. La cadena de conexión va solo en `DATABASE_URL` (env o `.env`, ignorado por git); `.env.example` trae un ejemplo sin datos reales.

## Estructura

> Organización de carpetas

- `app/main.py`: aplicación FastAPI y routers.
- `app/api/v1/endpoints/*`: capa HTTP (rutas, dependencias, códigos de estado).
- `app/services/*`: lógica de negocio (sin SQL; llaman a los repositorios).
- `app/repositories/*`: **toda la SQL** como constantes con placeholders + funciones por dominio.
- `app/db/connection.py`: conexión psycopg desde `DATABASE_URL`, dependencia `get_db` (commit/rollback/close por petición), helpers `execute/fetch_all/fetch_one/fetch_scalar` con `prepare=True` y traducción de errores UNIQUE/CHECK/FK a `application/problem+json`.
- `app/core/*`: configuración (env), seguridad, sesiones/CSRF/idempotencia en Redis, RBAC, problemas.
- `app/schemas/*`: modelos Pydantic.
- `db/reference/avance_2/*.sql`: esquema, datos, vistas/roles, consultas y pruebas (los de la entrega).
- `app/scripts/apply_sql.py`: aplica un `.sql` con psycopg (muestra host/db destino; nunca ejecutes `esquema_` sobre la nube, hace drops).
- `tests/`: contrato (`tests/contract`) + inyección SQL (`tests/security/test_sql_injection.py`).

## Requisitos

> Lo que se necesita instalado

- Python 3.12+ (probado con 3.13), PostgreSQL 17, Redis 7.
- `pip install -r requirements.txt` (psycopg, fastapi, uvicorn, redis, pydantic, argon2, passlib/bcrypt; **sin sqlalchemy**).

## Configuración

> Variables de entorno (nunca en el código)

```bash
cp .env.example .env   # edita DATABASE_URL y REDIS_URL; .env nunca se entrega
```

- `DATABASE_URL`: cadena de conexión PostgreSQL (ej. Neon con `?sslmode=require`, o local `postgresql://usuario@localhost:5432/coworking`).
- `REDIS_URL`: obligatorio (sesiones, CSRF, idempotencia, QR/pases, rate limits).

## Base de datos

> Orden de aplicación de los SQL de la entrega

```bash
psql -h localhost -U postgres -c "CREATE DATABASE coworking"
python -m app.scripts.apply_sql db/reference/avance_2/esquema_coworking.sql
python -m app.scripts.apply_sql db/reference/avance_2/poblar_coworking.sql
python -m app.scripts.apply_sql db/reference/avance_2/vistas_permisos_coworking.sql
# consultas_coworking.sql y pruebas_coworking.sql son de validación del curso, opcionales en runtime
```

Equivalente con psql: `psql -d coworking -f db/reference/avance_2/esquema_coworking.sql` (etc.). La parte v1 dentro de esos archivos es idempotente (`CREATE TABLE IF NOT EXISTS`, `ADD COLUMN IF NOT EXISTS`, catálogos con `WHERE NOT EXISTS`); `esquema_` hace drop de las tablas base igual que en el Avance 2.

> Requisito: la extensión `pgcrypto` debe estar disponible en PostgreSQL (incluida en paquetes estándar `postgresql-contrib` o `postgresql-server`). El seed `poblar_coworking.sql` la habilita con `CREATE EXTENSION IF NOT EXISTS pgcrypto` y genera los hashes bcrypt mediante `crypt('password123', gen_salt('bf', 12))`.

## Ejecutar

> Levantar el servidor

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
# o con Docker: docker compose up --build  (necesita PostgreSQL y Redis externos)
```

- API: `http://localhost:8000/api/v1/...`
- Health: `http://localhost:8000/health/live` y `/health/ready` (raíz; el BFF del frontend los mapea a `/api/v1/health/*`).

## Pruebas

> Contrato + inyección SQL

```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # Windows
DATABASE_URL=postgresql://usuario@localhost:5432/coworking REDIS_URL=redis://localhost:6379/0 .venv/Scripts/python -m pytest -q
```

Las pruebas usan PostgreSQL real (con `fakeredis` para Redis) y limpian los datos que crean. `tests/security/test_sql_injection.py` demuestra la inyección (concatenada vs preparada) en un archivo aparte, fuera del producto.

## Usuarios de prueba (seed)

`U001`–`U008`, contraseña `password123` (hashes generados al aplicar el seed con `pgcrypto` en `poblar_coworking.sql`). `U002`/`U008` son administrador global (R01); `U004` es coordinador de grupo (R04).

## Roles de base de datos

> Dos roles fijos del requisito 7

`vistas_permisos_coworking.sql` crea `rol_consulta` (solo lectura sobre tablas y vistas) y `rol_operacion` (INSERT/UPDATE/DELETE en tablas operativas) sobre la base `coworking`.

---

## Autor

**GLUD — Grupo GNU/Linux de la Universidad Distrital** · Proyecto **Hexoneira**

Universidad Distrital Francisco José de Caldas — Bases de Datos 26140, 2026-3.

## Licencia

Este proyecto se distribuye bajo la licencia MIT.

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:bb9af7,100:7aa2f7&height=110&section=footer" alt="Footer" />
</p>
