
import os
import smtplib
import ssl
from email.message import EmailMessage


class CorreoService:

    def enviar_recuperacion(
        self, destinatario: str, token: str
    ) -> None:

        host = os.getenv("SMTP_HOST")
        puerto = int(os.getenv("SMTP_PORT", "587"))
        usuario = os.getenv("SMTP_USER")
        password = os.getenv("SMTP_PASSWORD")
        remitente = os.getenv("SMTP_FROM", usuario)

        if not all((host, usuario, password, remitente)):
            raise RuntimeError("Configuración SMTP incompleta")

        mensaje = EmailMessage()
        mensaje["Subject"] = "Recuperación de contraseña"
        mensaje["From"] = remitente
        mensaje["To"] = destinatario

        mensaje.set_content(
            "Has solicitado recuperar tu contraseña.\n\n"
            f"Token de recuperación: {token}\n\n"
            "Este token vence en 15 minutos "
            "y solamente puede utilizarse una vez.\n\n"
            "Si no solicitaste este cambio, ignora este correo."
        )

        with smtplib.SMTP(host, puerto, timeout=10) as servidor:
            servidor.starttls(context=ssl.create_default_context())
            servidor.login(usuario, password)
            servidor.send_message(mensaje)
