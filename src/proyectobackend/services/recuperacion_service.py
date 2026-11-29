from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import logging
import os
import smtplib
import ssl
from urllib.parse import urlsplit
from uuid import uuid4

import jwt

from proyectobackend.repositories.recuperacion_repository import RecuperacionRepository


def configuracion_correo():
    clave = os.getenv("RESET_JWT_SECRET", "")
    host = os.getenv("RESET_SMTP_HOST")
    if len(clave.encode()) < 32 or clave == os.getenv("JWT_SECRET_KEY") or not host:
        raise RuntimeError(
            "Configure el correo y una clave exclusiva para recuperación"
        )
    enlace = os.getenv("RESET_PUBLIC_URL", "http://localhost:8000").rstrip("/")
    url = urlsplit(enlace)
    local = url.hostname in {"localhost", "127.0.0.1", "::1"}
    if (
        not url.hostname
        or url.username
        or url.password
        or url.query
        or url.fragment
        or not (url.scheme == "https" or (local and url.scheme == "http"))
    ):
        raise RuntimeError("Configure la URL pública HTTPS de la API")
    return clave, host, enlace + "/docs"


def enviar_permiso(host, destino, token, enlace):
    mensaje = EmailMessage()
    mensaje["From"] = os.getenv("RESET_SMTP_FROM") or "taller@localhost"
    mensaje["To"] = destino
    mensaje["Subject"] = "Recuperación de acceso al taller"
    mensaje.set_content(
        f"Abre {enlace} y selecciona POST /auth/restablecer. "
        f"Envía tu nueva contraseña y el siguiente código antes de diez minutos:\n\n{token}"
    )
    with smtplib.SMTP(
        host, int(os.getenv("RESET_SMTP_PORT") or 587), timeout=8
    ) as smtp:
        if os.getenv("RESET_SMTP_TLS", "true").lower() != "false":
            smtp.starttls(context=ssl.create_default_context())
        if usuario := os.getenv("RESET_SMTP_USER"):
            smtp.login(usuario, os.environ["RESET_SMTP_PASSWORD"])
        smtp.send_message(mensaje)


def solicitar(email, clave, host, enlace):
    ahora = datetime.now(timezone.utc)
    jti = str(uuid4())
    usuario_id = RecuperacionRepository().emitir(email, jti, ahora)
    if usuario_id is None:
        return
    token = jwt.encode(
        {
            "sub": str(usuario_id),
            "jti": jti,
            "aud": "restablecer",
            "iat": ahora,
            "exp": ahora + timedelta(minutes=10),
        },
        clave,
        algorithm="HS256",
    )
    try:
        enviar_permiso(host, email, token, enlace)
    except (OSError, smtplib.SMTPException):
        logging.getLogger(__name__).error(
            "Falló la entrega de un correo de recuperación"
        )


def restablecer(token, password, clave, hasher):
    try:
        claims = jwt.decode(
            token,
            clave,
            algorithms=["HS256"],
            audience="restablecer",
            options={"require": ["sub", "jti", "aud", "iat", "exp"]},
        )
        usuario_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        return False
    return RecuperacionRepository().consumir(
        usuario_id, claims["jti"], hasher.hashear(password), datetime.now(timezone.utc)
    )
