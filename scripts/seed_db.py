"""Carga reproducible de datos iniciales del taller mecánico.

Desde la raíz del proyecto: uv run python scripts/seed_db.py
Para las 25 semillas por entidad acordadas por el equipo, añade --ampliada.
Sin esa opción se conservan las dos semillas básicas por entidad.
"""

import argparse
import sys
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from proyectobackend.database.init_db import EsquemaPendiente, init_db
from proyectobackend.database.session import SessionLocal
from proyectobackend.domain.orden_trabajo import EstadoOrdenTrabajo
from proyectobackend.domain.reparacion import TipoReparacion
from proyectobackend.models.cliente import ClienteModel
from proyectobackend.models.orden_trabajo import OrdenTrabajoModel
from proyectobackend.models.reparacion import ReparacionModel
from proyectobackend.models.vehiculo import VehiculoModel
from proyectobackend.schemas.cliente import ClienteCreate
from proyectobackend.schemas.orden_trabajo_schemas import OrdenTrabajoCreate
from proyectobackend.schemas.reparacion import ReparacionCreate
from proyectobackend.schemas.vehiculo import VehiculoCreate


class ErrorSeeder(Exception):
    """Inconsistencia entre datos existentes y relaciones esperadas."""


CLIENTES = (
    dict(
        nombre="Valentina",
        apellido="Pérez",
        telefono="+56951234567",
        email="seed.cliente01@example.com",
        direccion="Av. Alemania 120, Temuco",
    ),
    dict(
        nombre="Diego",
        apellido="Soto",
        telefono="+56958765432",
        email="seed.cliente02@example.com",
        direccion="Av. Prieto Norte 430, Temuco",
    ),
)
VEHICULOS = (
    dict(
        patente="SBAB12", marca="Toyota", modelo="Yaris", anio=2021, kilometraje=28600
    ),
    dict(
        patente="SBCD34", marca="Hyundai", modelo="Accent", anio=2018, kilometraje=71350
    ),
)
ORDENES = (
    dict(
        fecha_ingreso=date(2025, 10, 6),
        descripcion_problema="SEED_P5_OT_01 | Ruido al frenar en baja velocidad",
        kilometraje_ingreso=28600,
        estado=EstadoOrdenTrabajo.EN_REPARACION,
    ),
    dict(
        fecha_ingreso=date(2025, 10, 8),
        descripcion_problema="SEED_P5_OT_02 | Mantención preventiva programada",
        kilometraje_ingreso=71350,
        estado=EstadoOrdenTrabajo.FINALIZADA,
    ),
)
REPARACIONES = (
    dict(
        descripcion="SEED_P5_REP_01 | Diagnóstico y revisión de pastillas de freno",
        tipo=TipoReparacion.DIAGNOSTICO,
        costo=25000.0,
        fecha=date(2025, 10, 7),
    ),
    dict(
        descripcion="SEED_P5_REP_02 | Cambio de aceite y filtro de motor",
        tipo=TipoReparacion.MANTENCION,
        costo=85000.0,
        fecha=date(2025, 10, 9),
    ),
)


def datos_semillas(*, ampliada: bool = False):
    """Conserva las semillas básicas y añade 23 cadenas ficticias opcionales."""
    yield from zip(CLIENTES, VEHICULOS, ORDENES, REPARACIONES, strict=True)
    if not ampliada:
        return
    # Identificadores estables: repetir la carga reutiliza las mismas cadenas.
    for numero in range(3, 26):
        yield (
            dict(
                nombre=f"Cliente ficticio {numero:02d}",
                apellido="Demostración",
                telefono=f"+5690000{numero:04d}",
                email=f"seed.cliente{numero:02d}@example.com",
                direccion=f"Calle ficticia del taller {numero}",
            ),
            dict(
                patente=f"SD{numero:04d}",
                marca="Toyota",
                modelo="Yaris",
                anio=2020,
                kilometraje=numero * 1000,
            ),
            dict(
                fecha_ingreso=date(2025, 10, numero),
                descripcion_problema=(
                    f"SEED_P5_OT_{numero:02d} | Mantención de vehículo ficticio"
                ),
                kilometraje_ingreso=numero * 1000,
                estado=EstadoOrdenTrabajo.FINALIZADA,
            ),
            dict(
                descripcion=(
                    f"SEED_P5_REP_{numero:02d} | Mantención de ejemplo ficticio"
                ),
                tipo=TipoReparacion.MANTENCION,
                costo=float(20000 + numero * 1000),
                fecha=date(2025, 10, numero + 1),
            ),
        )


