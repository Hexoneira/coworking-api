# Contrato de backend — Coworking-UD

Versión: 1.0.0  
Estado: base para implementación  
API: `/api/v1`  
Backend: una aplicación FastAPI desarrollada por dos personas  
Persistencia: PostgreSQL 17

## 1. Propósito

Este documento permite implementar la API sin interpretar libremente la documentación histórica. Define alcance, roles, reglas, recursos HTTP, cuerpos, errores, flujos, concurrencia y pruebas.

Los términos **debe**, **no debe** y **obligatorio** son normativos. Los términos **sugerido** y **recomendado** indican decisiones de implementación modificables si se conserva el comportamiento externo.

## 2. Fuentes y precedencia

Cuando exista una contradicción se aplica este orden:

1. Los cinco SQL de `coworking_docs/07_entregable_avance2` para nombres y relaciones del modelo físico.
2. Este contrato para comportamiento HTTP, seguridad y reglas operativas.
3. El SRS y los flujos históricos para contexto funcional.
4. Los ejemplos históricos solo como referencia no normativa.

Los SQL no se rediseñan. Todo faltante que exija cambiar datos o esquema se registra como refuerzo separado, con causa y migración reversible. La capa HTTP no debe exponer tablas genéricas ni permitir CRUD irrestringido sobre ellas.

## 3. Alcance funcional

Incluye:

- Administración de usuarios y autenticación.
- Grupos, membresías, líderes e historial.
- Carnets y pases QR para ingreso y salida.
- Invitados, anfitriones y ocupación actual.
- Espacios, disponibilidad y reservas.
- Categorías, inventario e historial de estados.
- Préstamos internos y externos y devoluciones.
- Incidentes, amonestaciones y bloqueos.
- Las diez consultas del negocio.
- Auditoría técnica de operaciones sensibles.

Queda fuera de esta versión:

- Registro público de usuarios.
- TOTP o segundo factor de autenticación.
- Pasarela de pagos y multas monetarias.
- Aplicación móvil nativa.
- OAuth, SMS y mensajería asíncrona.
- Eliminación física de historiales operativos.

## 4. Decisiones confirmadas

1. Existe una sola API FastAPI, no un backend por desarrollador.
2. Next.js actúa como BFF entre el navegador y FastAPI.
3. El navegador no almacena credenciales ni tokens en `localStorage`.
4. El QR registra ingresos y salidas; no autentica la cuenta ni implementa TOTP.
5. El campo SQL `Usuario.totp_secret` se conserva por compatibilidad física, pero no se expone ni se utiliza como segundo factor. Su tratamiento se especifica en la sección de acceso QR.
6. El frontend es contract-first: este documento y su OpenAPI derivado se acuerdan antes de acoplar implementaciones.
7. UI, documentación y commits usan español; rutas, campos e identificadores de programación usan inglés.
8. La API usa JSON y campos `camelCase`; los nombres SQL permanecen exactamente como están en los scripts.

## 5. Modelo de actores y permisos

### 5.1 Roles lógicos de la API

| Rol lógico | Alcance | Correspondencia SQL sugerida |
|---|---|---|
| `GLOBAL_ADMIN` | Todo el sistema | `Rol R01`, Administrador |
| `GROUP_ADMIN` | Uno o dos líderes por grupo | `Rol R04`, Coordinador, en la membresía histórica |
| `MEMBER` | Sus recursos y operaciones de miembro | `Rol R02`, Miembro |
| `RECEPTIONIST` | Accesos, pases y ocupación | Requiere incorporar el catálogo `R06`, Recepción |
| `SUPERVISOR` | Consulta global y auditoría | `Rol R05`, Supervisor |
| `AUDITOR` | Consulta de auditoría | `Rol R03`, Auditor |
| `GUEST` | Consulta de su propio pase | No es una cuenta en `Usuario`; se identifica por el pase |
| `SYSTEM` | Cierres y expiraciones automáticas | Identidad interna, sin inicio de sesión |

`R06` es un dato de catálogo faltante, no una nueva tabla. Si el equipo decide reutilizar otro rol existente para recepción, debe cambiarse esta correspondencia antes de implementar autorización; no se deben mezclar recepción y coordinación de grupo.

### 5.2 Separación de roles globales y de grupo

- `Usuario.id_rol` determina el rol global de la cuenta.
- `HistoricoMembresia.id_rol` determina el rol que la persona tuvo dentro del grupo durante un intervalo.
- `GROUP_ADMIN` no concede permisos de `GLOBAL_ADMIN`.
- Una persona con rol global `MEMBER` puede ser `GROUP_ADMIN` en su grupo mediante una membresía histórica con `R04`.
- Los permisos de grupo se calculan con la membresía vigente en el momento de la operación.
- Para consultas históricas se utiliza el intervalo `[fecha_ingreso, fecha_fin)` de `HistoricoMembresia`.

### 5.3 Matriz operativa

| Operación | Miembro | Admin de grupo | Recepción | Supervisor/Auditor | Admin global |
|---|---:|---:|---:|---:|---:|
| Consultar y editar su perfil permitido | Sí | Sí | Sí | Sí | Sí |
| Crear y administrar usuarios | No | No | No | No | Sí |
| Consultar grupos e inventario visible | Sí | Sí | Sí | Sí | Sí |
| Crear grupos | No | No | No | No | Sí |
| Gestionar membresías de su grupo | No | Sí | No | No | Sí |
| Gestionar inventario de su grupo | No | Sí | No | No | Sí |
| Solicitar un préstamo para sí | Sí | Sí | No | No | Sí, si tiene membresía |
| Confirmar devolución | No | Solo objetos de su grupo | No | No | Sí |
| Crear y cancelar sus reservas | Sí | Sí | No | No | Sí |
| Revisar reservas | No | No | No | No | Sí |
| Invitar y cancelar sus pases | Sí | Sí | No | No | Sí, si tiene membresía |
| Consultar su pase como invitado | No aplica | No aplica | No aplica | No aplica | No aplica |
| Escanear ingreso o salida | No | No | Sí | No | Sí |
| Registrar acceso manual | No | No | Sí | No | Sí |
| Consultar ocupación actual | No | No | Sí | Sí | Sí |
| Registrar incidente | Sí | Sí | Sí | No | Sí |
| Activar, saldar o anular amonestación | No | No | No | No | Sí |
| Consultar reportes globales | No | No | Según acceso | Sí | Sí |
| Consultar reportes de su grupo | Propio | Sí | No | Sí | Sí |

Toda autorización se evalúa en backend. Ocultar un botón en frontend nunca sustituye esta validación.

## 6. Arquitectura sugerida

### 6.1 Componentes

1. El navegador consume rutas BFF same-origin de Next.js.
2. Next.js reenvía solicitudes a FastAPI por una red privada y propaga cookies, CSRF, idempotencia y `X-Request-Id`.
3. FastAPI ejecuta autenticación, autorización, reglas y transacciones.
4. PostgreSQL conserva el modelo de `avance_2` y sus históricos.
5. Redis es recomendado para sesiones opacas, credenciales QR de un solo uso, límites de intentos e idempotencia. No es obligatorio si se implementa la misma semántica con tablas nuevas debidamente justificadas.
6. No se requieren microservicios, réplica de lectura, Kafka ni Redis para iniciar si se usa persistencia equivalente.

### 6.2 Estructura modular

```text
app/
  api/v1/routers/
  core/
  db/
  models/
  repositories/
  schemas/
  services/
  workers/
tests/
  contract/
  integration/
  unit/
alembic/
```

- Routers: HTTP, dependencias y serialización.
- Schemas: validación Pydantic de entrada y salida.
- Services: reglas, autorización contextual y transacciones.
- Repositories: SQLAlchemy y consultas, sin decisiones de negocio.
- Models: correspondencia con el SQL existente.
- Workers: expiraciones y tareas programadas, sin convertirlas en responsable de la corrección de las reglas.
- Alembic: único mecanismo de cambios posteriores al esquema base.

### 6.3 Dependencias transversales

Cada operación debe resolver, según aplique:

1. `request_id` y contexto de auditoría.
2. Sesión o pase de invitado.
3. Cuenta activa y contraseña actualizada.
4. Rol global.
5. Membresía y rol de grupo vigentes.
6. Propiedad o alcance del recurso.
7. Estado actual del recurso.
8. Amonestaciones activas.
9. Idempotencia y bloqueo transaccional.

## 7. Convenciones HTTP

### 7.1 Recursos y respuestas

- Base: `/api/v1`.
- Los recursos usan nombres plurales: `/users`, `/groups`, `/loans`, `/reservations`.
- Los cambios de estado relevantes usan acciones explícitas como `/return`, `/cancel`, `/review` y `/scan`.
- Crear devuelve `201` y el recurso completo.
- Consultar o actualizar devuelve `200`.
- Una acción sin contenido devuelve `204`.
- No se usa el envoltorio histórico `{ success, message, data }`; la respuesta exitosa es directamente el recurso o la colección.
- `DELETE` no se emplea para cancelar ni desactivar entidades con trazabilidad.

### 7.2 Identificadores

