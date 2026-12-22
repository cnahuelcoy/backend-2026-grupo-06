# Matriz de retroalimentación y comprobación de I y II

## Alcance y fuentes

Revisión de los puntos 5.1 y 5.2 de la [tarjeta](https://trello.com/c/2XqM4Utu).
Se consultó `origin/main` mediante `git fetch origin` y se actualizó la rama
individual `cnahuelcoy`, conservando el historial. Código comprobado:
`de0ce2f323c36e9217a92cc497c57bac904496fd`. Esta tarea solo modifica documentación
y un verificador de evidencias; no cambia reglas ni endpoints del taller.

Las observaciones R01–R07 proceden del registro inicial versionado en
[`381d053`](https://github.com/cnahuelcoy/backend-2026-grupo-06/commit/381d053)
y de su actualización en el [PR #61](https://github.com/cnahuelcoy/backend-2026-grupo-06/pull/61),
commit `06ce75c`. Los comentarios de la tarjeta del 29/11 confirman esos antecedentes.
Se conserva su redacción registrada; no se presenta como una nueva transcripción
literal del informe docente. No hay informes o rúbricas originales adjuntos en el
repositorio ni en esta tarjeta. La comparación siguiente cubre los requisitos
enumerados en ella y no certifica la ausencia de otras observaciones.

## Observaciones docentes registradas

Rutas de código relativas a `src/proyectobackend/`, salvo indicación contraria.
«Histórica» significa evidencia previa que no se volvió a ejecutar ahora.

| ID | Observación | Cambio y archivos | Commit o PR | Prueba y evidencia | Estado de esta revisión |
|---|---|---|---|---|---|
| R01 | Usar PostgreSQL | `compose.yaml`, `database/session.py`: Psycopg y PostgreSQL 17. | `319d163`; [#48](https://github.com/cnahuelcoy/backend-2026-grupo-06/pull/48) | `tests/integration/casos_postgresql.py`; resultados históricos en [pruebas](pruebas.md). | Configuración comprobada; ejecución PostgreSQL local no repetida: Docker no está disponible. |
| R02 | Base de datos en contenedor | `compose.yaml`: `db`, healthcheck y volumen `postgres_data`. | `319d163`, `381d053` | Integración histórica de [#51](https://github.com/cnahuelcoy/backend-2026-grupo-06/pull/51); anexo. | Configuración comprobada; arranque Docker no repetido. |
| R03 | Demostrar dónde están los datos | `models/`, `compose.yaml` y README: tablas, Adminer y conexión externa. | `381d053`, `0601f32`; [#54](https://github.com/cnahuelcoy/backend-2026-grupo-06/pull/54), [#56](https://github.com/cnahuelcoy/backend-2026-grupo-06/pull/56), #61 | `TestIntegracion.test_persistencia_de_los_cuatro_modulos_tras_reinicio`; [ci-kubero](ci-kubero.md) y anexo histórico. | Persistencia SQLite incluida en la suite actual. Las 25 filas y la comparación SQL/API son evidencia histórica, no un conteo actual. |
| R04 | «El string es demasiado corto» | Captura previa vinculada a descripciones OpenAPI de Vehículos: `routers/vehiculos.py`, `schemas/vehiculo.py`. | `381d053`, `fb6124c`; [#50](https://github.com/cnahuelcoy/backend-2026-grupo-06/pull/50) | `TestDependenciasRouters.test_openapi_documenta_negocio_sin_exponer_servicios`; `TestEjemplosSwagger.test_recorrer_taller_con_los_ejemplos_publicados`. | Captura de OpenAPI atendida. La frase aislada sigue ambigua: no identifica campo ni longitud. No se inventó un límite. |
| R05 | Publicar el puerto de la base | `compose.yaml`: `127.0.0.1:15432:5432`; backend `8000:8000`; README explica conexión. | `381d053` | Configuración y conexión SQL desde Windows documentada en el anexo. | Mapeo comprobado; conexión externa actual no ejecutada. |
| R06 | Separar las rutas | Cuatro routers y `routers/dependencies.py`; coordinación en `services/`, SQL en `repositories/`. | `381d053`; [#52](https://github.com/cnahuelcoy/backend-2026-grupo-06/pull/52) | `TestDependenciasRouters.test_los_cuatro_routers_permiten_sustituir_su_servicio`; [arquitectura](arquitectura.md). | Implementación inspeccionada; prueba de sustitución incluida en la suite actual. |
| R07 | Completar OpenAPI | Resúmenes, descripciones y ejemplos en routers y DTO de los cuatro módulos. | `381d053`, `fb6124c`; #50 | `TestDependenciasRouters.test_openapi_documenta_negocio_sin_exponer_servicios`, `TestEjemplosSwagger`; inventario JSON. | Verificadas 19 operaciones de negocio con resumen y descripción. |

## Mejoras internas, separadas de la retroalimentación docente

| ID | Mejora | Archivos | Commit/PR | Regresión |
|---|---|---|---|---|
| M01 | Filtro, orden y paginación desde SQL con desempate estable. | `repositories/cliente_repository.py`, `repositories/orden_trabajo_repositorio.py` | `b62d78d` | `tests/test_paginacion_sql.py` |
| M02 | Errores JSON uniformes. | `main.py`, `domain/errores.py`, `schemas/error.py` | `a551c8b`, [#58](https://github.com/cnahuelcoy/backend-2026-grupo-06/pull/58) | `tests/test_errores_api.py` |
| M03 | Correo de hasta 255 caracteres y costos finitos. | `schemas/cliente.py`, `schemas/reparacion.py` | `2616ac9`, [#57](https://github.com/cnahuelcoy/backend-2026-grupo-06/pull/57) | `tests/test_validacion_correo_costos.py` |
| M04 | Documentar bloqueo de CI y persistencia de producción. | `.github/workflows/ci.yml`, `docs/ci-kubero.md` | `5b6b16c`, `06ce75c`, #61 | Ejecuciones históricas enlazadas en `docs/ci-kubero.md`; no se reintrodujo el fallo. |

## Requisitos acumulativos enumerados en la tarjeta

### Cuatro entidades y relaciones 1:N

| Entidad | Atributos actuales | Archivos dentro de `src/proyectobackend/` |
|---|---|---|
| Cliente | `id`, `nombre`, `apellido`, `telefono`, `email`, `direccion` | `domain/cliente.py`, `models/cliente.py`, `schemas/cliente.py` |
| Vehículo | `id`, `patente`, `marca`, `modelo`, `anio`, `kilometraje`, `cliente_id` | `domain/vehiculo.py`, `models/vehiculo.py`, `schemas/vehiculo.py` |
| Orden de trabajo | `id`, `vehiculo_id`, `fecha_ingreso`, `descripcion_problema`, `kilometraje_ingreso`, `estado` | `domain/orden_trabajo.py`, `models/orden_trabajo.py`, `schemas/orden_trabajo_schemas.py` |
| Reparación | `id`, `orden_trabajo_id`, `descripcion`, `tipo`, `costo`, `fecha` | `domain/reparacion.py`, `models/reparacion.py`, `schemas/reparacion.py` |

Las FK no únicas implementan Cliente 1:N Vehículo, Vehículo 1:N Orden y Orden
1:N Reparación. Se contrastaron con los modelos y
`migrations/versions/0001_esquema_inicial.py`. Regresiones:
`TestIntegracion.test_relacion_cliente_vehiculo_orden_reparacion` y
`test_persistencia_de_los_cuatro_modulos_tras_reinicio`. El inventario registra
las tres FK sin acceder a producción.

### Reglas de negocio

| ID | Regla y ubicación | Prueba en `TestRevisionFinal` |
|---|---|---|
| N01 | Orden finalizada no se reabre: `services/orden_trabajo_services.py::_validar_transicion_estado`. | `test_reabrir_orden_finalizada_a_pendiente_409`, `test_reabrir_orden_finalizada_a_en_reparacion_409` |
| N02 | Reparación sin fecha futura: `services/reparacion_service.py::crear_reparacion/actualizar_reparacion`. | `test_crear_reparacion_fecha_futura_400_json`, `test_patch_reparacion_fecha_futura_400_sin_mutacion` |
| N03 | No eliminar cliente con vehículos ni vehículo con órdenes: servicios y repositorios correspondientes. | `test_delete_cliente_con_vehiculos_409_conserva_relacion`, `test_delete_vehiculo_con_ordenes_409_json_conserva_cadena` |
| N04 | Comprobar el padre antes de registrar vehículo, orden o reparación. | `test_crear_vehiculo_cliente_inexistente_404_json`, `test_crear_orden_vehiculo_inexistente_404_json`, `test_crear_reparacion_orden_inexistente_404_json` |

### Validaciones

| ID | Validación vigente | DTO | Regresión HTTP |
|---|---|---|---|
| V01 | Nombre de cliente entre 2 y 50 caracteres. | `ClienteCreate`, `ClienteUpdate` | `test_post_cliente_datos_invalidos_422_sin_insertar` |
| V02 | Teléfono entre 8 y 15 caracteres. | `ClienteCreate`, `ClienteUpdate` | Mismo caso y `test_patch_cliente_invalido_422_sin_mutacion` |
| V03 | Formato de correo y máximo 255 caracteres. | `ClienteCreate`, `ClienteUpdate` | `tests/test_validacion_correo_costos.py`; `test_crear_cliente_con_email_invalido_devuelve_422` |
| V04 | Patente de seis caracteres. | `VehiculoCreate`, `VehiculoUpdate` | `test_post_vehiculo_datos_invalidos_422_sin_insertar` |
| V05 | Año entre 1886 y 2027, según el código vigente. | `VehiculoCreate`, `VehiculoUpdate` | Mismo caso de Vehículos |
| V06 | Kilometraje no negativo. | `VehiculoCreate`, `VehiculoUpdate` | Mismo caso y `test_patch_vehiculo_invalido_422_sin_mutacion` |
| V07 | Costo finito y no negativo. | `ReparacionCreate`, `ReparacionUpdate` | `test_costos_infinity_y_negativo_se_rechazan_en_post_y_patch` |
| V08 | Tipo restringido a `reparacion`, `mantencion` o `diagnostico`. | `TipoReparacion` | `test_post_reparacion_datos_invalidos_422_sin_insertar` |

El verificador ejecuta ocho entradas inválidas contra los DTO y falla si alguna
se acepta. No sustituye las pruebas HTTP ni atribuye nuevas validaciones al profesor.

### Operaciones de negocio, CRUD y consultas

Se cuentan solo operaciones públicas del taller: no login, refresh, healthcheck
ni métodos auxiliares. Hay **19 operaciones**, frente a las 15 requeridas:

| IDs | Servicio | Métodos de negocio | HTTP |
|---|---|---|---|
| O01–O05 | `ClienteService` | `crear`, `listar`, `obtener_por_id`, `actualizar`, `eliminar` | POST colección, GET colección, GET detalle, PATCH detalle, DELETE detalle |
| O06–O10 | `VehiculoService` | `crear_vehiculo`, `listar_vehiculos`, `obtener_vehiculo_por_id`, `actualizar_vehiculo`, `eliminar_vehiculo` | POST colección, GET colección, GET detalle, PATCH detalle, DELETE detalle |
| O11–O14 | `OrdenTrabajoService` | `crear`, `listar`, `obtener_por_id`, `actualizar` | POST colección, GET colección, GET detalle, PATCH detalle |
| O15–O19 | `ReparacionService` | `crear_reparacion`, `listar_reparaciones`, `obtener_reparacion_por_id`, `actualizar_reparacion`, `eliminar_reparacion` | POST colección, GET colección, GET detalle, PATCH detalle, DELETE detalle |

Los paths y métodos exactos están en el [inventario JSON](evidencias/retroalimentacion-requisitos.json).
`TestEjemplosSwagger` recorre altas, listados, consultas y PATCH de los cuatro módulos.
`TestRevisionFinal` verifica DELETE 204, consulta posterior 404 y conflictos.
Hay CRUD completo en Clientes, Vehículos y Reparaciones; **Órdenes no expone DELETE**.
No se declara una eliminación inexistente ni se añade dentro de esta tarea.
Si la pauta original exige DELETE en las cuatro entidades, falta confirmar ese
alcance y resolverlo en la tarea funcional correspondiente.

Consultas reproducibles, usando Bearer de una cuenta de prueba:

- `GET /clientes?nombre=ana&ordenar_por=apellido&direccion=desc&pagina=1&limite=2`.
- `GET /ordenes-trabajo?estado=pendiente&ordenar_por=id&direccion=desc&pagina=1&limite=2`.

Ambas devuelven `items`, `total`, `pagina`, `limite`, `total_paginas`, con límite
1–100 y página positiva. Regresiones: `TestIntegracion.test_listado_con_filtro_orden_y_paginacion`,
`TestRevisionFinal.test_listado_ordenes_filtra_ordena_y_pagina` y
`tests/test_paginacion_sql.py`, incluidos empates y SQL con LIMIT/OFFSET.

## Reproducción y resultados actuales

Desde la raíz, sin credenciales reales ni acceso a la base del taller:

```powershell
uv sync --locked
uv run --no-sync python scripts/verificar_retroalimentacion.py
uv run --no-sync python -B -W error::ResourceWarning -m unittest discover -s tests -t . -v
uv run --no-sync ruff check src tests scripts migrations
uv run --no-sync ruff format --check src tests scripts migrations
uv run --no-sync alembic heads
```

El verificador genera el JSON versionado: cuatro entidades, tres relaciones 1:N,
19 operaciones con resumen/descripción y ocho rechazos de DTO comprobados. No inicia
el servidor ni conecta una base persistente. Registra el SHA del código y los árboles
de `src/proyectobackend` y `tests` para comprobar que la documentación no cambió
el código probado. Las reglas de negocio se verifican con la suite HTTP, no con
el inventario estático.

Resultados locales sobre el código de referencia:

| Comprobación ejecutada | Resultado |
|---|---|
| Suite general con ResourceWarning como error | 124 descubiertas; 122 aprobadas, 2 omitidas; 0 fallos y 0 errores; 306,410 s. |
| Inventario y entradas inválidas de DTO | 4 entidades, 3 relaciones 1:N, 19 operaciones documentadas, 8 rechazos correctos. |
| Ruff check | `All checks passed!` |
| Ruff format | `88 files already formatted` |
| Alembic heads | `0004 (head)` |
| Git diff check | Sin errores. |

Omisiones explícitas: `TestReconexionBD.test_primera_peticion_tras_dos_reinicios_postgresql`
requiere `TEST_RECONEXION_DOCKER=1`; `RecuperacionPorCorreo.test_cambio_unico_revoca_sesiones_y_exige_login`
requiere Mailpit. No se cuentan como aprobadas. El [resumen versionado](evidencias/retroalimentacion-pruebas.json)
conserva comandos, conteos y casos omitidos; los resultados anteriores de 60 o 107
pruebas pertenecen exclusivamente al anexo histórico.

Docker no está disponible en PATH en este equipo: no se ejecutaron Compose ni
comprobaciones nuevas en Kubero. `alembic heads` devuelve `0004 (head)`; no consulta
la revisión de una base real y no equivale a `alembic current`. El CI del PR registra
su propia ejecución con PostgreSQL y Mailpit aislados.

## Cierre y pendientes

- Verificados los requisitos enumerados de entidades, relaciones, reglas,
  validaciones, operaciones y consulta; CRUD tiene el alcance indicado arriba.
- R01–R07 conservan implementación, archivos, pruebas y estado; M01–M04 son
  mejoras internas. R04 mantiene la ambigüedad de la frase aislada.
- La comparación exhaustiva con los informes originales no disponibles no se
  convierte en aprobada. Esta revisión comprueba el alcance conocido de la tarjeta.
- El SHA final de esta revisión y su CI se anotan en el PR y en la tarjeta; no
  se incrusta el hash del propio archivo dentro de sí mismo.
- `v1.0`, la selección del commit final de entrega, el ensayo y los cinco commits
  significativos por integrante corresponden a la tarjeta de entrega final.
  Este trabajo no los declara completados ni crea un tag o hace merge.

## Anexo: evidencia histórica conservada

Los resultados siguientes pertenecen a sus fechas y commits, no a operaciones
nuevas sobre producción. Se conservan para no perder el trabajo previo.

### Seguimiento histórico de la retroalimentación

Revisión histórica del 23 de noviembre de 2026 sobre `9f97c20`.
La actualización del 29/11 está al final de este documento.
Las primeras correcciones se registraron en `381d053`.

| ID | Observación | Cambio y evidencia | Estado |
|---|---|---|---|
| R01 | Usar PostgreSQL | API conectada a PostgreSQL 17.11 mediante `DATABASE_URL` en `compose.yaml`. | Verificado |
| R02 | Base de datos en contenedor | Servicio `db` saludable y volumen persistente `postgres_data`. | Verificado |
| R03 | Demostrar dónde están los datos | Base `taller_mecanico`: consultas desde el contenedor, Windows y la API coinciden, con 25 registros por tabla. | Verificado |
| R04 | «El string es demasiado corto» | La observación no identifica el campo ni la longitud requerida. | Pendiente de aclaración |
| R05 | Publicar el puerto de la base | PostgreSQL en `127.0.0.1:15432:5432`; API y Swagger en `8000:8000`. Conexión documentada en el README. | Verificado |
| R06 | Separar las rutas | Cuatro routers y proveedores comunes en `routers/dependencies.py`, con inyección mediante `Depends`. | Implementado y probado |
| R07 | Completar OpenAPI | Se añadieron los resúmenes y descripciones ausentes en Vehículos y Órdenes y las descripciones faltantes en Clientes. Las 19 operaciones quedan documentadas. | Verificado |

## Evidencia de verificación

- **60 pruebas aprobadas** en la revisión de `9f97c20`, con el caso Docker habilitado.
- Contrato OpenAPI conservado, salvo los resúmenes y descripciones agregados.
- Imagen Docker reconstruida; los cuatro listados y Swagger responden `200`.
- **25 clientes, 25 vehículos, 25 órdenes y 25 reparaciones**: todos sus campos
  coinciden entre PostgreSQL externo y la API. Comprobación de solo lectura.
- Alembic en `0001 (head)`, sin diferencias de esquema; datos conservados al
  reconstruir la API. No se ensayó un reinicio de PostgreSQL.
- Conexión externa comprobada desde Windows por `15432`; no se verificó la
  interfaz de VS Code. El puerto `5432` está ocupado por otro proyecto.

Para repetir la suite: `uv run --no-sync python -m unittest discover -v`.
Conexión y arranque: [README](../README.md#instalación-y-ejecución-con-docker).

El 23 de noviembre se comprobó el README desde una copia limpia del código,
con puertos alternativos y volumen temporal para no ocupar los del equipo.
Migración 0001, seeder repetible sin duplicados, Swagger y PATCH de órdenes
respondieron correctamente. La conexión SQL externa mostró 2 filas por tabla;
el PATCH persistió al reiniciar la API. El entorno temporal se eliminó al terminar.
La configuración manual de la extensión de VS Code no se verificó en esa prueba.


## Actualización del 29/11/2026

| Observación | Evidencia actual | Estado |
|---|---|---|
| PostgreSQL, contenedor y conexión externa | "compose.yaml" y README. PostgreSQL 17, volumen y puerto local 15432. Adminer agregado y probado en #56. | Verificado en Docker local |
| Ubicación de los datos | API de Kubero consultada por HTTPS; prueba local de Adminer y persistencia al recrear la API en #56. Los 25 registros son una carga opcional del #54. | Verificado |
| String demasiado corto | La captura recibida señala descripciones de OpenAPI en Vehículos. #50 completó ejemplos y descripciones. No hay un campo o longitud adicional identificados en el material disponible. | Captura atendida; texto original ambiguo |
| Separación de rutas y dependencias | "routers/dependencies.py", #48 y documentación de #52. | Integrado |
| OpenAPI | #50 y recorrido manual en Kubero de cliente, vehículo, orden, PATCH y GET posterior con 200. | Verificado |

La base preexistente de Kubero no tenía historial Alembic. Se respaldó,
se restauró en PostgreSQL local y se comparó con una base migrada a "0003".
Las restricciones equivalentes solo diferían en su representación SQL.
Después se registró "0003" y se aplicó "0004". La consola confirmó "0004 (head)".
El respaldo cifrado se conserva fuera del repositorio.

La revisión actual de referencia es "dce9e4a" (#60). Las pruebas unitarias
independientes dieron 7/7 y el CI está aprobado:
https://github.com/cnahuelcoy/backend-2026-grupo-06/actions/runs/46325724129

Antes del cierre, contrastar esta tabla con el informe completo de I y II.
Las observaciones adicionales que no estén en el material recibido siguen
pendientes de esa comprobación.
