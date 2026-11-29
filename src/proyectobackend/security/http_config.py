from dataclasses import dataclass
import os
from urllib.parse import urlsplit


@dataclass(frozen=True)
class ConfiguracionHTTP:
    """Opciones de CORS y de transporte para la sesión del navegador."""

    origenes_permitidos: tuple[str, ...]
    cookie_refresh_segura: bool
    cookie_samesite: str
    cookie_refresh_nombre: str = "refresh_token"
    cookie_csrf_nombre: str = "csrf_token"
    cookie_path: str = "/auth"
    cookie_csrf_path: str = "/"
    cookie_max_age: int = 7 * 24 * 60 * 60

    def __post_init__(self):
        if self.cookie_samesite.lower() not in {"lax", "strict", "none"}:
            raise ValueError("REFRESH_COOKIE_SAMESITE debe ser Lax, Strict o None")
        if self.cookie_samesite.lower() == "none" and not self.cookie_refresh_segura:
            raise ValueError("SameSite=None requiere REFRESH_COOKIE_SECURE=true")
        for origen in self.origenes_permitidos:
            parsed = urlsplit(origen)
            try:
                parsed.port
            except ValueError:
                raise ValueError(
                    "API_ALLOWED_ORIGINS debe contener orígenes explícitos"
                ) from None
            if (
                "*" in origen
                or any(caracter.isspace() for caracter in origen)
                or parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError(
                    "API_ALLOWED_ORIGINS debe contener orígenes explícitos"
                )

    @classmethod
    def desde_entorno(cls):
        secure_value = os.getenv("REFRESH_COOKIE_SECURE", "false").strip().lower()
        if secure_value not in {"true", "false"}:
            raise ValueError("REFRESH_COOKIE_SECURE debe ser true o false")

        origins = tuple(
            origin.strip()
            for origin in os.getenv("API_ALLOWED_ORIGINS", "").split(",")
            if origin.strip()
        )
        return cls(
            origenes_permitidos=origins,
            cookie_refresh_segura=secure_value == "true",
            cookie_samesite=os.getenv("REFRESH_COOKIE_SAMESITE", "lax").strip().lower(),
        )
