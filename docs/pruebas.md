# Pruebas de la API

## 1. Objetivo

Verificar el correcto funcionamiento de la API del Taller Mecánico mediante pruebas automatizadas de negocio, persistencia, autenticación y seguridad.

La integración utiliza PostgreSQL aislado mediante Docker Compose, conservando la suite existente de SQLite.

## 2. Ejecutar la suite general

Desde la raíz del proyecto:

```bash
uv sync --frozen
uv run --no-sync python -B -W error::ResourceWarning -m unittest discover -s tests -t . -v
```

### Casos de la suite existente

| Archivo | Pruebas | Descripción |
|---|---:|---|
| test_clientes.py | 6 | Creación, consulta y validación de clientes. |
| test_integracion.py | 3 | Relaciones, paginación y persistencia. |
| test_revision_final.py | 33 | Errores HTTP y reglas de negocio. |
| test_dependencias_routers.py | 2 | Dependencias y documentación OpenAPI. |
| test_concurrencia_ordenes.py | 8 | Actualizaciones simultáneas de órdenes. |
| test_reconexion_bd.py | 2 | Reconexión a la base de datos. |
| test_paginacion_sql.py | 6 | Filtros, ordenamiento y paginación. |
| test_usuarios_sesiones.py | 14 | Usuarios, sesiones y revocación. |
| test_autenticacion.py | 31 | Autenticación, JWT, permisos y refresh. |
| **Total** | **105** | Suite existente. |

### Evidencia de regresión SQLite

Resultado registrado el 29 de noviembre de 2026, antes de incorporar la recuperación de contraseña:

| Indicador | Resultado |
|---|---:|
| Pruebas descubiertas | 105 |
| Aprobadas | 104 |
| Fallidas | 0 |
| Errores | 0 |
| Omitidas | 1 |
| Tiempo de ejecución | 70,491 segundos |

La prueba omitida corresponde al escenario opcional que requiere Docker.

Se conserva la suite existente. Queda por confirmar su ejecución después de los últimos cambios de recuperación de contraseña.

## 3. Integración aislada con PostgreSQL — Punto 5.7

Se implementó una suite independiente de integración contra PostgreSQL real, utilizando Docker Compose.

La configuración garantiza:

- Proyecto Docker exclusivo para cada ejecución.
- Volumen independiente.
- Red aislada.
- Puerto dinámico para el backend.
- Credenciales exclusivas de prueba.
- Secreto JWT generado por ejecución.
- Verificación de la identidad de la base de datos.
- Migraciones Alembic antes de ejecutar las pruebas.
- Carga de seeders.
- Limpieza automática de los recursos creados.
- Código de salida distinto de cero ante fallos.

### Requisitos

- Python 3.13 o superior.
- UV.
- Docker.
- Docker Compose.
- Acceso al motor local de Docker.

### Validar la configuración sin crear recursos

```bash
uv run python tests/integration/ejecutar_postgresql.py --solo-validar
```

### Ejecutar todas las pruebas

```bash
uv run python tests/integration/ejecutar_postgresql.py
```

En Linux, cuando Docker requiere permisos de administrador:

```bash
sudo -v
uv run python tests/integration/ejecutar_postgresql.py --sudo
```

Comprobar el código de salida:

```bash
echo $?
```

El código 0 indica una ejecución exitosa.

## 4. Preparación de PostgreSQL

El ejecutor realiza automáticamente las siguientes operaciones:

1. Genera un proyecto Compose exclusivo.
2. Inicia PostgreSQL.
3. Espera hasta que la base de datos esté saludable.
4. Verifica el destino y los recursos.
5. Construye la imagen del backend.
6. Ejecuta `alembic upgrade head`.
7. Comprueba las migraciones mediante `alembic check`.
8. Ejecuta los seeders.
9. Inicia la API.
10. Ejecuta las pruebas de negocio y seguridad.
11. Elimina los contenedores, la red y el volumen de prueba.

### Migraciones

| Revisión | Descripción |
|---|---|
| 0001 | Esquema inicial. |
| 0002 | Usuarios y persistencia de sesiones. |
| 0003 | Control persistente de intentos de inicio de sesión. |
| 0004 | Persistencia de tokens de recuperación de contraseña. |

### Seeders

Se verificó la creación inicial de dos registros por entidad:

| Entidad | Registros |
|---|---:|
| Clientes | 2 |
| Vehículos | 2 |
| Órdenes de trabajo | 2 |
| Reparaciones | 2 |

También se comprobó la integridad de las relaciones entre las entidades.

## 5. Pruebas de negocio

Archivo: `tests/integration/casos_postgresql.py`

| Caso automatizado | Comprobación | Resultado |
|---|---|---|
| Cadena HTTP y relaciones | Creación de cliente, vehículo, orden y reparación. | Aprobado |
| Correo duplicado | Rechazo mediante HTTP 409. | Aprobado |
| Patente duplicada | Rechazo mediante HTTP 409. | Aprobado |
| Persistencia tras reinicio | Conservación de registros después de reiniciar el backend. | Aprobado |
| Reparación con orden inexistente | Rechazo mediante HTTP 404. | Aprobado |
| Unicidad en repositorios | Restricciones y recuperación después de errores. | Aprobado |
| Lectura de relaciones | Verificación directa mediante repositorios. | Aprobado |
| Seeder idempotente | Evita duplicar registros iniciales. | Aprobado |

### Resultados

- Pruebas ejecutadas: 8.
- Pruebas aprobadas: 8.
- Pruebas fallidas: 0.
- Errores: 0.
- Omitidas: 0.
- Tiempo registrado: 22,059 segundos.

## 6. Pruebas de seguridad

Archivo: `tests/integration/casos_seguridad.py`

| Caso automatizado | Comprobación | Resultado |
|---|---|---|
| Registro y autenticación | Registro HTTP 201, login HTTP 200 y persistencia del usuario. | Aprobado |
| Unicidad de usuarios | Correo normalizado y rechazo HTTP 409. | Aprobado |
| Credenciales inválidas | Rechazo HTTP 401 con respuesta genérica. | Aprobado |
| Bearer y permisos | Autenticación obligatoria y restricciones de operador. | Aprobado |
| Persistencia de refresh | Renovación de sesión después de reiniciar el backend. | Aprobado |
| Rotación de refresh | Consumo único y revocación de la familia de sesiones. | Aprobado |
| Logout | Revocación del refresh y cierre de sesión idempotente. | Aprobado |
| Recuperación de contraseña | Consumo de un solo uso e invalidación de sesiones anteriores. | Aprobado |

### Resultados

- Pruebas ejecutadas: 8.
- Pruebas aprobadas: 8.
- Pruebas fallidas: 0.
- Errores: 0.
- Omitidas: 0.
- Tiempo registrado: 59,849 segundos.

## 7. Recuperación de contraseña

Se incorporó un mecanismo de recuperación de contraseña utilizando tokens seguros y persistencia en PostgreSQL.

### Características implementadas

- Generación de tokens aleatorios.
- Almacenamiento mediante hash SHA-256.
- Expiración de 15 minutos.
- Consumo de un solo uso.
- Cambio de contraseña mediante Argon2id.
- Revocación de sesiones anteriores.
- Invalidación de access tokens anteriores.
- Reinicio de intentos fallidos de autenticación.
- Servicio de entrega de correo mediante SMTP.
- Respuestas genéricas para evitar revelar directamente la existencia de cuentas.
- Operaciones de consumo y cambio de contraseña dentro de una misma transacción.

### Endpoints incorporados

| Método | Endpoint | Descripción |
|---|---|---|
| POST | /auth/recuperacion | Solicitar recuperación de contraseña. |
| POST | /auth/restablecer | Restablecer la contraseña mediante un token. |

### Resultados HTTP comprobados

| Operación | HTTP esperado | HTTP obtenido |
|---|---:|---:|
| Registro de usuario | 201 | 201 |
| Inicio de sesión inicial | 200 | 200 |
| Restablecimiento de contraseña | 204 | 204 |
| Reutilización del token | 400 | 400 |
| Login con contraseña antigua | 401 | 401 |
| Access token anterior | 401 | 401 |
| Refresh token anterior | 401 | 401 |
| Login con contraseña nueva | 200 | 200 |
| Consulta de identidad | 200 | 200 |

La prueba prepara el token mediante el repositorio de recuperación y verifica su consumo mediante HTTP contra PostgreSQL real.

El envío SMTP real y el endpoint de solicitud de recuperación no fueron comprobados en esta ejecución.

