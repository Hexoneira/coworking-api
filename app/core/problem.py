from __future__ import annotations

from typing import Any
from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.request_context import get_request_id


PROBLEM_MEDIA_TYPE = "application/problem+json"

ERROR_TYPES: dict[str, str] = {
    "VALIDATION_ERROR": "https://coworking-ud.local/errors/validation-error",
    "AUTHENTICATION_REQUIRED": "https://coworking-ud.local/errors/authentication-required",
    "INVALID_CREDENTIALS": "https://coworking-ud.local/errors/invalid-credentials",
    "ACCOUNT_INACTIVE": "https://coworking-ud.local/errors/account-inactive",
    "PASSWORD_CHANGE_REQUIRED": "https://coworking-ud.local/errors/password-change-required",
    "CSRF_VALIDATION_FAILED": "https://coworking-ud.local/errors/csrf-validation-failed",
    "FORBIDDEN": "https://coworking-ud.local/errors/forbidden",
    "NOT_FOUND": "https://coworking-ud.local/errors/not-found",
    "CONFLICT": "https://coworking-ud.local/errors/conflict",
    "IDEMPOTENCY_KEY_REUSED": "https://coworking-ud.local/errors/idempotency-key-reused",
    "INTERNAL_SERVER_ERROR": "https://coworking-ud.local/errors/internal-server-error",
}


def problem_response(
    *,
    status: int,
    title: str,
    detail: str,
    code: str,
    request: Request | None = None,
    instance: str | None = None,
    errors: list[dict[str, Any]] | None = None,
    type_: str | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    req_id = get_request_id(request)
    body = {
        "type": type_ or ERROR_TYPES.get(code, f"https://coworking-ud.local/errors/{code.lower().replace('_', '-')}"),
        "title": title,
        "status": status,
        "detail": detail,
        "instance": instance or (str(request.url.path) if request else "/"),
        "code": code,
        "requestId": req_id,
        "errors": errors or [],
    }
    final_headers = {"X-Request-Id": req_id}
    if headers:
        final_headers.update(headers)
    return JSONResponse(status_code=status, content=body, media_type=PROBLEM_MEDIA_TYPE, headers=final_headers)


class AppError(Exception):
    def __init__(
        self,
        status: int,
        title: str,
        detail: str,
        code: str,
        *,
        errors: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
    ):
        self.status = status
        self.title = title
        self.detail = detail
        self.code = code
        self.errors = errors or []
        self.headers = headers or {}
        super().__init__(detail)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return problem_response(
        status=exc.status,
        title=exc.title,
        detail=exc.detail,
        code=exc.code,
        request=request,
        errors=exc.errors,
        headers=exc.headers,
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    status = exc.status_code
    if status == 404:
        return problem_response(status=404, title="Not Found", detail="Recurso no encontrado", code="NOT_FOUND", request=request)
    if status == 405:
        return problem_response(status=405, title="Method Not Allowed", detail="Método no permitido", code="METHOD_NOT_ALLOWED", request=request)
    if status == 401:
        return problem_response(status=401, title="Authentication Required", detail="Autenticación requerida", code="AUTHENTICATION_REQUIRED", request=request)
    if status == 403:
        return problem_response(status=403, title="Forbidden", detail="Acceso denegado", code="FORBIDDEN", request=request)
    detail = exc.detail if isinstance(exc.detail, str) else "Error de solicitud"
    return problem_response(status=status, title="HTTP Error", detail=detail, code="HTTP_ERROR", request=request)


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = []
    for err in exc.errors():
        loc = err.get("loc", [])
        field = ".".join(str(x) for x in loc if x not in {"body", "query", "path", "header", "cookie"})
        errors.append({"field": field or "request", "message": err.get("msg", "Valor inválido")})
    return problem_response(
        status=400,
        title="Validation Error",
        detail="La solicitud contiene datos inválidos",
        code="VALIDATION_ERROR",
        request=request,
        errors=errors,
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return problem_response(
        status=500,
        title="Internal Server Error",
        detail="Error interno del servidor",
        code="INTERNAL_SERVER_ERROR",
        request=request,
    )
