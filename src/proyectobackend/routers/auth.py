from secrets import compare_digest, token_urlsafe

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from proyectobackend.domain.usuario import EmailUsuarioDuplicado, Usuario
from proyectobackend.routers.auth_dependencies import (
    get_auth_service,
    get_usuario_actual,
)
from proyectobackend.schemas.autenticacion import (
    TokenResponse,
    UsuarioLogin,
    UsuarioRegistro,
    UsuarioResponse,
)
from proyectobackend.schemas.error import ErrorResponse
from proyectobackend.security.http_config import ConfiguracionHTTP
from proyectobackend.services.auth_service import AuthService, CredencialesInvalidas


router = APIRouter(
    prefix="/auth", tags=["Autenticación"], responses={422: {"model": ErrorResponse}}
)


def _csrf_error(code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"code": code, "message": message, "details": []},
    )


def _validar_origen_y_csrf(request: Request, config: ConfiguracionHTTP) -> str:
    origin = request.headers.get("origin")
    if origin is None or origin not in config.origenes_permitidos:
        raise _csrf_error("INVALID_ORIGIN", "Origen no permitido")

    csrf_cookie = request.cookies.get(config.cookie_csrf_nombre)
    csrf_header = request.headers.get("X-CSRF-Token")
    if (
        not csrf_cookie
        or not csrf_header
        or not compare_digest(csrf_cookie, csrf_header)
    ):
        raise _csrf_error("CSRF_VALIDATION_FAILED", "Solicitud no autorizada")

    return csrf_cookie


def _establecer_cookies(response: Response, refresh: str, config: ConfiguracionHTTP):
    common = {
        "max_age": config.cookie_max_age,
        "path": config.cookie_path,
        "secure": config.cookie_refresh_segura,
        "samesite": config.cookie_samesite,
    }
    response.set_cookie(
        config.cookie_refresh_nombre,
        refresh,
        httponly=True,
        **common,
    )
    response.set_cookie(
        config.cookie_csrf_nombre,
        token_urlsafe(32),
        httponly=False,
        **common,
    )


def _borrar_cookies(response: Response, config: ConfiguracionHTTP):
    common = {
        "path": config.cookie_path,
        "secure": config.cookie_refresh_segura,
        "samesite": config.cookie_samesite,
    }
    response.delete_cookie(
        config.cookie_refresh_nombre,
        httponly=True,
        **common,
    )
    response.delete_cookie(
        config.cookie_csrf_nombre,
        httponly=False,
        **common,
    )


def _no_almacenar(response: Response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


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
    config = ConfiguracionHTTP.desde_entorno()
    _establecer_cookies(response, refresh, config)
    _no_almacenar(response)
    return TokenResponse(access_token=token)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Renovar sesión",
    description="Canjea la cookie HttpOnly de refresh una sola vez. Reutilizarla revoca su familia.",
    responses={401: {"model": ErrorResponse}},
)
def renovar(
    request: Request,
    response: Response,
    servicio: AuthService = Depends(get_auth_service),
):
    config = ConfiguracionHTTP.desde_entorno()
    _validar_origen_y_csrf(request, config)
    refresh = request.cookies.get(config.cookie_refresh_nombre)
    if not refresh:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "INVALID_REFRESH_TOKEN",
                "message": "Acceso bloqueado",
                "details": [],
            },
        )
    try:
        access, refresh = servicio.renovar(refresh)
    except CredencialesInvalidas:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "INVALID_REFRESH_TOKEN",
                "message": "Acceso bloqueado",
                "details": [],
            },
        ) from None
    _establecer_cookies(response, refresh, config)
    _no_almacenar(response)
    return TokenResponse(access_token=access)


@router.post(
    "/logout",
    status_code=204,
    summary="Cerrar sesión",
    description="Valida origen y CSRF, revoca la familia del refresh en cookie y la elimina. El access conserva su vencimiento.",
)
def cerrar(
    request: Request,
    response: Response,
    servicio: AuthService = Depends(get_auth_service),
):
    config = ConfiguracionHTTP.desde_entorno()
    _validar_origen_y_csrf(request, config)
    refresh = request.cookies.get(config.cookie_refresh_nombre)
    if refresh:
        servicio.cerrar_sesion(refresh)
    _borrar_cookies(response, config)
    _no_almacenar(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get(
    "/me",
    response_model=UsuarioResponse,
    summary="Consultar mi cuenta",
    description="Devuelve la identidad del Bearer validado. Rechaza cuentas inactivas y versiones de token revocadas.",
    responses={401: {"model": ErrorResponse}},
)
def me(usuario: Usuario = Depends(get_usuario_actual)):
    return usuario