- Los identificadores son cadenas opacas y se transportan como `id`.
- La API no depende de que sean secuenciales.
- Los identificadores existentes como `U001`, `E001` o `RES001` siguen siendo válidos.
- `documentNumber` representa el documento o código universitario y no equivale necesariamente a la PK interna.
- El backend no debe aceptar IDs de propietario, actor o responsable desde el cuerpo cuando deben derivarse de la sesión.

### 7.3 Fechas y números

- Todo `date-time` usa RFC 3339 con zona explícita, preferiblemente UTC: `2026-11-27T14:30:00Z`.
- PostgreSQL conserva el tipo físico existente; la aplicación normaliza a UTC al leer y escribir.
- La presentación usa `America/Bogota`.
- Los intervalos son semiabiertos: `[startsAt, endsAt)`. Una reserva puede comenzar exactamente cuando termina otra.
- `estimatedValue` se transporta como cadena decimal con dos decimales y moneda `COP`, nunca como flotante.

### 7.4 Paginación y filtros

Los listados aceptan:

```text
page=1&pageSize=20
```

`pageSize` tiene máximo 100. Respuesta:

```json
{
  "items": [],
  "page": 1,
  "pageSize": 20,
  "totalItems": 0,
  "totalPages": 0
}
```

Los filtros y el orden se documentan por endpoint. El orden debe ser determinista e incluir el ID como desempate.

### 7.5 Trazabilidad

- El cliente puede enviar `X-Request-Id`; el backend lo valida o genera uno.
- Toda respuesta incluye `X-Request-Id`.
- Los logs contienen `requestId`, `actorId`, `operationId` y resultado, nunca contraseñas, cookies, QR ni contenido completo de pases.

## 8. Errores e idempotencia

### 8.1 Formato de error

Todos los errores usan `application/problem+json`:

```json
{
  "type": "https://coworking-ud.local/errors/loan-limit-exceeded",
  "title": "Límite de préstamos alcanzado",
  "status": 409,
  "detail": "El usuario ya tiene tres préstamos sin devolver.",
  "instance": "/api/v1/loans",
  "code": "LOAN_LIMIT_EXCEEDED",
  "requestId": "req_01JCY0E5A7K8N0Q6R2T4V8X9Z1",
  "errors": []
}
```

`code` es estable y apto para programación. `title` y `detail` son legibles y no alteran la compatibilidad. En validación, `errors` contiene `{ "field": "dueAt", "message": "Debe ser posterior al inicio" }`.

### 8.2 Semántica de estados

| HTTP | Uso |
|---|---|
| 400 | JSON mal formado, parámetros con formato inválido |
| 401 | Ausencia, expiración o invalidez de sesión o pase |
| 403 | Rol insuficiente, contraseña temporal pendiente o bloqueo por amonestación |
| 404 | Recurso inexistente o fuera del alcance visible del actor |
| 409 | Conflicto de estado, unicidad, solapamiento, límite o repetición de acceso |
| 410 | Pase o credencial QR expirada, cuando se pueda distinguir de una inválida |
| 412 | Precondición HTTP no satisfecha, si se habilita control optimista |
| 422 | Entrada sintácticamente válida que viola validaciones semánticas |
| 429 | Límite de intentos o solicitudes excedido; incluir `Retry-After` |
| 500 | Error interno sin detalles sensibles |
| 503 | Dependencia indispensable no disponible |

### 8.3 Códigos de negocio mínimos

| Código | HTTP | Significado |
|---|---:|---|
| `INVALID_CREDENTIALS` | 401 | Documento o contraseña inválidos |
| `SESSION_EXPIRED` | 401 | Sesión expirada |
| `CSRF_VALIDATION_FAILED` | 403 | CSRF ausente o inválido |
| `PASSWORD_CHANGE_REQUIRED` | 403 | Debe cambiar la contraseña temporal |
| `PERMISSION_DENIED` | 403 | No tiene permiso para la operación |
| `ACTIVE_SANCTION` | 403 | Una amonestación bloquea la operación |
| `ACCOUNT_INACTIVE` | 403 | La cuenta está inactiva |
| `MEMBERSHIP_REQUIRED` | 403 | Se requiere membresía activa |
| `NOT_FOUND` | 404 | Recurso no disponible para el actor |
| `USER_ALREADY_EXISTS` | 409 | Documento o correo duplicado |
| `MULTIPLE_ACTIVE_MEMBERSHIPS` | 409 | Ya existe una membresía activa |
| `GROUP_ADMIN_LIMIT_EXCEEDED` | 409 | El grupo ya tiene dos administradores |
| `LAST_GROUP_ADMIN_REQUIRED` | 409 | No se puede retirar al último administrador |
| `RESERVATION_OVERLAP` | 409 | El intervalo se solapa con otra reserva vigente |
| `INVALID_RESERVATION_STATE` | 409 | La reserva no admite la transición |
| `LOAN_LIMIT_EXCEEDED` | 409 | Ya existen tres préstamos sin devolver |
| `OBJECT_NOT_AVAILABLE` | 409 | El objeto no está disponible |
| `EXTERNAL_LOAN_NOT_ALLOWED` | 409 | El objeto no admite préstamo externo |
| `INVALID_LOAN_STATE` | 409 | El préstamo ya está cerrado o cancelado |
| `ACTIVE_GUEST_LIMIT` | 409 | El anfitrión ya tiene una visita abierta |
| `INVITATION_NOT_VALID` | 409 | La invitación no permite el ingreso |
| `ALREADY_INSIDE` | 409 | Ya existe un acceso abierto |
| `NOT_INSIDE` | 409 | No existe acceso abierto para registrar salida |
| `QR_INVALID` | 401 | Credencial QR inválida |
| `QR_EXPIRED` | 410 | Credencial QR expirada |
| `QR_REUSED` | 409 | Credencial QR ya consumida |
| `IDEMPOTENCY_KEY_REUSED` | 409 | La misma clave se usó con otro cuerpo |
| `RATE_LIMIT_EXCEEDED` | 429 | Demasiados intentos |

### 8.4 Idempotencia

`Idempotency-Key` es obligatorio en creación de préstamos, reservas, invitaciones, amonestaciones y registros de acceso.

- Debe ser un UUID o cadena opaca de 16 a 128 caracteres.
- El alcance es actor + operación + clave.
- Una repetición con el mismo cuerpo devuelve la respuesta original sin duplicar efectos.
- Una repetición con otro cuerpo devuelve `IDEMPOTENCY_KEY_REUSED`.
- La retención mínima es 24 horas.
- La reserva de la clave y la escritura de negocio deben ser atómicas.
- Las respuestas repetidas incluyen `Idempotent-Replay: true`.

## 9. Seguridad, sesión y BFF

### 9.1 Sesión

- La autenticación usa documento y contraseña.
- Las contraseñas se almacenan con Argon2id; bcrypt costo 12 se admite solo para compatibilidad con datos históricos.
- La sesión es un identificador opaco y aleatorio almacenado como hash por backend.
- No se devuelve JWT al navegador ni se usa `localStorage`.
- La cookie de sesión es `HttpOnly`, `Secure` en producción, `SameSite=Lax` y `Path=/`.
- La expiración sugerida es 30 minutos de inactividad y 12 horas absolutas.
- Cerrar sesión, cambiar contraseña, restablecer contraseña o desactivar la cuenta revoca las sesiones afectadas.

### 9.2 CSRF y transporte

- Toda operación no segura autenticada por cookie exige `X-CSRF-Token`, excepto `login`.
- El token CSRF se entrega en cookie legible por el BFF y se valida con comparación de tiempo constante.
- Backend y BFF validan `Origin` en operaciones no seguras.
- FastAPI no habilita CORS con comodines ni credenciales para cualquier origen; idealmente solo es accesible desde el BFF.
- Producción exige HTTPS y secretos fuera del repositorio.

### 9.3 Contraseña temporal

El documento histórico proponía usar el documento como contraseña inicial. Esto no se adopta por ser predecible.

- El administrador proporciona una contraseña temporal de al menos 12 caracteres o el sistema genera un secreto de un solo uso.
- La cuenta queda marcada con cambio obligatorio.
- Mientras ese indicador esté activo, solo se permiten `GET /auth/session`, `POST /auth/change-password` y `POST /auth/logout`.
- Para no alterar la tabla `Usuario`, el indicador puede mantenerse en Redis. Si no se usa Redis, se propone una migración específica; no se debe ocultar en otro campo.

## 10. Autenticación y perfil

### 10.1 `POST /auth/login`

Público. Limita intentos por IP y por documento. La respuesta a credenciales inválidas no revela cuál dato falló.

Entrada:

```json
{
  "documentNumber": "20232020172",
  "password": "clave-temporal-segura"
}
```

Respuesta `200`:

```json
{
  "user": {
    "id": "U001",
    "documentNumber": "20232020172",
    "firstName": "Juan Carlos",
    "lastName": "Quintero Rubiano",
    "email": "juan@example.edu.co",
    "globalRole": "MEMBER",
    "active": true
  },
  "memberships": [
    {
      "groupId": "G-AZUL",
      "groupName": "Azul",
      "groupRole": "GROUP_ADMIN",
      "status": "ACTIVE"
    }
  ],
  "requiresPasswordChange": true,
  "csrfToken": "token-opaco"
}
```