def buscar_unico(session: Session, modelo: type, criterio, etiqueta: str):
    encontrados = session.scalars(select(modelo).where(criterio).limit(2)).all()
    if len(encontrados) > 1:
        raise ErrorSeeder(
            f"Se encontraron varios registros con el identificador de {etiqueta}."
        )
    return encontrados[0] if encontrados else None


def obtener_o_crear(
    session: Session,
    modelo: type,
    criterio,
    campos: dict,
    etiqueta: str,
    *,
    padre: str | None = None,
):
    existente = buscar_unico(session, modelo, criterio, etiqueta)
    if existente is not None:
        if padre is not None and getattr(existente, padre) != campos[padre]:
            raise ErrorSeeder(
                f"El registro de {etiqueta} existe, pero pertenece a otro padre."
            )
        return existente, False
    nuevo = modelo(**campos)
    session.add(nuevo)
    session.flush()  # Obtiene ID para el siguiente nivel sin hacer commit individual.
    return nuevo, True


def cargar_semillas(*, ampliada: bool = False) -> dict[str, int]:
    creados = {"clientes": 0, "vehiculos": 0, "ordenes_trabajo": 0, "reparaciones": 0}
    # Una sola transacción: commit al terminar, rollback ante cualquier excepción.
    with SessionLocal.begin() as session:
        for cliente_base, vehiculo_base, orden_base, reparacion_base in datos_semillas(
            ampliada=ampliada
        ):
            datos_cliente = ClienteCreate.model_validate(cliente_base).model_dump()
            cliente, nuevo = obtener_o_crear(
                session,
                ClienteModel,
                func.lower(ClienteModel.email) == datos_cliente["email"].lower(),
                datos_cliente,
                "cliente",
            )
            creados["clientes"] += int(nuevo)

            datos_vehiculo = VehiculoCreate.model_validate(
                {
                    **vehiculo_base,
                    "cliente_id": cliente.id,
                }
            ).model_dump()
            vehiculo, nuevo = obtener_o_crear(
                session,
                VehiculoModel,
                func.upper(VehiculoModel.patente) == datos_vehiculo["patente"].upper(),
                datos_vehiculo,
                "vehiculo",
                padre="cliente_id",
            )
            creados["vehiculos"] += int(nuevo)

            datos_orden = OrdenTrabajoCreate.model_validate(
                {
                    **orden_base,
                    "vehiculo_id": vehiculo.id,
                }
            ).model_dump()
            orden, nuevo = obtener_o_crear(
                session,
                OrdenTrabajoModel,
                OrdenTrabajoModel.descripcion_problema
                == datos_orden["descripcion_problema"],
                datos_orden,
                "orden de trabajo",
                padre="vehiculo_id",
            )
            creados["ordenes_trabajo"] += int(nuevo)

            datos_reparacion = ReparacionCreate.model_validate(
                {
                    **reparacion_base,
                    "orden_trabajo_id": orden.id,
                }
            ).model_dump()
            if datos_reparacion["fecha"] > date.today():
                raise ErrorSeeder("La fecha de reparación no puede ser futura.")
            _, nuevo = obtener_o_crear(
                session,
                ReparacionModel,
                ReparacionModel.descripcion == datos_reparacion["descripcion"],
                datos_reparacion,
                "reparacion",
                padre="orden_trabajo_id",
            )
            creados["reparaciones"] += int(nuevo)
    return creados


