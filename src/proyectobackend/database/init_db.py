from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory

from proyectobackend.database.base import Base
from proyectobackend.database.session import engine
from proyectobackend.models.cliente import ClienteModel
from proyectobackend.models.orden_trabajo import OrdenTrabajoModel
from proyectobackend.models.reparacion import ReparacionModel
from proyectobackend.models.vehiculo import VehiculoModel
from proyectobackend.models.usuario import UsuarioModel
from proyectobackend.models.sesion import SesionModel


class EsquemaPendiente(RuntimeError):
    pass


def init_db(*, verificar=False) -> None:
    if engine.dialect.name == "sqlite":
        if not verificar:
            Base.metadata.create_all(bind=engine)
        return

    raiz = Path(__file__).resolve().parents[3]
    # En la imagen, el paquete puede estar instalado dentro del entorno virtual.
    if not (raiz / "alembic.ini").is_file():
        raiz = Path.cwd()
    config = Config()
    config.set_main_option("script_location", str(raiz / "migrations"))
    esperadas = set(ScriptDirectory.from_config(config).get_heads())
    with engine.connect() as conexion:
        aplicadas = set(MigrationContext.configure(conexion).get_current_heads())
    if aplicadas != esperadas:
        raise EsquemaPendiente(
            "Esquema pendiente. Revise el historial si ya existen tablas y ejecute alembic upgrade head."
        )
