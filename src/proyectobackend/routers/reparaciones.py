from fastapi import APIRouter, Depends, Response, status

from proyectobackend.routers.dependencies import get_reparacion_service
from proyectobackend.schemas.error import (
    ErrorResponse,
    respuesta_no_encontrada,
)
from proyectobackend.schemas.reparacion import (
    ReparacionCreate,
    ReparacionResponse,
    ReparacionUpdate,
)
from proyectobackend.services.reparacion_service import ReparacionService


router = APIRouter(
    prefix="/reparaciones",
    tags=["Reparaciones"],
)

# Documentamos solo los errores que realmente maneja cada endpoint.
ERROR_422 = {
    "model": ErrorResponse,
    "description": "Datos de entrada inválidos (validación Pydantic).",
}
ERROR_400_FECHA = {
    "model": ErrorResponse,
    "description": "La fecha de la reparación no puede ser futura.",
    "content": {
        "application/json": {
            "example": {
                "error": {
                    "code": "INVALID_REPAIR_DATE",
                    "message": "La fecha de la reparación no puede ser futura",
                    "details": [],
                }
            }
        }
    },
}
ERROR_404_ORDEN = {
    "model": ErrorResponse,
    "description": "La orden de trabajo indicada no existe.",
}
ERROR_404_REPARACION = {
    "model": ErrorResponse,
    "description": "No existe una reparación con el ID indicado.",
}


@router.post(
    "/",
    response_model=ReparacionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear reparación",
    description=(
        "Registra una reparación para una orden de trabajo existente. "
        "La fecha no puede ser futura y el costo debe ser mayor o igual a cero."
    ),
    responses={400: ERROR_400_FECHA, 404: ERROR_404_ORDEN, 422: ERROR_422},
)
def crear_reparacion(
    dto: ReparacionCreate,
    service: ReparacionService = Depends(get_reparacion_service),
):
    return service.crear_reparacion(dto)


@router.get(
    "/",
    response_model=list[ReparacionResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar reparaciones",
    description="Devuelve todas las reparaciones registradas, ordenadas por ID.",
)
def listar_reparaciones(
    service: ReparacionService = Depends(get_reparacion_service),
):
    return service.listar_reparaciones()


@router.get(
    "/{reparacion_id}",
    response_model=ReparacionResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener reparación por ID",
    description="Consulta una reparación existente por su identificador numérico.",
    responses={
        404: respuesta_no_encontrada(
            "REPAIR_NOT_FOUND", "No se encontró la reparación con ID 99"
        ),
        422: ERROR_422,
    },
)
def obtener_reparacion(
    reparacion_id: int,
    service: ReparacionService = Depends(get_reparacion_service),
):
    return service.obtener_reparacion_por_id(reparacion_id)


@router.patch(
    "/{reparacion_id}",
    response_model=ReparacionResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar reparación",
    description=(
        "Actualiza los datos indicados de una reparación existente. "
        "La fecha no puede ser futura y el costo no puede ser negativo."
    ),
    responses={400: ERROR_400_FECHA, 404: ERROR_404_REPARACION, 422: ERROR_422},
)
def actualizar_reparacion(
    reparacion_id: int,
    dto: ReparacionUpdate,
    service: ReparacionService = Depends(get_reparacion_service),
):
    return service.actualizar_reparacion(reparacion_id, dto)


@router.delete(
    "/{reparacion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar reparación",
    description="Elimina una reparación por ID. Devuelve 204 sin cuerpo si existe.",
    responses={
        403: {
            "model": ErrorResponse,
            "description": "Se requiere una cuenta administradora.",
        },
        404: ERROR_404_REPARACION,
        422: ERROR_422,
    },
)
def eliminar_reparacion(
    reparacion_id: int,
    service: ReparacionService = Depends(get_reparacion_service),
):
    service.eliminar_reparacion(reparacion_id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