Efectos: crea sesión y cookies, registra auditoría y devuelve el mismo modelo que `GET /auth/session`. No incluye `totp_secret`, hashes ni tokens de acceso físico.

### 10.2 Otros endpoints de sesión

| Método y ruta | Acceso | Entrada | Resultado |
|---|---|---|---|
| `GET /auth/session` | Sesión | Sin cuerpo | `200`, mismo modelo de login; renueva CSRF si procede |
| `POST /auth/logout` | Sesión + CSRF | Sin cuerpo | `204`; revoca la sesión actual |
| `POST /auth/change-password` | Sesión + CSRF | `currentPassword`, `newPassword` | `204`; valida la actual, revoca las demás sesiones y retira el cambio obligatorio |
| `POST /auth/logout-all` | Sesión + CSRF | `password` | `204`; revoca todas las sesiones |

`newPassword` debe tener entre 12 y 128 caracteres, no coincidir con documento, correo ni contraseña actual y no aparecer en un filtro de contraseñas comprometidas si el equipo integra ese servicio.

### 10.3 Perfil

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `GET /users/me` | Autenticado | Perfil, membresías vigentes y amonestaciones activas resumidas |
| `PATCH /users/me` | Autenticado + CSRF | Edita `firstName`, `lastName` y `email`; no permite rol, grupo, estado ni contraseña |
| `GET /users/me/loans` | Miembro | Atajo de `/loans?borrowerId=me` |
| `GET /users/me/reservations` | Miembro | Atajo de `/reservations?requesterId=me` |
| `GET /users/me/invitations` | Miembro | Atajo de `/invitations?hostId=me` |
| `GET /users/me/incidents` | Miembro | Incidentes donde es responsable o involucrado |

## 11. Usuarios

### 11.1 Modelo de respuesta

```json
{
  "id": "U001",
  "documentNumber": "20232020172",
  "firstName": "Juan Carlos",
  "lastName": "Quintero Rubiano",
  "email": "juan@example.edu.co",
  "globalRole": "MEMBER",
  "primaryGroupId": "G-AZUL",
  "active": true,
  "createdAt": "2026-11-27T14:30:00Z"
}
```

Correspondencia: `id` con `Usuario.codigo`, `documentNumber` con el documento funcional, `globalRole` con `Usuario.id_rol`, `primaryGroupId` con `Usuario.grupo_trabajo_id_grupo` y `active` con `estado_activo`.

La PK histórica `codigo` funciona como identificador opaco. Si el documento real es distinto de esa PK y no existe columna para almacenarlo, backend debe proponer el faltante antes de afirmar que soporta ambos; mientras tanto `documentNumber` y `codigo` contienen el mismo valor.

### 11.2 Endpoints

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `GET /users` | Admin global, supervisor, auditor | Lista paginada; filtros `query`, `role`, `groupId`, `active` |
| `POST /users` | Admin global + CSRF + idempotencia | Crea una cuenta y su grupo primario |
| `GET /users/{userId}` | Admin global, supervisor, auditor; recepción solo datos operativos | Detalle sin secretos |
| `PATCH /users/{userId}` | Admin global + CSRF | Edita nombres, correo, rol global y grupo primario con validaciones |
| `POST /users/{userId}/deactivate` | Admin global + CSRF | Marca inactiva la cuenta y revoca sesiones |
| `POST /users/{userId}/reactivate` | Admin global + CSRF | Reactiva sin restaurar membresías terminadas |
| `POST /users/{userId}/password-reset` | Admin global + CSRF | Establece contraseña temporal, exige cambio y revoca sesiones |

Creación:

```json
{
  "documentNumber": "20242020054",
  "firstName": "Sofia",
  "lastName": "Zambrano Paez",
  "email": "sofia@example.edu.co",
  "globalRole": "MEMBER",
  "primaryGroupId": "G-AZUL",
  "temporaryPassword": "secreto-temporal-de-12-caracteres"
}
```

La respuesta nunca devuelve `temporaryPassword`. Documento y correo son únicos. No existe `/auth/register` público.

## 12. Grupos y membresías

### 12.1 Reglas

1. Un grupo activo tiene entre uno y dos administradores de grupo vigentes.
2. En esta versión toda cuenta tiene como máximo una membresía activa; así se cumple la restricción estudiantil sin añadir un tipo de usuario ausente en SQL. Habilitar múltiples grupos para personal requiere una decisión posterior.
3. Una membresía inactiva o suspendida sigue perteneciendo al historial, pero no concede permisos.
4. `Usuario.grupo_trabajo_id_grupo` representa el grupo primario actual y se sincroniza en la misma transacción que la membresía activa.
5. Todo alta, cambio de rol, suspensión, reactivación o cierre crea un segmento en `HistoricoMembresia`; no se reescribe el pasado.
6. No se puede retirar, suspender o degradar al último administrador de un grupo activo.
7. Las escrituras concurrentes sobre administradores se serializan con un bloqueo transaccional por grupo.

### 12.2 Endpoints de grupos

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `GET /groups` | Autenticado | Lista grupos activos; staff puede incluir inactivos |
| `POST /groups` | Admin global + CSRF + idempotencia | Crea grupo y primer administrador en una transacción |
| `GET /groups/{groupId}` | Autenticado | Detalle, estado y conteo actual de administradores |
| `PATCH /groups/{groupId}` | Admin global + CSRF | Edita nombre, descripción o estado |
| `GET /groups/{groupId}/administrators?at=...` | Staff y miembros del grupo | Administradores vigentes en el instante indicado |

Creación:

```json
{
  "name": "GLUD",
  "description": "Grupo GNU/Linux de la Universidad Distrital",
  "initialAdminUserId": "U001"
}
```

Desactivar un grupo no elimina historial. Impide nuevas membresías, préstamos de sus objetos e invitaciones de sus miembros. Los préstamos y visitas existentes deben poder cerrarse.

### 12.3 Endpoints de membresías

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `GET /groups/{groupId}/memberships` | Admin de grupo y staff | Membresías actuales; filtro `status` |
| `POST /groups/{groupId}/memberships` | Admin de grupo y global + CSRF | Crea membresía con rol `MEMBER` o `GROUP_ADMIN` |
| `GET /groups/{groupId}/memberships/{userId}` | Propio, admin de grupo y staff | Estado actual e historial resumido |
| `PATCH /groups/{groupId}/memberships/{userId}` | Admin de grupo y global + CSRF | Cambia rol o estado y crea historial |
| `GET /groups/{groupId}/memberships/{userId}/history` | Propio, admin de grupo y staff | Segmentos ordenados por vigencia |

Crear:

```json
{
  "userId": "U009",
  "groupRole": "MEMBER",
  "period": "2026-3"
}
```

Actualizar:

```json
{
  "groupRole": "GROUP_ADMIN",
  "status": "ACTIVE",
  "reason": "Designación de segundo líder"
}
```

El servidor calcula `fecha_ingreso` y `fecha_fin`; no acepta fechas históricas desde un cliente normal. Las correcciones retroactivas requieren una operación administrativa separada y auditada.

## 13. Espacios

### 13.1 Modelo y correspondencia

```json
{
  "id": "ESP01",
  "name": "Sala de Juntas Principal",
  "type": "MEETING_ROOM",
  "capacity": 8,
  "usageMode": "RESERVABLE",
  "operationalStatus": "OPERATIONAL",
  "locationId": "D001"
}
```

| API | SQL |
|---|---|
| `type: MEETING_ROOM` | `TipoEspacio SALA` |
| `type: COWORKING` | `TipoEspacio COW` |
| `usageMode: RESERVABLE` | `Espacio.modalidad_uso = Reserva` |
| `usageMode: FREE_ACCESS` | `Espacio.modalidad_uso = Uso libre` |
| `operationalStatus: OPERATIONAL` | `EstadoEspacio ESE01`, DISP |
| `operationalStatus: MAINTENANCE` | `EstadoEspacio ESE03`, MANT |
| `operationalStatus: INACTIVE` | `EstadoEspacio ESE05`, INACT |

`RES` y `OCUP` describen ocupación puntual y no deben usarse como sustituto del estado operativo persistente. La disponibilidad depende del intervalo, no de cambiar todo el espacio a `RES` al crear una reserva futura.

Cada puesto reservable del coworking debe ser un registro independiente. No se admite tratar toda el área como una reserva exclusiva y, al mismo tiempo, reservar sus puestos. El coworking de uso libre no requiere reserva.

### 13.2 Endpoints

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `GET /spaces` | Autenticado | Lista; filtros `type`, `usageMode`, `operationalStatus`, `minCapacity` |
| `POST /spaces` | Admin global + CSRF + idempotencia | Crea espacio |
| `GET /spaces/{spaceId}` | Autenticado | Detalle |
| `PATCH /spaces/{spaceId}` | Admin global + CSRF | Edita datos y estado operativo |
| `GET /spaces/availability` | Autenticado | Disponibilidad para un intervalo |

Crear:

```json
{
  "name": "Sala de Juntas Principal",
  "typeId": "TE01",
  "capacity": 8,
  "usageMode": "RESERVABLE",
  "locationId": "D001"
}
```

Disponibilidad:

```text
GET /spaces/availability?startsAt=2026-11-28T14:00:00Z&endsAt=2026-11-28T16:00:00Z&type=MEETING_ROOM&minCapacity=6
```

