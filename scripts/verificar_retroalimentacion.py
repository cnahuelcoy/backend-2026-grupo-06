"""Reproduce el inventario de los requisitos 5.1/5.2 sin conectar a una base."""

import ast
import json
import os
import subprocess
from pathlib import Path


def main():
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    from pydantic import ValidationError
    from proyectobackend.main import app
    from proyectobackend.schemas.cliente import ClienteCreate
    from proyectobackend.schemas.vehiculo import VehiculoCreate
    from proyectobackend.schemas.reparacion import ReparacionCreate

    root = Path(__file__).resolve().parents[1]

    def git(*args):
        return subprocess.check_output(["git", *args], text=True, cwd=root).strip()

    operaciones = []
    for ruta, detalle in app.openapi()["paths"].items():
        if not ruta.startswith(
            ("/clientes", "/vehiculos", "/ordenes-trabajo", "/reparaciones")
        ):
            continue
        for metodo, op in detalle.items():
            if metodo not in {"get", "post", "patch", "delete"}:
                continue
            assert op.get("summary") and op.get("description"), (ruta, metodo)
            operaciones.append(
                {"metodo": metodo.upper(), "ruta": ruta, "resumen": op["summary"]}
            )
    assert len(operaciones) == 19
    entidades = {}
    for nombre in ["cliente", "vehiculo", "orden_trabajo", "reparacion"]:
        arbol = ast.parse(
            (root / "src/proyectobackend/domain" / f"{nombre}.py").read_text(
                encoding="utf-8"
            )
        )
        clase = next(
            n
            for n in arbol.body
            if isinstance(n, ast.ClassDef)
            and n.name
            == {
                "cliente": "Cliente",
                "vehiculo": "Vehiculo",
                "orden_trabajo": "OrdenTrabajo",
                "reparacion": "Reparacion",
            }[nombre]
        )
        entidades[clase.name] = [
            n.target.id for n in clase.body if isinstance(n, ast.AnnAssign)
        ]
    validaciones = []
    cliente = dict(
        nombre="Ana",
        apellido="Rojas",
        telefono="912345678",
        email="ana@example.com",
        direccion="Calle 123",
    )
    vehiculo = dict(
        patente="AB1234",
        marca="Toyota",
        modelo="Yaris",
        anio=2020,
        kilometraje=10,
        cliente_id=1,
    )
    reparacion = dict(
        orden_trabajo_id=1,
        descripcion="Cambio de aceite",
        tipo="mantencion",
        costo=100,
        fecha="2024-01-01",
    )
    for ident, modelo, base, cambio in [
        ("V01", ClienteCreate, cliente, {"nombre": "A"}),
        ("V02", ClienteCreate, cliente, {"telefono": "123"}),
        ("V03", ClienteCreate, cliente, {"email": "incorrecto"}),
        ("V04", VehiculoCreate, vehiculo, {"patente": "ABC"}),
        ("V05", VehiculoCreate, vehiculo, {"anio": 1885}),
        ("V06", VehiculoCreate, vehiculo, {"kilometraje": -1}),
        ("V07", ReparacionCreate, reparacion, {"costo": -1}),
        ("V08", ReparacionCreate, reparacion, {"tipo": "inexistente"}),
    ]:
        try:
            modelo(**(base | cambio))
        except ValidationError:
            validaciones.append(
                {"id": ident, "entrada_invalida": cambio, "rechazada": True}
            )
        else:
            raise AssertionError(ident)
    from proyectobackend.models import cliente, vehiculo, reparacion
    from proyectobackend.database.base import Base

    relaciones = [
        {
            "tabla": t.name,
            "columna": fk.parent.name,
            "referencia": fk.target_fullname,
            "unica": bool(fk.parent.unique),
        }
        for t in Base.metadata.tables.values()
        for fk in t.foreign_keys
        if t.name in ["vehiculos", "ordenes_trabajo", "reparaciones"]
    ]
    assert len(relaciones) == 3 and all(not r["unica"] for r in relaciones)
    informe = {
        "commit_codigo": git("rev-parse", "HEAD"),
        "arbol_src": git("rev-parse", "HEAD:src/proyectobackend"),
        "arbol_tests": git("rev-parse", "HEAD:tests"),
        "alcance": "Inventario estático, OpenAPI y DTO; la suite HTTP se informa por separado. Sin acceso a producción.",
        "entidades": entidades,
        "relaciones_1_N": relaciones,
        "operaciones_negocio": operaciones,
        "total_operaciones_negocio": len(operaciones),
        "validaciones_rechazadas": validaciones,
    }
    destino = root / "docs/evidencias/retroalimentacion-requisitos.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(
        json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "Verificadas 4 entidades, 3 relaciones 1:N, 19 operaciones documentadas y 8 validaciones DTO."
    )


if __name__ == "__main__":
    main()
