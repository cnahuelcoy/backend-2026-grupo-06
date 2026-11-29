from pydantic import BaseModel, ConfigDict, Field


EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class ClienteBase(BaseModel):
    nombre: str = Field(min_length=2, max_length=50)
    apellido: str = Field(min_length=2, max_length=50)
    telefono: str = Field(min_length=8, max_length=15)
    email: str = Field(
        max_length=255,
        pattern=EMAIL_PATTERN,
        examples=["ana@example.com"],
    )
    direccion: str = Field(min_length=3, max_length=100)


class ClienteCreate(ClienteBase):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "nombre": "Ana",
                    "apellido": "Rojas",
                    "telefono": "+56900000001",
                    "email": "ana@example.com",
                    "direccion": "Calle Taller 12",
                }
            ]
        }
    )


class ClienteUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"direccion": "Calle Taller 18"}]}
    )
    nombre: str | None = Field(default=None, min_length=2, max_length=50)
    apellido: str | None = Field(default=None, min_length=2, max_length=50)
    telefono: str | None = Field(default=None, min_length=8, max_length=15)
    email: str | None = Field(
        default=None,
        max_length=255,
        pattern=EMAIL_PATTERN,
        examples=["ana@example.com"],
    )
    direccion: str | None = Field(default=None, min_length=3, max_length=100)


class ClienteResponse(ClienteBase):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "nombre": "Ana",
                    "apellido": "Rojas",
                    "telefono": "+56900000001",
                    "email": "ana@example.com",
                    "direccion": "Calle Taller 12",
                }
            ]
        },
        from_attributes=True,
    )

    id: int


class ClienteListadoResponse(BaseModel):
    items: list[ClienteResponse]
    total: int
    pagina: int
    limite: int
    total_paginas: int
