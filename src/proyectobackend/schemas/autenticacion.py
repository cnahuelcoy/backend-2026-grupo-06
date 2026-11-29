from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from proyectobackend.domain.usuario import RolUsuario, normalizar_email
from proyectobackend.schemas.cliente import EMAIL_PATTERN


class IdentificadorUsuario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(
        max_length=255, pattern=EMAIL_PATTERN, examples=["ana@example.com"]
    )

    @field_validator("email", mode="before")
    @classmethod
    def normalizar_identificador(cls, valor):
        return normalizar_email(valor) if isinstance(valor, str) else valor


class UsuarioRegistro(IdentificadorUsuario):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"email": "ana@example.com", "password": "Solo-para-demo-2026"}
            ]
        }
    )
    password: SecretStr = Field(min_length=12, max_length=128, exclude=True)


class UsuarioLogin(IdentificadorUsuario):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"email": "ana@example.com", "password": "Solo-para-demo-2026"}
            ]
        }
    )
    password: SecretStr = Field(min_length=1, max_length=128, exclude=True)


class UsuarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str = Field(examples=["ana@example.com"])
    rol: RolUsuario
    activo: bool


class TokenResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "access_token": "<access_token>",
                    "refresh_token": "<refresh_token>",
                    "token_type": "bearer",
                }
            ]
        }
    )
    access_token: str = Field(repr=False)
    token_type: str = "bearer"
    refresh_token: str | None = Field(default=None, repr=False)


class RefreshRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"refresh_token": "<refresh_token>"}]},
        extra="forbid",
    )
    refresh_token: SecretStr = Field(min_length=1, max_length=256)