Respuesta:

```json
{
  "startsAt": "2026-11-28T14:00:00Z",
  "endsAt": "2026-11-28T16:00:00Z",
  "items": [
    {
      "spaceId": "ESP01",
      "name": "Sala de Juntas Principal",
      "available": false,
      "reason": "RESERVATION_OVERLAP",
      "conflicts": [
        {
          "reservationId": "RES010",
          "startsAt": "2026-11-28T15:00:00Z",
          "endsAt": "2026-11-28T17:00:00Z"
        }
      ]
    }
  ]
}
```

Los conflictos no revelan el titular a miembros sin permiso administrativo. Esta consulta es informativa; crear la reserva siempre repite la validación dentro de una transacción.

## 14. Reservas

### 14.1 Reglas y estados

1. El solicitante tiene cuenta y membresía activas y ninguna amonestación activa.
2. El espacio está operativo y es reservable.
3. `startsAt` es futuro y `endsAt` es posterior.
4. `attendeeCount` está entre 1 y la capacidad del espacio.
5. Los estados `PENDIENTE`, `APROBADA` y `CONFIRMADA` bloquean el intervalo, igual que la consulta SQL histórica.
6. La solicitud nueva queda `PENDIENTE` (`ER03`) y no autoriza uso hasta su confirmación.
7. Admin global aprueba y el estado pasa a `CONFIRMADA` (`ER01`), o rechaza y pasa a `RECHAZADA` (`ER05`). `APROBADA` (`ER04`) se reconoce como dato histórico bloqueante, pero la API v1 no lo genera.
8. El titular cancela una reserva pendiente o confirmada antes del inicio. Admin global puede cancelarla antes de terminar.
9. No se añade un estado `COMPLETADA`: una reserva confirmada cuyo intervalo terminó se considera histórica sin modificar el catálogo.
10. La prevención de solapamientos se ejecuta con bloqueo transaccional por espacio y una consulta `NOT EXISTS`; dos solicitudes simultáneas no pueden ganar el mismo intervalo.

### 14.2 Modelo

```json
{
  "id": "RES001",
  "spaceId": "ESP01",
  "requesterId": "U001",
  "startsAt": "2026-11-28T14:00:00Z",
  "endsAt": "2026-11-28T16:00:00Z",
  "attendeeCount": 6,
  "reason": "Reunión de coordinación",
  "status": "PENDING",
  "reviewedBy": null,
  "createdAt": "2026-11-27T14:30:00Z"
}
```

`reason` es información funcional requerida por el contrato histórico, pero no existe columna en `ReservaEspacio`. Backend debe conservarla en auditoría estructurada o proponer una migración explícita si se requiere consulta persistente; no debe descartarla silenciosamente ni reutilizar otro campo.

### 14.3 Endpoints

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `GET /reservations` | Autenticado | Miembro ve las suyas; staff filtra todas |
| `POST /reservations` | Miembro + CSRF + idempotencia | Crea solicitud pendiente |
| `GET /reservations/{reservationId}` | Titular y staff | Detalle |
| `POST /reservations/{reservationId}/review` | Admin global + CSRF | Aprueba o rechaza |
| `POST /reservations/{reservationId}/cancel` | Titular o admin global + CSRF | Cancela según ventana permitida |

Crear:

```json
{
  "spaceId": "ESP01",
  "startsAt": "2026-11-28T14:00:00Z",
  "endsAt": "2026-11-28T16:00:00Z",
  "attendeeCount": 6,
  "reason": "Reunión de coordinación"
}
```

Revisar:

```json
{
  "decision": "APPROVE",
  "notes": "Solicitud verificada"
}
```

Filtros de listado: `requesterId`, `spaceId`, `status`, `from`, `to`. `status=BLOCKING` equivale a pendientes, aprobadas y confirmadas. Un solapamiento devuelve `409 RESERVATION_OVERLAP` con los IDs e intervalos conflictivos autorizados.

## 15. Categorías e inventario

### 15.1 Correspondencia de estados

| Estado API | SQL | Uso |
|---|---|---|
| `AVAILABLE` | `EELE01 DISP` | Disponible y sin préstamo abierto |
| `ON_LOAN` | `EELE02 PRES` | Posee préstamo abierto |
| `MAINTENANCE` | `EELE03 MANT` | Mantenimiento o daño que impide préstamo |
| `RESERVED` | `EELE04 RES` | Reconocido por compatibilidad; no generado por v1 |
| `RETIRED` | `EELE05 BAJA` | Baja o pérdida definitiva |

El SQL no separa condición física de disponibilidad. Para no añadir campos:

- Un daño que impide uso se representa con `MAINTENANCE` y un incidente `DANO`.
- Una pérdida se representa con `RETIRED` y un incidente `PERD`.
- El historial de `HistorialEstadoObjeto` conserva los cambios y observaciones.
- Una reparación vuelve el objeto a `AVAILABLE` solo si no tiene préstamo abierto.

### 15.2 Modelo

```json
{
  "id": "E001",
  "ownerGroupId": "G-AZUL",
  "categoryId": "C01",
  "name": "Laptop Lenovo ThinkPad",
  "serialNumber": "LN-2025-001",
  "allowsExternalLoan": true,
  "estimatedValue": "3500000.00",
  "currency": "COP",
  "status": "AVAILABLE"
}
```

### 15.3 Endpoints

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `GET /categories` | Autenticado | Lista categorías |
| `POST /categories` | Admin global + CSRF | Crea categoría |
| `PATCH /categories/{categoryId}` | Admin global + CSRF | Edita nombre o descripción |
| `GET /objects` | Autenticado | Inventario; filtros `ownerGroupId`, `categoryId`, `status`, `allowsExternalLoan`, `query` |
| `POST /groups/{groupId}/objects` | Admin del grupo o global + CSRF + idempotencia | Registra objeto |
| `GET /objects/{objectId}` | Autenticado | Detalle |
| `PATCH /objects/{objectId}` | Admin del grupo o global + CSRF | Edita datos permitidos, nunca el grupo propietario |
| `POST /objects/{objectId}/status` | Admin del grupo o global + CSRF | Cambia a disponible, mantenimiento o baja |
| `GET /objects/{objectId}/history` | Autenticado con alcance | Historial cronológico de estados |

Crear objeto:

```json
{
  "categoryId": "C01",
  "name": "Portátil de coordinación",
  "serialNumber": "GLUD-LAP-001",
  "allowsExternalLoan": true,
  "estimatedValue": "3500000.00"
}
```

Cambiar estado:

```json
{
  "targetStatus": "MAINTENANCE",
  "observations": "Equipo reportado con daño en pantalla"
}
```

El cambio de estado y su fila histórica se escriben en una sola transacción. `ON_LOAN` solo cambia mediante préstamo o devolución. `serialNumber` es único globalmente porque así lo exige el SQL.

## 16. Préstamos

### 16.1 Reglas

1. El préstamo se crea directamente `ACTIVO`; no existe un flujo de aprobación en el modelo histórico.
2. El solicitante tiene cuenta y membresía activas y ninguna amonestación activa.
3. El objeto está disponible y su grupo propietario está activo.
4. Es interno si el grupo vigente del solicitante al momento del préstamo coincide con el propietario; en otro caso es externo.
5. Un préstamo externo exige `permite_prestamo_externo = true`.
6. El usuario puede tener máximo tres préstamos abiertos: `EstadoPrestamo EP02` y `devolucion_real IS NULL`. Los atrasados siguen contando.
7. `startedAt` lo fija el servidor. `dueAt` es obligatorio, posterior al inicio y no mayor a siete días desde el inicio.
8. `OVERDUE` es un estado derivado de un préstamo activo con `dueAt` vencido; no requiere modificar el catálogo.
9. La devolución la confirma un administrador del grupo propietario o admin global.
10. Al crear se bloquean transaccionalmente el usuario y el objeto en orden determinista, se vuelven a validar las reglas y se actualizan préstamo, objeto e historial.
11. La clasificación interna o externa histórica se calcula con la membresía vigente en `fecha_prestamo`, no con el grupo actual del usuario.

### 16.2 Modelo

```json
{
  "id": "P001",
  "objectId": "E001",
  "objectName": "Laptop Lenovo ThinkPad",
  "ownerGroupId": "G-AZUL",
  "borrowerId": "U001",
  "borrowerGroupId": "G-ROJO",
  "loanKind": "EXTERNAL",
  "startedAt": "2026-11-27T14:30:00Z",
  "dueAt": "2026-12-04T14:30:00Z",
  "returnedAt": null,
  "status": "ACTIVE"
}
```

### 16.3 Endpoints

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `GET /loans` | Autenticado | Miembro ve los suyos; admin de grupo ve los de sus objetos; staff ve todos |
| `POST /loans` | Miembro + CSRF + idempotencia | Crea préstamo activo |
| `GET /loans/{loanId}` | Titular, admin propietario y staff | Detalle |
| `POST /loans/{loanId}/return` | Admin del grupo propietario o global + CSRF + idempotencia | Confirma devolución y condición |
| `POST /loans/{loanId}/cancel` | Admin global + CSRF | Anula un registro erróneo antes de entrega física; deja historial |

