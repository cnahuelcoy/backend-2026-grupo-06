import logging

from proyectobackend.services.correo_service import CorreoService
from proyectobackend.services.auth_service import TokenRecuperacionInvalido

from proyectobackend.schemas.autenticacion import (
    RecuperacionRequest,
    RecuperacionResponse,
    RestablecimientoRequest,
)

from fastapi import APIRouter, Depends, HTTPException, Response, status

from proyectobackend.domain.usuario import EmailUsuarioDuplicado, Usuario
from proyectobackend.routers.auth_dependencies import (
    get_auth_service,
    get_usuario_actual,
)
from proyectobackend.schemas.autenticacion import (
    RefreshRequest,
    TokenResponse,
    UsuarioLogin,
    UsuarioRegistro,
    UsuarioResponse,
)
from proyectobackend.schemas.error import ErrorResponse
from proyectobackend.services.auth_service import AuthService, CredencialesInvalidas


router = APIRouter(
    prefix="/auth", tags=["Autenticación"], responses={422: {"model": ErrorResponse}}
)


@router.post(
    "/registro",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un operador",
    description="Crea una cuenta con correo único y contraseña de 12 a 128 caracteres. No permite elegir privilegios.",
    responses={409: {"model": ErrorResponse}},
)
def registro(datos: UsuarioRegistro, servicio: AuthService = Depends(get_auth_service)):
    try:
        return servicio.registrar(datos)
    except EmailUsuarioDuplicado:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "USER_EMAIL_ALREADY_EXISTS",
                "message": "El identificador ya está registrado",
                "details": [],
            },
        ) from None


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Iniciar sesión",
    description="Valida credenciales y emite un access JWT de corta duración. Cinco fallos bloquean el acceso durante 15 minutos; el error es genérico.",
    responses={401: {"model": ErrorResponse}},
)
def login(
    datos: UsuarioLogin,
    response: Response,
    servicio: AuthService = Depends(get_auth_service),
):
    try:
        token, refresh = servicio.iniciar_sesion(datos)
    except CredencialesInvalidas:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "INVALID_CREDENTIALS",
                "message": "Credenciales incorrectas o cuenta no disponible",
                "details": [],
            },
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return TokenResponse(access_token=token, refresh_token=refresh)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Renovar sesión",
    description="Canjea el refresh una sola vez. Reutilizarlo revoca su familia.",
    responses={401: {"model": ErrorResponse}},
)
def renovar(
    datos: RefreshRequest,
    response: Response,
    servicio: AuthService = Depends(get_auth_service),
):
    try:
        access, refresh = servicio.renovar(datos.refresh_token.get_secret_value())
    except CredencialesInvalidas:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "INVALID_REFRESH_TOKEN",
                "message": "Acceso bloqueado",
                "details": [],
            },
        ) from None
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.post(
    "/logout",
    status_code=204,
    summary="Cerrar sesión",
    description="Revoca la familia del refresh. El access emitido conserva su vencimiento.",
)
def cerrar(datos: RefreshRequest, servicio: AuthService = Depends(get_auth_service)):
    servicio.cerrar_sesion(datos.refresh_token.get_secret_value())
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


@router.get(
    "/me",
    response_model=UsuarioResponse,
    summary="Consultar mi cuenta",
    description="Devuelve la identidad del Bearer validado. Rechaza cuentas inactivas y versiones de token revocadas.",
    responses={401: {"model": ErrorResponse}},
)
def me(usuario: Usuario = Depends(get_usuario_actual)):
    return usuario


@router.post(
    "/recuperacion",
    response_model=RecuperacionResponse,
    status_code=202,
    summary="Solicitar recuperación de contraseña",
)
def solicitar_recuperacion(
    datos: RecuperacionRequest,
    servicio: AuthService = Depends(get_auth_service),
):
    token = servicio.solicitar_recuperacion(datos.email)

    if token is not None:
        try:
            CorreoService().enviar_recuperacion(
                datos.email, token
            )
        except Exception:
            logging.getLogger(__name__).warning(
                "No se pudo enviar el correo de recuperación"
            )

    return RecuperacionResponse(
        mensaje=(
            "Si la cuenta existe, recibirás instrucciones "
            "para recuperar tu contraseña."
        )
    )


@router.post(
    "/restablecer",
    status_code=204,
    summary="Restablecer contraseña",
    responses={400: {"model": ErrorResponse}},
)
def restablecer_password(
    datos: RestablecimientoRequest,
    servicio: AuthService = Depends(get_auth_service),
):
    try:
        servicio.restablecer_password(
            datos.token.get_secret_value(),
            datos.nueva_password.get_secret_value(),
        )
    except TokenRecuperacionInvalido:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_RECOVERY_TOKEN",
                "message": "Token inválido, vencido o utilizado",
                "details": [],
            },
        ) from None

    return Response(
        status_code=204,
        headers={"Cache-Control": "no-store"},
    )
