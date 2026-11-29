from proyectobackend.repositories.recuperacion_repository import RecuperacionRepository
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe

from proyectobackend.domain.usuario import (
    EmailUsuarioDuplicado,
    RolUsuario,
    UsuarioNoDisponible,
)
from proyectobackend.repositories.sesion_repository import SesionRepository
from proyectobackend.repositories.usuario_repository import UsuarioRepository
from proyectobackend.schemas.autenticacion import UsuarioLogin, UsuarioRegistro
from proyectobackend.security.jwt_service import JWTService
from proyectobackend.security.password_hasher import PasswordHasher


class CredencialesInvalidas(ValueError):
    pass

class TokenRecuperacionInvalido(ValueError):
    pass


class AuthService:
    def __init__(
        self, usuarios: UsuarioRepository, hasher: PasswordHasher, tokens: JWTService
    ):
        self.usuarios = usuarios
        self.hasher = hasher
        self.tokens = tokens

    def registrar(self, datos: UsuarioRegistro):
        return self.usuarios.crear(
            datos.email,
            self.hasher.hashear(datos.password.get_secret_value()),
            RolUsuario.OPERADOR,
        )

    def asegurar_admin(self, email: str, password: str):
        try:
            datos = UsuarioRegistro(email=email, password=password)
        except ValueError:
            raise ValueError(
                "Configura ADMIN_EMAIL y ADMIN_PASSWORD (12 a 128 caracteres)"
            ) from None
        for _ in range(3):
            usuario = self.usuarios.buscar_por_email(datos.email)
            if usuario is None:
                try:
                    return self.usuarios.crear(
                        datos.email, self.hasher.hashear(password), RolUsuario.ADMIN
                    )
                except EmailUsuarioDuplicado:
                    continue
            misma_password = self.hasher.verificar(password, usuario.password_hash)
            if misma_password and usuario.activo and usuario.rol == RolUsuario.ADMIN:
                return usuario
            hash_nuevo = (
                usuario.password_hash
                if misma_password
                else self.hasher.hashear(password)
            )
            actualizado = self.usuarios.sincronizar_admin(usuario, hash_nuevo)
            if actualizado is not None:
                return actualizado
        raise RuntimeError(
            "No se pudo sincronizar el administrador; reintenta el arranque"
        )

    def login(self, datos: UsuarioLogin) -> str:
        return self.tokens.emitir_access(self._validar_login(datos))

    def _validar_login(self, datos: UsuarioLogin):
        usuario = self.usuarios.buscar_por_email(datos.email)
        hash_esperado = usuario.password_hash if usuario else self.hasher.hash_ficticio
        valida = self.hasher.verificar(datos.password.get_secret_value(), hash_esperado)
        if usuario is None:
            raise CredencialesInvalidas()
        actualizado = self.usuarios.registrar_login(
            usuario.id,
            valida,
            usuario.version_tokens,
            datetime.now(timezone.utc),
        )
        if actualizado is None:
            raise CredencialesInvalidas()
        return actualizado

    def iniciar_sesion(self, datos: UsuarioLogin) -> tuple[str, str]:
        usuario = self._validar_login(datos)
        refresh = token_urlsafe(48)
        try:
            SesionRepository(self.usuarios.sesiones).crear(
                usuario.id,
                self._hash_refresh(refresh),
                datetime.now(timezone.utc) + timedelta(days=7),
                usuario.version_tokens,
            )
        except UsuarioNoDisponible:
            raise CredencialesInvalidas() from None
        return self.tokens.emitir_access(usuario), refresh

    @staticmethod
    def _hash_refresh(refresh: str) -> str:
        return sha256(refresh.encode()).hexdigest()

    def renovar(self, refresh: str) -> tuple[str, str]:
        nuevo = token_urlsafe(48)
        identidad = SesionRepository(self.usuarios.sesiones).rotar(
            self._hash_refresh(refresh),
            self._hash_refresh(nuevo),
        )
        if identidad is None:
            raise CredencialesInvalidas()
        return self.tokens.emitir_access_para(*identidad), nuevo

    def cerrar_sesion(self, refresh: str) -> None:
        SesionRepository(self.usuarios.sesiones).cerrar(self._hash_refresh(refresh))

    
    def solicitar_recuperacion(self, email: str) -> str | None:
        usuario = self.usuarios.buscar_por_email(email)

        if usuario is None or not usuario.activo:
            return None

        token = token_urlsafe(48)
        token_hash = sha256(token.encode()).hexdigest()

        repositorio = RecuperacionRepository(
            self.usuarios.sesiones
        )

        if not repositorio.crear(usuario.id, token_hash):
            return None

        return token

    def restablecer_password(
        self, token: str, nueva_password: str
    ) -> None:
        token_hash = sha256(token.encode()).hexdigest()
        password_hash = self.hasher.hashear(nueva_password)

        repositorio = RecuperacionRepository(
            self.usuarios.sesiones
        )

        if not repositorio.consumir(token_hash, password_hash):
            raise TokenRecuperacionInvalido()