Crear:

```json
{
  "objectId": "E001",
  "dueAt": "2026-12-04T14:30:00Z"
}
```

Devolver:

```json
{
  "outcome": "DAMAGED",
  "observations": "Se devuelve con la pantalla fracturada"
}
```

Correspondencia de devolución:

| `outcome` | Préstamo | Objeto | Efecto adicional |
|---|---|---|---|
| `RETURNED` | `EP01 DEV` | `EELE01 DISP` | Cierra sin incidente automático |
| `DAMAGED` | `EP03 DAN` | `EELE03 MANT` | Crea incidente `DANO` en revisión |
| `LOST` | `EP04 PERD` | `EELE05 BAJA` | Crea incidente `PERD` en revisión |

Toda devolución escribe `devolucion_real`. La fecha vencida puede generar un incidente de retraso mediante revisión administrativa, pero no se inventa una duración de amonestación automática.

## 17. Invitaciones y pases de invitado

### 17.1 Reglas

1. Solo un miembro activo puede crear una invitación para sí.
2. El anfitrión no puede tener amonestaciones activas.
3. El anfitrión solo puede tener una invitación abierta: estado `Pendiente` o `En curso`.
4. La creación y la comprobación del límite se ejecutan con bloqueo transaccional por anfitrión.
5. La invitación nueva queda `Pendiente` y expira a las dos horas por defecto.
6. La expiración impide un ingreso posterior, pero nunca cierra ni bloquea la salida de una visita que ya comenzó.
7. Una visita activa no se cierra automáticamente a las dos horas: la hora de salida debe corresponder a un evento real o a una corrección manual justificada.
8. El invitado no necesita una cuenta en `Usuario`; sus datos se conservan en `Externo` y la visita en `Visita`.
9. El pase largo y las credenciales QR son secretos opacos almacenados como hash. Nunca se escriben en logs.
10. El anfitrión queda fijado por `Visita.id_usuario_anfitrion`; una sanción derivada de esa visita recae sobre esa persona aunque después cambie de grupo.

### 17.2 Modelo

```json
{
  "id": "V001",
  "hostId": "U001",
  "guest": {
    "documentNumber": "1010101010",
    "firstName": "Pedro",
    "lastName": "Gonzalez",
    "email": "pedro@example.com",
    "phone": "3001234567"
  },
  "spaceId": "ESP01",
  "purpose": "Visita técnica",
  "status": "SCHEDULED",
  "createdAt": "2026-11-27T14:30:00Z",
  "validUntil": "2026-11-27T16:30:00Z",
  "entryAt": null,
  "exitAt": null
}
```

`purpose` y `validUntil` no tienen columnas en `Visita`. El propósito se conserva en auditoría y la vigencia en el almacén de pases. Si se exige reporte persistente de estos datos, se propone migración específica. No se sustituyen por otro campo.

### 17.3 Endpoints del anfitrión

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `GET /invitations` | Miembro ve las suyas; recepción y staff según alcance | Lista y filtros `hostId`, `status`, `from`, `to` |
| `POST /invitations` | Miembro + CSRF + idempotencia | Crea invitación y pase secreto |
| `GET /invitations/{invitationId}` | Anfitrión, recepción y staff | Detalle sin pase secreto |
| `POST /invitations/{invitationId}/cancel` | Anfitrión o admin global + CSRF | Cancela antes del ingreso |
| `POST /invitations/{invitationId}/renew` | Anfitrión + CSRF | Extiende una vez la vigencia antes de expirar y antes del ingreso |
| `POST /invitations/{invitationId}/rotate-pass` | Anfitrión o admin global + CSRF | Revoca el pase anterior y entrega uno nuevo |

Crear:

```json
{
  "guest": {
    "documentNumber": "1010101010",
    "firstName": "Pedro",
    "lastName": "Gonzalez",
    "email": "pedro@example.com",
    "phone": "3001234567"
  },
  "spaceId": "ESP01",
  "purpose": "Visita técnica",
  "validForMinutes": 120
}
```

Respuesta `201`:

```json
{
  "invitation": {
    "id": "V021",
    "status": "SCHEDULED",
    "validUntil": "2026-11-27T16:30:00Z"
  },
  "guestPassToken": "secreto-opaco-de-un-solo-envio",
  "guestPassPath": "/pase/invitado"
}
```

`guestPassToken` solo aparece en creación o rotación. El frontend lo entrega al invitado por un canal seguro; no forma parte del QR permanente ni de las URLs registradas en logs. `validForMinutes` admite valores de 15 a 120.

### 17.4 Autoservicio del invitado

El invitado usa `Authorization: Bearer <guestPassToken>`, sin cookie de usuario.

| Método y ruta | Resultado |
|---|---|
| `GET /guest-pass` | Datos mínimos del pase, espacio, nombre del anfitrión, grupo y vigencia |
| `POST /guest-pass/access-credential` | Credencial QR de corta duración para ingreso o salida |

No expone documento del anfitrión, correo del anfitrión, otros invitados ni información interna.

## 18. Credenciales QR y accesos

### 18.1 Formato y seguridad

- El contenido del QR es una cadena opaca aleatoria de al menos 256 bits, codificada en base64url.
- No contiene documento, nombre, grupo, `totp_secret`, timestamp legible ni firma con datos personales.
- Backend almacena únicamente el hash de la credencial, su sujeto, tipo, expiración y consumo.
- Caduca a los 60 segundos y es de un solo uso exitoso.
- La generación y validación no implementan RFC 6238 ni TOTP.
- `Usuario.totp_secret` se mantiene por el esquema histórico, se rellena con aleatoriedad si se crea un usuario y nunca se devuelve ni se utiliza para generar el QR.
- La credencial de miembro exige sesión; la de invitado exige su pase.
- Las credenciales no se descargan como recurso permanente. El frontend las representa como QR y las renueva.

Respuesta de credencial:

```json
{
  "qrToken": "credencial-opaca",
  "expiresAt": "2026-11-27T14:31:00Z",
  "subjectType": "MEMBER"
}
```

### 18.2 Ingreso de miembros

Se exige cuenta activa, membresía activa y ausencia de acceso abierto. Las amonestaciones activas bloquean reservas, préstamos e invitaciones; no bloquean el ingreso propio salvo que exista una amonestación activa de tipo `NOAUT`, que representa restricción de acceso.

El ingreso crea `AccesoMiembro` con estado `Abierto`, `fecha_hora_ingreso` del servidor y salida nula.

### 18.3 Ingreso de invitados

Se exige invitación `Pendiente`, pase vigente, anfitrión con cuenta y membresía activas y ausencia de amonestaciones activas del anfitrión. No se exige que el anfitrión esté físicamente dentro; esa política de acompañamiento requeriría una regla posterior explícita.

El ingreso actualiza `Visita` a `En curso` y fija `fecha_hora_ingreso`.

### 18.4 Salida

- La salida siempre está permitida si existe un acceso abierto, incluso con sanción, pase vencido, grupo desactivado o membresía finalizada.
- Una credencial vencida no impide una salida manual por recepción.
- La salida de miembro cierra `AccesoMiembro`.
- La salida de invitado fija `fecha_hora_salida` y cambia `Visita` a `Finalizada`.
- Repetir la misma dirección devuelve `ALREADY_INSIDE` o `NOT_INSIDE`; una repetición con la misma clave de idempotencia devuelve la respuesta original.

### 18.5 Endpoints

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `POST /users/me/access-credential` | Miembro | Genera QR de corta duración |
| `POST /access-events/scan` | Recepción o admin global + CSRF + idempotencia | Valida QR y registra entrada o salida |
| `POST /access-events/manual` | Recepción o admin global + CSRF + idempotencia | Registro manual justificado |
| `GET /access-events/current` | Recepción, supervisor, auditor y admin global | Ocupación actual unificada |
| `GET /access-events` | Recepción, supervisor, auditor y admin global | Historial unificado por intervalo y sujeto |
| `GET /users/me/access-events` | Miembro | Su propio historial |

Escanear:

```json
{
  "qrToken": "credencial-opaca",
  "direction": "ENTRY",
  "checkpointId": "THIRD_FLOOR_RECEPTION"
}
```

Respuesta `201`:

```json
{
  "accessId": "A006",
  "subjectType": "MEMBER",
  "subjectId": "U001",
  "displayName": "Juan Carlos Quintero",
  "direction": "ENTRY",
  "occurredAt": "2026-11-27T14:30:00Z",
  "entryAt": "2026-11-27T14:30:00Z",
  "exitAt": null,
  "host": null
}
```

Registro manual:

```json
{
  "subjectType": "GUEST",
  "invitationId": "V021",
  "direction": "EXIT",
  "checkpointId": "THIRD_FLOOR_RECEPTION",
  "reason": "El teléfono del invitado quedó sin batería"
}
```

Para un miembro se envía `memberId`; para invitado, `invitationId`. El acceso manual nunca se usa para evadir una restricción de ingreso: aplica las mismas reglas y deja el motivo en auditoría.

Ocupación actual:

