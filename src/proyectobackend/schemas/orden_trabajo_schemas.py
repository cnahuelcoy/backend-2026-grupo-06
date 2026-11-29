from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from proyectobackend.domain.orden_trabajo import EstadoOrdenTrabajo


class OrdenTrabajoCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "vehiculo_id": 1,
                    "fecha_ingreso": "2026-11-29",
                    "descripcion_problema": "Revisar los frenos delanteros",
                    "estado": "pendiente",
                    "kilometraje_ingreso": 28000,
                }
            ]
        },
        str_strip_whitespace=True,
    )

    vehiculo_id: int = Field(gt=0)
    fecha_ingreso: date
    descripcion_problema: str = Field(min_length=5)
    estado: EstadoOrdenTrabajo = EstadoOrdenTrabajo.PENDIENTE
    kilometraje_ingreso: int = Field(ge=0)


class OrdenTrabajoUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"kilometraje_ingreso": 28500}]},
        str_strip_whitespace=True,
    )

    vehiculo_id: int | None = Field(default=None, gt=0)
    fecha_ingreso: date | None = None
    descripcion_problema: str | None = Field(default=None, min_length=5)
    estado: EstadoOrdenTrabajo | None = None
    kilometraje_ingreso: int | None = Field(default=None, ge=0)


class OrdenTrabajoResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "vehiculo_id": 1,
                    "fecha_ingreso": "2026-11-29",
                    "descripcion_problema": "Revisar los frenos delanteros",
                    "estado": "pendiente",
                    "kilometraje_ingreso": 28000,
                }
            ]
        },
        from_attributes=True,
    )

    id: int
    vehiculo_id: int
    fecha_ingreso: date
    descripcion_problema: str
    estado: EstadoOrdenTrabajo
    kilometraje_ingreso: int


class OrdenTrabajoListadoResponse(BaseModel):
    items: list[OrdenTrabajoResponse]
    total: int
    pagina: int
    limite: int
    total_paginas: int
