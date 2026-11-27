# Backend Coworking - FastAPI

Backend REST con FastAPI, PostgreSQL, patrón repository y arquitectura monolito modular.

## Estructura

- `app/core`: config, seguridad, dependencias, respuestas y errores.
- `app/db`: sesión SQLAlchemy e inicialización de compatibilidad.
- `app/modules/*`: módulos `auth`, `users`, `loans`, `reservations`, `visits`, `incidents`.
- `sql/`: esquema, poblamiento y migración de compatibilidad.
- `tests/`: pruebas de contrato por módulo.

## Requisitos

- Docker + Docker Compose, o Python 3.12+ y PostgreSQL.

## Configuración

```bash
cp .env.example .env
```

Variables principales en `.env.example`: `DATABASE_URL`, `JWT_SECRET`, `JWT_EXPIRES_IN`, `DEFAULT_VISIT_SPACE_ID`.

## Ejecutar con Docker Compose

```bash
docker compose up --build
```

API: `http://localhost:8000`  
Health: `http://localhost:8000/health`

## Endpoints del contrato

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/verify-2fa`
- `GET /api/users/{codigo}/profile`
- `GET /api/users/{codigo}/access-card`
- `GET /api/users/me/membership`
- `POST /api/loan/request`
- `POST /api/loan/{id}/return`
- `GET /api/loan/my-loans`
- `POST /api/reservation/request`
- `POST /api/visit/room`
- `POST /api/incident/create`

## Pruebas

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

Las pruebas de contrato usan PostgreSQL. Para una BD de prueba rápida:

```bash
docker compose up -d db
export DATABASE_URL=postgresql+psycopg://coworking:coworking@localhost:5432/coworking
export JWT_SECRET=test-secret
pytest -q
```

## Notas de compatibilidad

`sql/compat_coworking.sql` agrega campos requeridos por el contrato sin romper el esquema base: `Prestamo.motivo`, campos QR/código/caducidad en `Visita`, `Incidente.punto_cantidad`, estado `ABIERTA` y rol `MEMB`.