```json
{
  "asOf": "2026-11-27T14:30:00Z",
  "totalMembers": 12,
  "totalGuests": 3,
  "items": [
    {
      "accessId": "V021",
      "subjectType": "GUEST",
      "displayName": "Pedro Gonzalez",
      "entryAt": "2026-11-27T14:00:00Z",
      "host": {
        "id": "U001",
        "displayName": "Juan Carlos Quintero",
        "groupId": "G-AZUL"
      }
    }
  ]
}
```

## 19. Incidentes y amonestaciones

### 19.1 Modelo físico y semántica

`Incidente` conserva el reporte, el involucrado o responsable y la eventual amonestación. No se crea una tabla nueva.

| API | SQL |
|---|---|
| `UNDER_REVIEW` | `EM03 REV` |
| `ACTIVE` | `EM01 ACTIVA` |
| `SETTLED` | `EM02 PAG` |
| `ANNULLED` | `EM04 ANUL` |
| Sin equivalente | `EM05 COND`; no se genera por ambigüedad del catálogo histórico |

`SETTLED` significa falta saldada o finalizada, no pago monetario. Una amonestación está activa si su estado es `ACTIVE` y `sanctionEndsAt` es nulo o posterior al instante actual.

### 19.2 Reglas

1. Todo incidente nuevo queda `UNDER_REVIEW` y todavía no bloquea operaciones.
2. Tipos: `RETRASO`, `CONDUCTA`, `DANO`, `PERD`, `NOAUT`.
3. Puede relacionar préstamo, visita, objeto y espacio, respetando las FK existentes.
4. Si se relaciona una visita de invitado, backend asigna `id_usuario` al anfitrión histórico de esa visita; el cliente no puede elegir otro responsable.
5. Si se relaciona un préstamo sin visita, el responsable inicial es el solicitante del préstamo.
6. Si el reporte no tiene préstamo ni visita, se exige `responsibleUserId` porque `Incidente.id_usuario` es obligatorio. Los reportes con responsable desconocido requieren investigación antes de persistirse o un refuerzo de esquema explícito.
7. Solo admin global activa, salda o anula una amonestación.
8. Activar exige `sanctionEndsAt` futuro o nulo para una sanción indefinida.
9. Toda amonestación activa bloquea nuevas reservas, préstamos e invitaciones.
10. Una amonestación `NOAUT` activa también bloquea el ingreso propio. Ninguna bloquea la salida.
11. Activar, saldar o anular no borra el incidente ni sus relaciones.

### 19.3 Modelo

```json
{
  "id": "M001",
  "type": "DAMAGE",
  "description": "Daño en la pantalla durante la devolución",
  "occurredAt": "2026-11-27T14:00:00Z",
  "responsibleUserId": "U001",
  "responsibilityBasis": "DIRECT",
  "status": "UNDER_REVIEW",
  "sanctionEndsAt": null,
  "relatedLoanId": "P001",
  "relatedInvitationId": null,
  "objectId": "E001",
  "spaceId": null
}
```

`responsibilityBasis` es `DIRECT` o `HOST`. Se calcula por las relaciones y se conserva en auditoría.

### 19.4 Endpoints

| Método y ruta | Acceso | Descripción |
|---|---|---|
| `GET /incidents` | Alcance propio, de grupo o global | Lista; filtros `responsibleUserId`, `type`, `status`, `active`, `from`, `to` |
| `POST /incidents` | Miembro, admin de grupo, recepción o admin global + CSRF + idempotencia | Registra incidente en revisión |
| `GET /incidents/{incidentId}` | Involucrado y staff con alcance | Detalle |
| `POST /incidents/{incidentId}/activate` | Admin global + CSRF | Activa amonestación y fija fin |
| `POST /incidents/{incidentId}/settle` | Admin global + CSRF | Marca saldada y cesa bloqueos |
| `POST /incidents/{incidentId}/annul` | Admin global + CSRF | Anula con motivo obligatorio |

Crear:

```json
{
  "type": "DAMAGE",
  "description": "Daño en la pantalla durante la devolución",
  "occurredAt": "2026-11-27T14:00:00Z",
  "relatedLoanId": "P001",
  "objectId": "E001"
}
```

Activar:

```json
{
  "sanctionEndsAt": "2026-12-04T14:30:00Z",
  "notes": "Responsabilidad verificada con el registro de devolución"
}
```

Saldar o anular:

```json
{
  "notes": "Se verificó la reparación y el cumplimiento de la medida"
}
```

La activación y las consultas de bloqueo usan el reloj del servidor. El frontend nunca decide si una amonestación está vigente.

## 20. Consultas de negocio y salud

### 20.1 Cobertura de las diez preguntas

| Pregunta | Endpoint | Acceso mínimo |
|---|---|---|
| 1. Quién está dentro y quién responde por cada invitado | `GET /access-events/current` | Recepción |
| 2. Objetos prestados por un usuario y grupos propietarios | `GET /loans?borrowerId={id}&open=true` | Propio o admin con alcance |
| 3. Espacios disponibles en un intervalo | `GET /spaces/availability` | Autenticado |
| 4. Usuarios con amonestaciones que bloquean operaciones | `GET /incidents?active=true` | Supervisor; miembro solo las propias |
| 5. Administradores de un grupo en una fecha | `GET /groups/{groupId}/administrators?at={dateTime}` | Miembro del grupo |
| 6. Invitados ingresados por un anfitrión en un periodo | `GET /reports/guest-entries` | Propio o staff |
| 7. Historial de estados de un objeto | `GET /objects/{objectId}/history` | Autenticado con alcance |
| 8. Conflictos de reservas de un espacio y día | `GET /reports/reservation-conflicts` | Supervisor o admin global |
| 9. Personas presentes durante un incidente | `GET /reports/presence` | Recepción, supervisor o admin global |
| 10. Porcentaje del inventario prestado a otros grupos | `GET /groups/{groupId}/reports/external-loans` | Miembro del grupo |

Estas rutas sustituyen los antiguos `/reports/1` a `/reports/10`, cuyos nombres no comunican intención.

### 20.2 Invitados por anfitrión

```text
GET /reports/guest-entries?hostId=U001&from=2026-11-01T05:00:00Z&to=2026-12-01T05:00:00Z
```

```json
{
  "hostId": "U001",
  "from": "2026-11-01T05:00:00Z",
  "to": "2026-12-01T05:00:00Z",
  "uniqueGuests": 4,
  "totalEntries": 7
}
```

Solo cuentan visitas con `fecha_hora_ingreso` dentro del intervalo. `uniqueGuests` usa `COUNT(DISTINCT id_externo)` y `totalEntries` cuenta ingresos.

### 20.3 Conflictos de reservas

```text
GET /reports/reservation-conflicts?spaceId=ESP01&from=2026-11-27T05:00:00Z&to=2026-11-28T05:00:00Z
```

Devuelve pares de reservas bloqueantes que se solapan. En datos correctos devuelve `items: []`; sirve para detectar datos históricos o escrituras que hayan eludido el servicio.

```json
{
  "spaceId": "ESP01",
  "items": [
    {
      "firstReservationId": "RES001",
      "secondReservationId": "RES018",
      "overlapStartsAt": "2026-11-27T15:00:00Z",
      "overlapEndsAt": "2026-11-27T16:00:00Z"
    }
  ]
}
```

No se incluye el literal histórico “No existen conflictos” como segunda fila, pues rompe el tipo de respuesta.

### 20.4 Presencia durante un incidente

```text
GET /reports/presence?from=2026-11-27T14:00:00Z&to=2026-11-27T15:00:00Z
```

Incluye miembros e invitados cuyo intervalo `[entryAt, exitAt o ahora)` se solape con la ventana, incluso si entraron antes o salieron después. No usa únicamente entradas y salidas dentro de la ventana.

```json
{
  "from": "2026-11-27T14:00:00Z",
  "to": "2026-11-27T15:00:00Z",
  "items": [
    {
      "subjectType": "GUEST",
      "subjectId": "1010101010",
      "displayName": "Pedro Gonzalez",
      "entryAt": "2026-11-27T13:30:00Z",
      "exitAt": "2026-11-27T14:20:00Z",
      "hostId": "U001"
    }
  ]
}
```

### 20.5 Préstamos externos de inventario

```json
{
  "groupId": "G-AZUL",
  "totalInventory": 20,
  "externalLoanedObjects": 3,
  "percentage": "15.00",
  "calculatedAt": "2026-11-27T14:30:00Z"
}
```

- Denominador: objetos del grupo distintos de `EELE05 BAJA`.
- Numerador: objetos distintos con préstamo abierto cuya membresía del solicitante en `fecha_prestamo` pertenece a otro grupo.
- Un objeto con varios registros erróneos cuenta una sola vez.
- Si el denominador es cero, `percentage` es `"0.00"` y `externalLoanedObjects` debe ser cero.
- No se usa el grupo actual del usuario para reclasificar préstamos antiguos.

### 20.6 Salud

| Ruta | Acceso | Comportamiento |
|---|---|---|
| `GET /health/live` | Público | `200` si el proceso responde; sin datos internos |
| `GET /health/ready` | Público o red interna | `200` solo si PostgreSQL y el almacén de sesiones obligatorio están disponibles; `503` en otro caso |

## 21. Flujos normativos

### 21.1 Crear usuario e iniciar sesión

