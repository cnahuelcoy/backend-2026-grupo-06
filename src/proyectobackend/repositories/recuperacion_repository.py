from datetime import timedelta
from sqlalchemy import or_, update

from proyectobackend.database.session import SessionLocal
from proyectobackend.models.usuario import UsuarioModel
from proyectobackend.models.sesion import SesionModel


class RecuperacionRepository:
    def emitir(self, email, jti, ahora):
        with SessionLocal.begin() as db:
            return db.scalar(
                update(UsuarioModel)
                .where(
                    UsuarioModel.email == email,
                    UsuarioModel.activo.is_(True),
                    or_(
                        UsuarioModel.recuperacion_solicitada.is_(None),
                        UsuarioModel.recuperacion_solicitada
                        <= ahora - timedelta(minutes=5),
                    ),
                )
                .values(recuperacion_jti=jti, recuperacion_solicitada=ahora)
                .returning(UsuarioModel.id)
            )

    def consumir(self, usuario_id, jti, hash_nuevo, ahora):
        with SessionLocal.begin() as db:
            resultado = db.execute(
                update(UsuarioModel)
                .where(
                    UsuarioModel.id == usuario_id,
                    UsuarioModel.activo.is_(True),
                    UsuarioModel.recuperacion_jti == jti,
                    UsuarioModel.recuperacion_solicitada
                    > ahora - timedelta(minutes=10),
                )
                .values(
                    password_hash=hash_nuevo,
                    recuperacion_jti=None,
                    intentos_fallidos=0,
                    bloqueado_hasta=None,
                    version_tokens=UsuarioModel.version_tokens + 1,
                )
            )
            if resultado.rowcount != 1:
                return False
            db.execute(
                update(SesionModel)
                .where(
                    SesionModel.usuario_id == usuario_id,
                    SesionModel.revocada_en.is_(None),
                )
                .values(revocada_en=ahora)
            )
            return True