También queda por verificar específicamente la expiración del token, el consumo concurrente y los límites de solicitudes antes de considerar la funcionalidad apta para producción.

## 8. Códigos HTTP comprobados

| Código | Significado |
|---|---|
| 200 | Operación exitosa. |
| 201 | Recurso creado correctamente. |
| 204 | Operación exitosa sin contenido. |
| 400 | Token de recuperación inválido o utilizado. |
| 401 | Credenciales o tokens inválidos. |
| 403 | Permisos insuficientes. |
| 404 | Recurso inexistente. |
| 409 | Conflicto por duplicidad de registros. |

## 9. Verificación del aislamiento

Archivo: `tests/integration/comprobar_aislamiento.py`

### Comando de ejecución

```bash
uv run python tests/integration/comprobar_aislamiento.py
```

### Comprobaciones realizadas

- Validación de la configuración de Docker Compose.
- Verificación de la propiedad de los contenedores.
- Protección de bases de datos externas.
- Rechazo de volúmenes ajenos al proyecto.
- Rechazo de montajes incorrectos.
- Protección de secretos JWT.
- Validación de puertos locales.
- Limpieza automática ante errores.
- Control de códigos de salida.
- Validación del alcance completo de integración.
- Control de pruebas fallidas, omitidas y suites vacías.

### Resultados obtenidos

Fecha: 29 de noviembre de 2026.

| Indicador | Resultado |
|---|---:|
| Pruebas ejecutadas | 18 |
| Pruebas aprobadas | 18 |
| Pruebas fallidas | 0 |
| Errores | 0 |
| Omitidas | 0 |
| Tiempo de ejecución | 0,117 segundos |

### Evidencia de terminal

```text
----------------------------------------------------------------------
Ran 18 tests in 0.117s

OK
```

Se actualizó la prueba del alcance completo del ejecutor
para considerar la incorporación de la recuperación de
contraseña de un solo uso.

Las comprobaciones de aislamiento y los controles de
errores se mantienen operativos.

### Resumen general de la integración

| Grupo | Ejecutadas | Aprobadas | Fallidas | Errores |
|---|---:|---:|---:|---:|
| Negocio PostgreSQL | 8 | 8 | 0 | 0 |
| Seguridad PostgreSQL | 8 | 8 | 0 | 0 |
| Comprobaciones del ejecutor | 18 | 18 | 0 | 0 |
| **Total** | **34** | **34** | **0** | **0** |

Porcentaje de aprobación: **100%**.

Las 16 pruebas de integración utilizan PostgreSQL real.
Las 18 comprobaciones del ejecutor utilizan pruebas
controladas y simulaciones de errores.

La limpieza real de Docker también fue confirmada
durante la ejecución de integración PostgreSQL.

## 10. Limpieza automática

El ejecutor verifica los recursos antes de iniciar las pruebas y antes de eliminarlos.

La limpieza afecta exclusivamente a los recursos creados por el proyecto de integración.

Evidencia obtenida:

```text
Limpieza verificada: sin contenedores, red ni volumen de la prueba.
```

No se modificaron los contenedores correspondientes a otros proyectos.

Las imágenes y la caché de construcción de Docker se conservan.

## 11. Archivos creados y modificados

| Archivo | Descripción |
|---|---|
| tests/integration/compose.postgresql.yaml | Configuración Docker Compose aislada. |
| tests/integration/ejecutar_postgresql.py | Ejecutor automatizado de integración. |
| tests/integration/comprobar_aislamiento.py | Verificaciones de aislamiento. |
| tests/integration/casos_postgresql.py | Ocho pruebas de negocio. |
| tests/integration/casos_seguridad.py | Ocho pruebas de seguridad. |
| migrations/env.py | Registro del modelo de recuperación. |
| migrations/versions/0004_recuperacion_password.py | Migración de recuperación. |
| src/proyectobackend/models/recuperacion.py | Modelo ORM de recuperación. |
| src/proyectobackend/repositories/recuperacion_repository.py | Persistencia y consumo de tokens. |
| src/proyectobackend/schemas/autenticacion.py | Schemas de recuperación. |
| src/proyectobackend/services/auth_service.py | Lógica de recuperación. |
| src/proyectobackend/services/correo_service.py | Servicio de correo SMTP. |
| src/proyectobackend/routers/auth.py | Endpoints de recuperación. |
| docs/pruebas.md | Documentación y evidencia. |