1. Admin global crea el usuario con contraseña temporal y grupo primario.
2. Backend valida documento y correo únicos, guarda el hash y marca cambio obligatorio.
3. El usuario envía documento y contraseña a `/auth/login`.
4. Backend limita intentos, valida credenciales y crea sesión y CSRF.
5. Mientras el cambio esté pendiente, las demás rutas devuelven `PASSWORD_CHANGE_REQUIRED`.
6. El usuario cambia la contraseña.
7. Backend revoca las demás sesiones y habilita los permisos normales.

### 21.2 Admitir un miembro

1. Un administrador del grupo solicita crear la membresía.
2. Backend comprueba su propio rol vigente y bloquea el grupo y el usuario para escritura.
3. Verifica que el usuario no tenga otra membresía activa.
4. Si el rol es `GROUP_ADMIN`, verifica que existan menos de dos administradores vigentes.
5. Crea o actualiza `Membresia_Grupo`, agrega `HistoricoMembresia` y sincroniza el grupo primario.
6. Confirma todo en una transacción y registra auditoría.

### 21.3 Prestar un objeto

1. El miembro consulta el inventario y envía `objectId`, `dueAt` e `Idempotency-Key`.
2. Backend deriva el solicitante de la sesión.
3. Inicia transacción y bloquea usuario y objeto en orden determinista.
4. Verifica cuenta, membresía, amonestación, grupo, disponibilidad, política externa y límite de tres.
5. Inserta `Prestamo` como `EP02 ACT`, cambia el objeto a `EELE02 PRES` y agrega historial.
6. Guarda la respuesta de idempotencia y confirma.
7. Una repetición con la misma clave no vuelve a prestar el objeto.

### 21.4 Reservar un espacio

1. El miembro consulta disponibilidad para el intervalo.
2. Envía la reserva con clave de idempotencia.
3. Backend bloquea el espacio para escritura y repite las validaciones.
4. Comprueba solapamientos contra `ER01`, `ER03` y `ER04` usando `existing.startsAt < new.endsAt AND existing.endsAt > new.startsAt`.
5. Crea la reserva `ER03 PEND`; esta ya bloquea el horario.
6. Admin global la confirma (`ER01`) o rechaza (`ER05`).
7. El titular puede cancelar antes del inicio; la cancelación libera el intervalo.

### 21.5 Invitar y registrar ingreso

1. El miembro crea la invitación.
2. Backend bloquea al anfitrión, valida sanciones y comprueba que no tenga otra visita abierta.
3. Crea o reutiliza `Externo` por documento y crea `Visita` como `Pendiente`.
4. Entrega el pase secreto una sola vez.
5. El invitado consulta su pase y solicita una credencial QR.
6. Recepción escanea el QR y selecciona `ENTRY`.
7. Backend valida vigencia, anfitrión, sanciones, acceso abierto y consumo del QR.
8. Actualiza la visita a `En curso`, fija ingreso y consume la credencial.
9. Para salir se repite con una credencial nueva o registro manual; la salida nunca se niega por una sanción.

### 21.6 Devolver un objeto dañado

1. El prestamista entrega físicamente el objeto al administrador del grupo propietario.
2. El administrador envía `outcome: DAMAGED` y observaciones.
3. Backend bloquea préstamo y objeto y verifica que esté abierto.
4. Marca préstamo `EP03 DAN`, fija devolución y cambia objeto a `EELE03 MANT`.
5. Agrega historial y crea incidente `DANO` en revisión con el prestatario como responsable inicial.
6. Admin global revisa y decide activar, anular o dejar en investigación la amonestación.
7. La activación bloquea las operaciones definidas hasta su vencimiento, liquidación o anulación.

### 21.7 Daño causado por un invitado en una sala reservada

1. Se identifica el objeto o espacio y el intervalo del daño.
2. Se consulta `/reports/presence` para conocer miembros e invitados presentes.
3. Se relaciona la visita del invitado mediante `relatedInvitationId` y, si aplica, la reserva y el objeto.
4. Backend obtiene el anfitrión persistido en `Visita`, no el anfitrión actual ni el titular de la reserva por defecto.
5. El incidente queda en revisión con `responsibilityBasis: HOST` y `responsibleUserId` igual al anfitrión.
6. Se consultan el historial del objeto y los administradores del grupo a la fecha del daño para trazabilidad.
7. Admin global revisa la evidencia y activa o anula la amonestación.
8. Si la amonestación se activa, recae sobre el anfitrión; la reserva por sí sola no demuestra responsabilidad del titular.
9. La auditoría conserva las relaciones con visita, reserva, espacio, objeto y responsable.

### 21.8 Cerrar una jornada con accesos abiertos

1. Un proceso consulta accesos abiertos anómalos, pero no inventa una hora real de salida.
2. Recepción revisa y cierra manualmente con motivo los accesos confirmados.
3. Las invitaciones no ingresadas se marcan `Expirada` al vencer.
4. Las visitas activas vencidas permanecen abiertas hasta registrar una salida real o corrección manual.
5. Los reportes distinguen datos operativos de cierres manuales para no ocultar inconsistencias.

## 22. Correspondencia API — base de datos

| Recurso API | Persistencia principal | Historial o apoyo |
|---|---|---|
| Usuario | `Usuario`, `Rol` | Sesiones fuera del esquema o en almacén añadido |
| Grupo | `GrupoTrabajo` | — |
| Membresía | `Membresia_Grupo` | `HistoricoMembresia` |
| Invitado | `Externo` | — |
| Invitación y acceso de invitado | `Visita` | Pases y QR en almacén de secretos |
| Acceso de miembro | `AccesoMiembro` | Auditoría técnica |
| Espacio | `Espacio`, `TipoEspacio`, `EstadoEspacio`, `Direccion` | Reservas |
| Reserva | `ReservaEspacio`, `EstadoReserva` | Auditoría de revisión |
| Categoría | `CategoriaObjeto` | — |
| Objeto | `Elemento`, `EstadoElemento` | `HistorialEstadoObjeto` |
| Préstamo | `Prestamo`, `EstadoPrestamo` | Historial del objeto e incidentes |
| Incidente/amonestación | `Incidente`, `TipoFalta`, `EstadoMulta` | Relaciones con préstamo, visita, objeto y espacio |
| Autorización | `Rol`, `Modulo`, `Operaciones`, `Rol_Operaciones` | Membresía histórica |

Los modelos SQLAlchemy deben reflejar estos nombres. Los schemas Pydantic traducen a los campos del contrato y nunca incluyen `contrasena`, `totp_secret`, hashes, cookies, pases ni QR.

## 23. Transacciones y concurrencia

### 23.1 Regla general

Toda escritura con varias tablas usa una única transacción PostgreSQL. La validación previa del controlador es solo experiencia de usuario; la validación que decide se realiza después del bloqueo correspondiente.

Se recomiendan bloqueos de asesoría transaccionales con claves estables de 64 bits. Todos los módulos adquieren múltiples bloqueos en orden lexicográfico para evitar interbloqueos.

```sql
SELECT pg_advisory_xact_lock(hashtextextended('coworking:space:' || :space_id, 0));
```

El bloqueo se libera al confirmar o revertir. Las claves deben ser idénticas en todos los servicios que escriben la misma invariante.

### 23.2 Reserva sin solape

Dentro de la transacción, después de bloquear el espacio:

```sql
SELECT r.id_reserva
FROM "ReservaEspacio" r
WHERE r.id_espacio = :space_id
  AND r.id_estado_reserva IN ('ER01', 'ER03', 'ER04')
  AND r.fecha_hora_inicio < :ends_at
  AND r.fecha_hora_fin > :starts_at
LIMIT 1;
```

Si existe una fila se devuelve `RESERVATION_OVERLAP`. Si no existe se inserta. Con el bloqueo, la segunda transacción espera y vuelve a evaluar datos ya confirmados por la primera.

### 23.3 Límite de préstamos

Después de bloquear el usuario y el objeto:

```sql
SELECT COUNT(*)
FROM "Prestamo" p
WHERE p.id_usuario_solicitante = :borrower_id
  AND p.id_estado_prestamo = 'EP02'
  AND p.devolucion_real IS NULL;
```

El resultado debe ser menor que tres antes de insertar. También se verifica que no exista otro préstamo abierto para el objeto. Devoluciones y cancelaciones usan los mismos bloqueos y orden.

### 23.4 Otras invariantes

- Un invitado por anfitrión: bloquear `host:{userId}` y comprobar visitas `Pendiente` o `En curso`.
- Uno o dos administradores: bloquear `group:{groupId}` y contar administradores vigentes antes de altas, bajas o cambios de rol.
- Una membresía activa: bloquear `membership:{userId}` y comprobar todas las membresías no cerradas.
- QR de un solo uso: reservar el hash de credencial de forma atómica y luego bloquear el sujeto antes de modificar el acceso.
- Idempotencia: reclamar la clave antes del efecto y asociar respuesta y hash del cuerpo en la misma unidad de trabajo.

### 23.5 Nivel de aislamiento

`READ COMMITTED` más los bloqueos explícitos es suficiente para las invariantes descritas si todas las escrituras respetan el protocolo. `SERIALIZABLE` es una alternativa, pero exige reintentos por serialización y no elimina la necesidad de pruebas concurrentes.

