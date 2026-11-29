from contextlib import asynccontextmanager
import os

from fastapi import Depends, FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from proyectobackend.database.init_db import init_db
from proyectobackend.security.http_config import ConfiguracionHTTP
from proyectobackend.routers.recuperacion import router as recuperacion_router
from proyectobackend.routers.auth import router as auth_router
from proyectobackend.routers.auth_dependencies import (
    autorizar_negocio,
    get_jwt_service,
    get_password_hasher,
    get_usuario_repository,
)
from proyectobackend.services.auth_service import AuthService
from proyectobackend.routers.clientes import router as clientes_router
from proyectobackend.routers.vehiculos import router as vehiculos_router
from proyectobackend.routers.reparaciones import router as reparaciones_router
from proyectobackend.routers.orden_trabajo_routers import (
    router as orden_trabajo_router,
)
from proyectobackend.schemas.error import ErrorDetail, ErrorResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_jwt_service()
    init_db()
    admin_password = os.getenv("ADMIN_PASSWORD", "")
    if admin_password:
        AuthService(
            get_usuario_repository(), get_password_hasher(), get_jwt_service()
        ).asegurar_admin(
            os.getenv("ADMIN_EMAIL", ""),
            admin_password,
        )
    yield


app = FastAPI(
    title="API Taller Mecánico",
    version="1.0.0",
    lifespan=lifespan,
    description=(
        "Registra un operador y usa el access_token de POST /auth/login en **Authorize**. "
        "GET /auth/me y las operaciones del taller requieren Bearer. DELETE requiere administrador. "
        "Para recorrer el taller, crea un cliente, usa su id como cliente_id del vehículo, "
        "su id como vehiculo_id de la orden y el id de la orden como orden_trabajo_id "
        "de la reparación. Los listados permiten recuperar esos identificadores. "
        "El transporte JSON de sesiones usa refresh_token en el cuerpo. Para el transporte "
        "de navegador, envía X-Session-Transport: cookie desde un origen permitido; "
        "la renovación y el cierre requieren X-CSRF-Token."
    ),
)
http_config = ConfiguracionHTTP.desde_entorno()
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(http_config.origenes_permitidos),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-CSRF-Token",
        "X-Session-Transport",
    ],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    respuesta = ErrorResponse(
        error=ErrorDetail(
            code="VALIDATION_ERROR",
            message="Los datos de la solicitud no son válidos",
            details=jsonable_encoder(
                [
                    {
                        clave: error[clave]
                        for clave in ("loc", "type", "msg")
                        if clave in error
                    }
                    for error in exc.errors()
                ]
            ),
        )
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=respuesta.model_dump(),
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.detail},
            headers=exc.headers,
        )
    return JSONResponse(
        status_code=exc.status_code, content={"detail": exc.detail}, headers=exc.headers
    )


app.include_router(auth_router)
app.include_router(recuperacion_router)
for router in (
    clientes_router,
    vehiculos_router,
    reparaciones_router,
    orden_trabajo_router,
):
    app.include_router(
        router,
        dependencies=[Depends(autorizar_negocio)],
        responses={
            401: {
                "model": ErrorResponse,
                "description": "Bearer ausente, vencido o revocado.",
            },
        },
    )


@app.get("/")
def root():
    return {"mensaje": "API Taller Mecánico funcionando"}
