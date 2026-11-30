# Seguimiento de la retroalimentación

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