Una restricción `EXCLUDE` con `btree_gist` puede añadirse después como defensa en profundidad. No es requisito para iniciar y no se modifica directamente el SQL histórico.

## 24. Faltantes y refuerzos justificados

Los archivos de `avance_2` permanecen intactos. Cualquier cambio se implementa en migraciones nuevas de `coworking-api` o `coworking-sql`, nunca sobrescribiendo la entrega histórica.

| Faltante | Solución inicial sin alterar tablas | Cuándo proponer migración |
|---|---|---|
| Rol de recepción | Añadir `R06` al catálogo como dato, no como tabla | Antes de crear el primer usuario de recepción |
| Sesiones y cambio obligatorio de contraseña | Redis con claves y expiración | Si no se adopta Redis o se requiere auditoría relacional |
| Pases, QR de un solo uso e idempotencia | Redis con hash, TTL y operaciones atómicas | Si se exige persistencia SQL o despliegue sin Redis |
| Motivo de reserva e invitación | Auditoría estructurada asociada al recurso | Si deben consultarse como atributos permanentes |
| Vigencia de invitación | Registro del pase con TTL | Si debe reportarse históricamente |
| Auditoría técnica | Logs estructurados append-only con `requestId` | Si supervisor necesita búsqueda SQL de todas las mutaciones |
| FK ausentes en `HistoricoMembresia` | Validación en servicio | Refuerzo recomendado: FK a `Usuario`, `GrupoTrabajo` y `Rol` |
| Defensa de solapamientos fuera de API | Bloqueos y transacciones | `EXCLUDE` recomendado cuando se permita extensión `btree_gist` |
| Contraseña inicial predecible histórica | Contraseña temporal aleatoria | No requiere cambiar tablas |
| Nombre `totp_secret` | Conservado y nunca expuesto; no tiene semántica TOTP | Renombrarlo solo si se decide romper compatibilidad física |

Las semillas históricas contienen datos destinados a pruebas de SQL, no un estado operativo coherente garantizado. Backend debe usar fixtures propios y no importarlas como producción sin validar préstamos duplicados, usuarios inactivos y accesos abiertos.

## 25. Pruebas obligatorias

### 25.1 Contrato

1. Validar el OpenAPI con Redocly.
2. Probar que cada ruta implementada tiene `operationId` estable y schemas compatibles.
3. Verificar respuestas exitosas y `application/problem+json`.
4. Comprobar que ninguna respuesta serializa contraseña, `totp_secret`, pase, QR o cookie.
5. Probar paginación, filtros, `X-Request-Id` e idempotencia.

### 25.2 Autorización

1. Ejecutar cada endpoint sin autenticación, con rol insuficiente y con alcance de grupo incorrecto.
2. Verificar que `GROUP_ADMIN` no accede a administración global ni a otro grupo.
3. Verificar que `SUPERVISOR` y `AUDITOR` no pueden mutar.
4. Verificar que recepción no administra inventario ni amonestaciones.
5. Verificar que un pase de invitado solo accede a su propio recurso.
6. Verificar `PASSWORD_CHANGE_REQUIRED`, CSRF y revocación de sesiones.

### 25.3 Reglas e integración

Las pruebas de integración usan PostgreSQL real, no SQLite.

- Tres préstamos abiertos permitidos y el cuarto rechazado.
- Los préstamos atrasados siguen contando en el límite.
- Préstamo externo permitido o rechazado según el objeto.
- Reservas contiguas permitidas y solapadas rechazadas.
- Pendientes también bloquean horario.
- Devolución dañada actualiza préstamo, objeto, historial e incidente en una transacción.
- Una falla intermedia revierte todos los efectos.
- Una segunda membresía activa se rechaza.
- Un grupo admite dos administradores y rechaza el tercero.
- No se puede retirar al último administrador.
- Una segunda invitación abierta se rechaza.
- Invitado sin anfitrión válido no ingresa.
- La falta del invitado se asigna al anfitrión histórico.

### 25.4 Concurrencia real

Cada prueba lanza operaciones simultáneas y verifica el resultado final, no solo respuestas aisladas:

1. Veinte solicitudes para el mismo espacio e intervalo: exactamente una crea la reserva.
2. Varias solicitudes simultáneas del mismo usuario: nunca supera tres préstamos.
3. Dos solicitudes por el mismo objeto: solo una queda activa.
4. Dos invitaciones simultáneas del mismo anfitrión: solo una queda abierta.
5. Altas o cambios simultáneos de administradores: nunca hay más de dos ni menos de uno en un grupo activo.
6. Dos lecturas del mismo QR: solo una produce el acceso.
7. Repetición concurrente con una clave de idempotencia: un solo efecto y respuestas compatibles.

### 25.5 QR y acceso

- QR inválido, vencido y reutilizado.
- Entrada duplicada y salida sin entrada.
- Salida permitida con sanción y con pase vencido.
- Ingreso bloqueado por `NOAUT` activa.
- Invitación vencida no permite entrada, pero una visita iniciada conserva su salida.
- El QR no contiene PII legible ni utiliza TOTP.

### 25.6 Reportes

Se validan las diez preguntas con un dataset pequeño de resultado conocido, especialmente:

- Administradores por fecha y no solo actuales.
- Presencia que cubre toda la ventana aunque entrada y salida estén fuera.
- Invitados únicos frente a total de ingresos.
- Porcentaje externo por objetos distintos y grupo histórico.
- Amonestación pagada o vencida que ya no bloquea.
- Conflictos devueltos como colección vacía cuando no existen.

## 26. Plan de implementación para dos desarrolladores

### 26.1 Fundación compartida

1. Crear configuración, conexión PostgreSQL, modelos base, health, errores y `requestId`.
2. Incorporar este contrato y configurar pruebas de contrato en CI.
3. Acordar almacén de sesiones/QR/idempotencia antes de implementar autenticación.
4. Cargar el esquema histórico en una base nueva y preparar fixtures propios.
5. Configurar Alembic para cambios nuevos, sin reescribir el SQL de referencia.

### 26.2 Carril A — identidad y acceso

1. Sesiones, login, CSRF y contraseñas.
2. Usuarios, grupos, membresías y administradores históricos.
3. Invitaciones, pases de invitado y autoservicio.
4. Credenciales QR, escaneo, acceso manual y ocupación.
5. Pruebas de autorización y concurrencia de membresías/invitaciones/QR.

### 26.3 Carril B — operación e inventario

1. Espacios y disponibilidad.
2. Reservas, revisión, cancelación y concurrencia.
3. Categorías, objetos e historial.
4. Préstamos, devoluciones y límite concurrente.
5. Incidentes, amonestaciones y reportes operativos.

### 26.4 Integración

1. Ambos carriles usan las mismas dependencias de actor, membresía, sanción, errores e idempotencia.
2. Integrar bloqueos de préstamos antes de combinar devoluciones con incidentes.
3. Integrar responsabilidad de invitados después de que acceso e incidentes compartan `Visita`.
4. Ejecutar todas las pruebas de concurrencia y las diez consultas en CI.
5. Hacer PR pequeñas por vertical, con una revisión de la otra persona; no esperar a una rama única con todo el backend.

## 27. Criterios de terminado de la versión 1

- Todas las rutas implementadas coinciden con el OpenAPI.
- No existen endpoints públicos de tablas, búsqueda SQL genérica ni registro abierto.
- Las reglas de tres préstamos, un invitado, uno o dos líderes y no solapamiento resisten pruebas concurrentes.
- Las amonestaciones bloquean exactamente las operaciones definidas y cesan al vencer, saldarse o anularse.
- Los QR caducan, son opacos, no contienen PII y no pueden reutilizarse.
- Toda salida abierta puede registrarse incluso si el ingreso posterior estaría bloqueado.
- Los históricos permiten reconstruir administradores, estados y responsables.
- Las diez preguntas tienen endpoints y pruebas con resultados conocidos.
- Los secretos están fuera del código y los logs no contienen credenciales.
- Las migraciones son nuevas, reversibles y no alteran los archivos históricos de `avance_2`.
- Lint, pruebas unitarias, integración, contrato y concurrencia pasan en CI.

## 28. Decisiones de esta versión que conviene ratificar antes de codificar

No bloquean la lectura ni la preparación, pero deben revisarse en la primera reunión backend:

1. Toda cuenta se limita inicialmente a una membresía activa porque el SQL no distingue estudiantes de otro personal.
2. Toda reserva comienza pendiente y requiere revisión de admin global; no se confirma automáticamente.
3. Recepción se representa añadiendo `R06` al catálogo existente.
4. `NOAUT` es el tipo que además bloquea el ingreso propio; las demás amonestaciones activas aplican los tres bloqueos generales.
5. No se exige que el anfitrión esté físicamente dentro para que ingrese su invitado.
6. Se permiten amonestaciones indefinidas con `sanctionEndsAt: null`.
7. Redis es la forma sugerida de evitar nuevas tablas para sesiones, QR e idempotencia; usar PostgreSQL requiere aprobar sus tablas adicionales.
8. Los motivos de reserva e invitación se conservan inicialmente en auditoría porque el modelo físico no tiene esas columnas.

Si una decisión cambia, se actualizan este documento, OpenAPI, pruebas y matriz de permisos antes de modificar la implementación.
