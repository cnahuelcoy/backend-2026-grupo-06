from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[Any] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    error: ErrorDetail


def respuesta_no_encontrada(codigo: str, mensaje: str) -> dict:
    ejemplo = ErrorResponse(error=ErrorDetail(code=codigo, message=mensaje))
    return {
        "model": ErrorResponse,
        "description": mensaje,
        "content": {"application/json": {"example": ejemplo.model_dump()}},
    }
