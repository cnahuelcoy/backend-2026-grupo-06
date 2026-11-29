from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from proyectobackend.routers.auth_dependencies import get_password_hasher
from proyectobackend.schemas.autenticacion import IdentificadorUsuario
from proyectobackend.schemas.error import ErrorResponse
from proyectobackend.services import recuperacion_service as servicio

router = APIRouter(
    prefix="/auth",
    tags=["Autenticación"],
    responses={422: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)


class NuevaClave(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: SecretStr = Field(min_length=1, max_length=2048)
    password: SecretStr = Field(min_length=12, max_length=128)


def configuracion():
    try:
        return servicio.configuracion_correo()
    except RuntimeError:
        raise HTTPException(
            503,
            detail={
                "code": "RESET_UNAVAILABLE",
                "message": "Recuperación no disponible",
                "details": [],
            },
        ) from None


@router.post(
    "/recuperacion",
    status_code=202,
    summary="Solicitar recuperación",
    description="Ruta pública. Si la cuenta puede recuperar acceso, envía un código por correo. La respuesta es idéntica para cualquier dirección válida.",
)
def solicitar(
    datos: IdentificadorUsuario, tareas: BackgroundTasks, config=Depends(configuracion)
):
    tareas.add_task(servicio.solicitar, datos.email, *config)
    return {"mensaje": "Si corresponde, recibirás instrucciones por correo."}


@router.post(
    "/restablecer",
    status_code=204,
    responses={400: {"model": ErrorResponse}},
    summary="Restablecer la contraseña",
    description="Ruta pública. Envía el código recibido por correo y una nueva contraseña de 12 a 128 caracteres. Invalida las sesiones anteriores y requiere iniciar sesión.",
)
def restablecer(
    datos: NuevaClave,
    config=Depends(configuracion),
    hasher=Depends(get_password_hasher),
):
    if not servicio.restablecer(
        datos.token.get_secret_value(),
        datos.password.get_secret_value(),
        config[0],
        hasher,
    ):
        raise HTTPException(
            400,
            detail={
                "code": "INVALID_RESET_TOKEN",
                "message": "Código inválido o vencido",
                "details": [],
            },
        )
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
