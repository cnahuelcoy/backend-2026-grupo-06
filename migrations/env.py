from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

from proyectobackend.database.base import Base
from proyectobackend.database.session import DATABASE_URL
from proyectobackend.models import (
    cliente,
    orden_trabajo,
    recuperacion,
    reparacion,
    sesion,
    usuario,
    vehiculo,
)

# objeto de configuración de Alembic, lee los valores de alembic.ini
config = context.config

# configurar el logging según alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# usar la misma URL que la API (session.py)
config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))

# metadata de los modelos, necesaria para el autogenerate
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Ejecuta las migraciones en modo offline.

    No se conecta a la base de datos, solo genera el SQL
    (por ejemplo con: alembic upgrade head --sql).
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Ejecuta las migraciones en modo online.

    Crea una conexión a la base de datos y aplica los cambios.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,  # necesario para ALTER en SQLite
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