## 12. Regresión SQLite

Para ejecutar la regresión sin activar los escenarios opcionales de PostgreSQL:

```bash
uv sync --frozen

env -u TEST_ORDENES_POSTGRES_URL -u TEST_PAGINACION_POSTGRES_URL \
  -u TEST_USUARIOS_POSTGRES_URL -u TEST_RECONEXION_DOCKER \
  uv run --no-sync python -B -W error::ResourceWarning -m unittest discover -s tests -t . -v
```

Los nuevos casos PostgreSQL se ejecutan de forma independiente y no interfieren con el descubrimiento de la suite SQLite.

## 13. Evidencia final de integración

Fecha: 29 de noviembre de 2026.

| Grupo | Ejecutadas | Aprobadas | Fallidas | Errores | Omitidas |
|---|---:|---:|---:|---:|---:|
| Negocio PostgreSQL | 8 | 8 | 0 | 0 | 0 |
| Seguridad PostgreSQL | 8 | 8 | 0 | 0 | 0 |
| **Total** | **16** | **16** | **0** | **0** | **0** |

Porcentaje de aprobación: **100%**.

### Evidencia de terminal

```text
Negocio: 8 ejecutadas, 8 aprobadas, 0 fallidas, 0 errores, 0 omitidas.

Seguridad: 8 ejecutadas, 8 aprobadas, 0 fallidas, 0 errores, 0 omitidas.

Integración PostgreSQL aprobada: negocio, autenticación,
refresh y recuperación de un solo uso.

Limpieza verificada: sin contenedores, red ni volumen de la prueba.
```

Se confirmó la aprobación de la ejecución completa. El código de salida mediante `echo $?` no quedó registrado explícitamente.

## 14. Evidencia histórica

### 23 de noviembre de 2026

- 58 pruebas SQLite aprobadas.
- 8 pruebas PostgreSQL de negocio aprobadas.
- 7 comprobaciones de aislamiento aprobadas.
- Sin fallos ni errores registrados.
- Limpieza de recursos confirmada.

### 29 de noviembre de 2026 — Antes de incorporar recuperación

- 105 pruebas descubiertas en la suite existente.
- 104 aprobadas.
- 0 fallidas.
- 0 errores.
- 1 omitida.
- 18 comprobaciones del ejecutor aprobadas.
- Ruff check aprobado.
- Ruff format check aprobado.

Estos resultados corresponden a una versión anterior a la implementación de recuperación de contraseña.

## 15. Referencias a comprobaciones anteriores

El PR #36 corrigió el error HTTP 500 al eliminar vehículos con órdenes asociadas.

Actualmente se devuelve HTTP 409 con el código `VEHICLE_HAS_WORK_ORDERS`.

El archivo `docs/solicitudes.http` contiene 60 solicitudes para REST Client. Estas solicitudes fueron reportadas como aprobadas anteriormente y no se repitieron durante esta ampliación.

Los tres escenarios E2E corresponden a otra tarjeta del proyecto.

## 16. Control de versiones

Repositorio:

https://github.com/cnahuelcoy/backend-2026-grupo-06

Rama:

`test/postgresql-integracion`

Responsable: Matías Salinas.

Los cambios se organizan en cinco commits significativos:

1. Persistencia y migración de recuperación.
2. Servicio y endpoints de recuperación de contraseña.
3. Infraestructura aislada de PostgreSQL.
4. Pruebas automatizadas de negocio y seguridad.
5. Documentación y evidencias de integración.

La integración hacia `main` se realizará mediante Pull Request y revisión del equipo.

## 17. Conclusión

Se completaron y aprobaron los 16 casos automatizados de integración contra PostgreSQL real.

Las pruebas verifican relaciones entre entidades, unicidad, persistencia, autenticación, autorización, rotación de refresh tokens y recuperación de contraseña de un solo uso.

La ejecución se realizó mediante recursos Docker aislados, con migraciones verificadas, seeders y limpieza automática.

El resultado obtenido fue de 16 pruebas aprobadas, sin fallos, errores ni omisiones.

Se mantienen identificadas las verificaciones adicionales pendientes, incluyendo la regresión SQLite posterior a los últimos cambios y la entrega real de correo SMTP.