def verificar(*, ampliada: bool = False) -> None:
    """Consulta las semillas seleccionadas y sus FK, sin escribir registros."""
    with SessionLocal() as session:
        for i, (cliente_base, vehiculo_base, orden_base, reparacion_base) in enumerate(
            datos_semillas(ampliada=ampliada)
        ):
            cliente = buscar_unico(
                session,
                ClienteModel,
                func.lower(ClienteModel.email) == cliente_base["email"].lower(),
                "cliente",
            )
            if cliente is None:
                raise ErrorSeeder(f"Falta cliente inicial {i + 1}.")
            vehiculo = buscar_unico(
                session,
                VehiculoModel,
                func.upper(VehiculoModel.patente) == vehiculo_base["patente"].upper(),
                "vehiculo",
            )
            if vehiculo is None or vehiculo.cliente_id != cliente.id:
                raise ErrorSeeder(f"Vehículo inicial {i + 1} no asociado al cliente.")
            orden = buscar_unico(
                session,
                OrdenTrabajoModel,
                OrdenTrabajoModel.descripcion_problema
                == orden_base["descripcion_problema"],
                "orden",
            )
            if orden is None or orden.vehiculo_id != vehiculo.id:
                raise ErrorSeeder(f"Orden inicial {i + 1} no asociada al vehículo.")
            reparacion = buscar_unico(
                session,
                ReparacionModel,
                ReparacionModel.descripcion == reparacion_base["descripcion"],
                "reparacion",
            )
            if reparacion is None or reparacion.orden_trabajo_id != orden.id:
                raise ErrorSeeder(f"Reparación inicial {i + 1} no asociada a la orden.")
            print(
                f"Cadena {i + 1}: cliente={cliente.id} -> vehículo={vehiculo.id} "
                f"-> orden={orden.id} -> reparación={reparacion.id}"
            )
    print(
        f"VERIFICACIÓN EXITOSA: {25 if ampliada else 2} registros iniciales "
        "por entidad y relaciones correctas."
    )


class _RollbackDePrueba(Exception):
    pass


def comprobar_rollback() -> None:
    """Fuerza un fallo antes del commit y verifica ausencia del registro temporal."""
    correo = "seed.rollback.verificacion@example.com"
    with SessionLocal() as session:
        if (
            session.scalar(select(ClienteModel.id).where(ClienteModel.email == correo))
            is not None
        ):
            raise ErrorSeeder(
                "El correo de prueba de rollback ya existe; no se modificó."
            )
    try:
        with SessionLocal.begin() as session:
            session.add(
                ClienteModel(
                    nombre="Prueba",
                    apellido="Rollback",
                    telefono="+56950000000",
                    email=correo,
                    direccion="Solo transacción temporal",
                )
            )
            session.flush()
            raise _RollbackDePrueba("Fallo intencional antes del commit")
    except _RollbackDePrueba:
        pass
    with SessionLocal() as session:
        persistio = session.scalar(
            select(ClienteModel.id).where(ClienteModel.email == correo)
        )
        if persistio is not None:
            raise ErrorSeeder("FALLÓ el rollback: se conservó el registro temporal.")
    print(
        "ROLLBACK EXITOSO: se revirtió el registro temporal tras el fallo intencional."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ampliada",
        action="store_true",
        help="Carga o verifica 25 semillas por entidad, incluidas las dos básicas.",
    )
    opciones = parser.add_mutually_exclusive_group()
    opciones.add_argument(
        "--verificar", action="store_true", help="Solo comprueba datos y relaciones."
    )
    opciones.add_argument(
        "--probar-rollback",
        action="store_true",
        help="Simula un fallo y comprueba rollback.",
    )
    args = parser.parse_args()
    try:
        init_db()  # Inicialización existente, también válida sin migraciones.
        if args.probar_rollback:
            comprobar_rollback()
        elif args.verificar:
            verificar(ampliada=args.ampliada)
        else:
            creados = cargar_semillas(ampliada=args.ampliada)
            print("Nuevos registros por entidad:", creados)
            verificar(ampliada=args.ampliada)
        return 0
    except (EsquemaPendiente, ErrorSeeder, SQLAlchemyError, ValueError) as exc:
        # Nunca publicar URL de conexión ni SQL con credenciales.
        detalle = (
            str(exc)
            if isinstance(exc, (ErrorSeeder, EsquemaPendiente))
            else type(exc).__name__
        )
        print(
            f"ERROR: carga no completada ({detalle}). Transacción revertida.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
