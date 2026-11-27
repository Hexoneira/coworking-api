from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import AppException
from app.core.response import error_response
from app.db.init import ensure_compat
from app.modules.auth.router import router as auth_router
from app.modules.users.router import router as users_router
from app.modules.loans.router import router as loans_router
from app.modules.reservations.router import router as reservations_router
from app.modules.visits.router import router as visits_router
from app.modules.incidents.router import router as incidents_router

app = FastAPI(title="Coworking API")


@app.on_event("startup")
def on_startup():
    try:
        ensure_compat()
    except Exception:
        # DB may not be ready in local tooling contexts; compose startup handles order.
        pass


@app.exception_handler(AppException)
async def app_exception_handler(_: Request, exc: AppException):
    return JSONResponse(status_code=exc.status_code, content=error_response(exc.message, exc.error_code, **exc.extra))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content=error_response("Solicitud inválida", "VALIDATION_ERROR", details=exc.errors()))


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(auth_router)
app.include_router(users_router)
app.include_router(loans_router)
app.include_router(reservations_router)
app.include_router(visits_router)
app.include_router(incidents_router)
