from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import Depends, FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from proyectobackend.database.init_db import init_db
from proyectobackend.domain.errores import ErrorAplicacion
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


HTTP_STATUS_BY_ERROR_CODE = {
    "INVALID_REPAIR_DATE": status.HTTP_400_BAD_REQUEST,
    "CLIENT_NOT_FOUND": status.HTTP_404_NOT_FOUND,
    "VEHICLE_NOT_FOUND": status.HTTP_404_NOT_FOUND,
    "WORK_ORDER_NOT_FOUND": status.HTTP_404_NOT_FOUND,
    "REPAIR_NOT_FOUND": status.HTTP_404_NOT_FOUND,
    "CLIENT_EMAIL_ALREADY_EXISTS": status.HTTP_409_CONFLICT,
    "CLIENT_HAS_VEHICLES": status.HTTP_409_CONFLICT,
    "VEHICLE_LICENSE_PLATE_ALREADY_EXISTS": status.HTTP_409_CONFLICT,
    "VEHICLE_HAS_WORK_ORDERS": status.HTTP_409_CONFLICT,
    "INVALID_WORK_ORDER_STATE": status.HTTP_409_CONFLICT,
    "WORK_ORDER_CONCURRENT_UPDATE": status.HTTP_409_CONFLICT,
    "USER_EMAIL_ALREADY_EXISTS": status.HTTP_409_CONFLICT,
    "INVALID_CREDENTIALS": status.HTTP_401_UNAUTHORIZED,
    "INVALID_ACCESS_TOKEN": status.HTTP_401_UNAUTHORIZED,
    "INVALID_REFRESH_TOKEN": status.HTTP_401_UNAUTHORIZED,
    "FORBIDDEN": status.HTTP_403_FORBIDDEN,
}

HTTP_ERROR_DEFAULTS = {
    status.HTTP_400_BAD_REQUEST: ("BAD_REQUEST", "La solicitud no es válida"),
    status.HTTP_401_UNAUTHORIZED: ("UNAUTHORIZED", "Acceso bloqueado"),
    status.HTTP_403_FORBIDDEN: ("FORBIDDEN", "Acceso bloqueado"),
    status.HTTP_404_NOT_FOUND: ("NOT_FOUND", "Recurso no encontrado"),
    status.HTTP_405_METHOD_NOT_ALLOWED: (
        "METHOD_NOT_ALLOWED",
        "Método no permitido",
    ),
    status.HTTP_409_CONFLICT: ("CONFLICT", "Conflicto con datos existentes"),
    status.HTTP_422_UNPROCESSABLE_CONTENT: (
        "VALIDATION_ERROR",
        "Los datos de la solicitud no son válidos",
    ),
}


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
    expose_headers=["X-CSRF-Token"],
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
    code, message = HTTP_ERROR_DEFAULTS.get(
        exc.status_code, ("HTTP_ERROR", "No fue posible procesar la solicitud")
    )
    details = []

    if isinstance(exc.detail, dict):
        code = exc.detail.get("code", code)
        message = exc.detail.get("message", message)
        received = exc.detail.get("details", [])
        if isinstance(received, list):
            details = [
                {key: detalle[key] for key in ("loc", "type", "msg") if key in detalle}
                for detalle in received
                if isinstance(detalle, dict)
            ]

    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=ErrorDetail(code=code, message=message, details=details)
        ).model_dump(),
        headers=exc.headers,
    )


@app.exception_handler(ErrorAplicacion)
async def application_error_handler(request: Request, exc: ErrorAplicacion):
    status_code = HTTP_STATUS_BY_ERROR_CODE.get(exc.code, status.HTTP_400_BAD_REQUEST)
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(
            error=ErrorDetail(code=exc.code, message=exc.message)
        ).model_dump(),
        headers=exc.headers,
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


app.mount(
    "/panel",
    StaticFiles(directory=Path(__file__).parent / "static", html=True),
    name="panel",
)
