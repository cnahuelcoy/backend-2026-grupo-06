from secrets import compare_digest, token_urlsafe

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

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
from proyectobackend.security.http_config import ConfiguracionHTTP
from proyectobackend.services.auth_service import AuthService, CredencialesInvalidas


router = APIRouter(
    prefix="/auth", tags=["Autenticación"], responses={422: {"model": ErrorResponse}}
)


def _usar_transporte_cookie(request: Request) -> bool:
    transporte = request.headers.get("X-Session-Transport", "json").lower()
    if transporte not in {"json", "cookie"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_SESSION_TRANSPORT",
                "message": "Transporte de sesión no válido",
                "details": [],
            },
        )
    return transporte == "cookie"


def _csrf_error(code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"code": code, "message": message, "details": []},
    )


def _validar_origen(request: Request, config: ConfiguracionHTTP) -> str:
    origin = request.headers.get("origin")
    if origin is None or origin not in config.origenes_permitidos:
        raise _csrf_error("INVALID_ORIGIN", "Origen no permitido")
    return origin


def _validar_origen_y_csrf(request: Request, config: ConfiguracionHTTP) -> str:
    _validar_origen(request, config)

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
    response_model_exclude_none=True,
    summary="Iniciar sesión",
    description="Valida credenciales y emite un access JWT de corta duración. Cinco fallos bloquean el acceso durante 15 minutos; el error es genérico.",
    responses={401: {"model": ErrorResponse}},
)
def login(
    datos: UsuarioLogin,
    request: Request,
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
    _no_almacenar(response)
    if _usar_transporte_cookie(request):
        config = ConfiguracionHTTP.desde_entorno()
        _validar_origen(request, config)
        _establecer_cookies(response, refresh, config)
        return TokenResponse(access_token=token)
    return TokenResponse(access_token=token, refresh_token=refresh)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    response_model_exclude_none=True,
    summary="Renovar sesión",
    description="Canjea la cookie HttpOnly de refresh una sola vez. Reutilizarla revoca su familia.",
    responses={401: {"model": ErrorResponse}},
)
def renovar(
    request: Request,
    response: Response,
    servicio: AuthService = Depends(get_auth_service),
    datos: RefreshRequest | None = None,
):
    usar_cookie = _usar_transporte_cookie(request)
    if usar_cookie:
        config = ConfiguracionHTTP.desde_entorno()
        _validar_origen_y_csrf(request, config)
        refresh = request.cookies.get(config.cookie_refresh_nombre)
    else:
        refresh = datos.refresh_token.get_secret_value() if datos else None
    if not refresh:
        raise HTTPException(
            status_code=(
                status.HTTP_401_UNAUTHORIZED
                if usar_cookie
                else status.HTTP_422_UNPROCESSABLE_ENTITY
            ),
            detail={
                "code": (
                    "INVALID_REFRESH_TOKEN" if usar_cookie else "VALIDATION_ERROR"
                ),
                "message": (
                    "Acceso bloqueado"
                    if usar_cookie
                    else "Los datos de la solicitud no son válidos"
                ),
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
    _no_almacenar(response)
    if usar_cookie:
        _establecer_cookies(response, refresh, config)
        return TokenResponse(access_token=access)
    return TokenResponse(access_token=access, refresh_token=refresh)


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
    datos: RefreshRequest | None = None,
):
    usar_cookie = _usar_transporte_cookie(request)
    if usar_cookie:
        config = ConfiguracionHTTP.desde_entorno()
        _validar_origen_y_csrf(request, config)
        refresh = request.cookies.get(config.cookie_refresh_nombre)
        if refresh:
            servicio.cerrar_sesion(refresh)
        _borrar_cookies(response, config)
    elif datos:
        servicio.cerrar_sesion(datos.refresh_token.get_secret_value())
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Los datos de la solicitud no son válidos",
                "details": [],
            },
        )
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
