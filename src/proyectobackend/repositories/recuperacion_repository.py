
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update

from proyectobackend.database.session import SessionLocal
from proyectobackend.models.recuperacion import RecuperacionModel
from proyectobackend.models.usuario import UsuarioModel
from proyectobackend.models.sesion import SesionModel


class RecuperacionRepository:

    def __init__(self, sesiones=None):
        self.sesiones = sesiones if sesiones is not None else SessionLocal

    def crear(self, usuario_id: int, token_hash: str) -> bool:
        with self.sesiones.begin() as session:
            usuario = session.scalar(
                update(UsuarioModel)
                .where(
                    UsuarioModel.id == usuario_id,
                    UsuarioModel.activo.is_(True),
                )
                .values(
                    version_tokens=UsuarioModel.version_tokens
                )
                .returning(UsuarioModel)
            )

            if usuario is None:
                return False

            ahora = datetime.now(timezone.utc)

            recuperacion = RecuperacionModel(
                usuario_id=usuario.id,
                token_hash=token_hash,
                version_tokens=usuario.version_tokens,
                creada_en=ahora,
                expira_en=ahora + timedelta(minutes=15),
            )

            session.add(recuperacion)

            return True

    def consumir(
        self,
        token_hash: str,
        password_hash: str,
    ) -> bool:

        with self.sesiones.begin() as session:

            usuario_id = (
                select(RecuperacionModel.usuario_id)
                .where(
                    RecuperacionModel.token_hash == token_hash
                )
                .scalar_subquery()
            )

            usuario = session.scalar(
                update(UsuarioModel)
                .where(
                    UsuarioModel.id == usuario_id,
                    UsuarioModel.activo.is_(True),
                )
                .values(
                    version_tokens=UsuarioModel.version_tokens
                )
                .returning(UsuarioModel)
            )

            if usuario is None:
                return False

            ahora = datetime.now(timezone.utc)

            resultado = session.execute(
                update(RecuperacionModel)
                .where(
                    RecuperacionModel.token_hash == token_hash,
                    RecuperacionModel.usuario_id == usuario.id,
                    RecuperacionModel.consumida_en.is_(None),
                    RecuperacionModel.expira_en > ahora,
                    RecuperacionModel.creada_en <= ahora,
                    RecuperacionModel.version_tokens
                    == usuario.version_tokens,
                )
                .values(consumida_en=ahora)
            )

            if resultado.rowcount != 1:
                return False

            usuario.password_hash = password_hash
            usuario.version_tokens += 1
            usuario.intentos_fallidos = 0
            usuario.bloqueado_hasta = None

            session.execute(
                update(SesionModel)
                .where(
                    SesionModel.usuario_id == usuario.id,
                    SesionModel.revocada_en.is_(None),
                )
                .values(revocada_en=ahora)
            )

            return True
