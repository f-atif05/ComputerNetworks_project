"""FastAPI app: routers, one consistent JSON format, 422 -> 400 handler."""
import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import Base, SessionLocal, engine
from app.routers import admin, auth, complaints, department, system
from app.routing import seed_departments
from app.security import purge_expired

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
    force=True,
)
log = logging.getLogger("silentbox")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Never crash if PostgreSQL is down: /health must be able to report database=false.
    try:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed_departments(db)
            purge_expired(db)
    except Exception as exc:  # noqa: BLE001
        log.warning("Startup DB init skipped: %s", exc.__class__.__name__)
    yield


app = FastAPI(title="Silent Box API", version="1.0", lifespan=lifespan)


# ---- one JSON format for every response -------------------------------------
# success: {"success": true,  "message": "...", "data": ...}
# error:   {"success": false, "message": "...", "data": null, "errors": [...]}
def error_response(status: int, message: str, errors=None, headers=None) -> JSONResponse:
    body = {"success": False, "message": message, "data": None, "errors": errors or []}
    return JSONResponse(status_code=status, content=jsonable_encoder(body), headers=headers)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    # FastAPI's default is 422; the project wants 400.
    errors = [
        {"field": ".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]), "message": e["msg"]}
        for e in exc.errors()
    ]
    return error_response(400, "Validation failed", errors)


@app.exception_handler(StarletteHTTPException)
async def http_handler(request: Request, exc: StarletteHTTPException):
    return error_response(exc.status_code, str(exc.detail), headers=getattr(exc, "headers", None))


@app.exception_handler(Exception)
async def unhandled_handler(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return error_response(500, "Internal server error")


PREFIX = "/api/v1"
for module in (system, auth, complaints, department, admin):
    app.include_router(module.router, prefix=PREFIX)