from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from proyectobackend.domain.reparacion import TipoReparacion


class ReparacionCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "orden_trabajo_id": 1,
                    "descripcion": "Cambio de pastillas de freno",
                    "tipo": "mantencion",
                    "costo": 45000.0,
                    "fecha": "2025-10-07",
                }
            ]
        }
    )

    orden_trabajo_id: int = Field(
        ...,
        gt=0,
        description="ID de la orden de trabajo asociada",
    )
    descripcion: str = Field(
        ...,
        min_length=5,
        description="Descripción detallada de la reparación",
    )
    tipo: TipoReparacion = Field(
        ...,
        description="Tipo de trabajo: reparacion, mantencion o diagnostico",
    )
    costo: float = Field(
        ...,
        ge=0,
        allow_inf_nan=False,
        description="Costo de la reparación, debe ser mayor o igual a 0",
    )
    fecha: date = Field(
        ...,
        description="Fecha de la reparación (formato YYYY-MM-DD)",
    )


class ReparacionResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "orden_trabajo_id": 1,
                    "descripcion": "Cambio de pastillas de freno",
                    "tipo": "mantencion",
                    "costo": 45000.0,
                    "fecha": "2025-10-07",
                }
            ]
        },
    )

    id: int
    orden_trabajo_id: int
    descripcion: str
    tipo: TipoReparacion
    costo: float
    fecha: date


class ReparacionUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "descripcion": "Revisión y cambio de pastillas de freno",
                    "costo": 50000.0,
                }
            ]
        }
    )

    descripcion: Optional[str] = Field(
        default=None,
        min_length=5,
    )
    tipo: Optional[TipoReparacion] = None
    costo: Optional[float] = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
    )
    fecha: Optional[date] = None
