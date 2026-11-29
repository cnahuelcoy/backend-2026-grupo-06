from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


class VehiculoBase(BaseModel):
    patente: str = Field(
        ...,
        min_length=6,
        max_length=6,
        description="Patente del vehículo (6 caracteres)",
    )
    marca: str = Field(..., min_length=1, description="Marca no puede estar vacía")
    modelo: str = Field(..., min_length=1, description="Modelo no puede estar vacío")
    anio: int = Field(..., ge=1886, le=2027, description="Año de fabricación válido")
    kilometraje: int = Field(
        ..., ge=0, description="El kilometraje no puede ser negativo"
    )
    cliente_id: int = Field(..., gt=0, description="ID del cliente asociado")


class VehiculoCreate(VehiculoBase):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "patente": "AB1234",
                    "marca": "Toyota",
                    "modelo": "Yaris",
                    "anio": 2021,
                    "kilometraje": 28000,
                    "cliente_id": 1,
                }
            ]
        }
    )


class VehiculoUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"kilometraje": 28500}]})
    patente: Optional[str] = Field(
        None,
        min_length=6,
        max_length=6,
        description="Patente del vehículo (6 caracteres)",
    )
    marca: Optional[str] = Field(
        None, min_length=1, description="Marca no puede estar vacía"
    )
    modelo: Optional[str] = Field(
        None, min_length=1, description="Modelo no puede estar vacío"
    )
    anio: Optional[int] = Field(
        None, ge=1886, le=2027, description="Año de fabricación válido"
    )
    kilometraje: Optional[int] = Field(
        None, ge=0, description="El kilometraje no puede ser negativo"
    )
    cliente_id: Optional[int] = Field(
        default=None, gt=0, description="ID del cliente asociado"
    )


class VehiculoResponse(VehiculoBase):
    id: int

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "patente": "AB1234",
                    "marca": "Toyota",
                    "modelo": "Yaris",
                    "anio": 2021,
                    "kilometraje": 28000,
                    "cliente_id": 1,
                }
            ]
        },
        from_attributes=True,
    )
