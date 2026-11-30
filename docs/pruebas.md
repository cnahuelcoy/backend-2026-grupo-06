
# Pruebas de la API

## 1. Objetivo

Verificar el funcionamiento de la API del Taller Mecánico mediante pruebas automatizadas de negocio, persistencia, autenticación y seguridad.

La integración corresponde al punto 5.7 del proyecto y utiliza PostgreSQL aislado mediante Docker Compose, conservando la suite de regresión SQLite.

## 2. Correcciones del PR #51

- Resolución de conflictos con main.
- Conservación de la recuperación de contraseña del PR #49.
- Eliminación de la implementación y migración duplicadas.
- Adaptación de las pruebas de recuperación mediante Mailpit.
- Verificación de una única revisión final de Alembic.
- Conservación de las 16 pruebas de integración PostgreSQL.

## 3. Requisitos

- Python 3.13.
- UV.
- Docker.
- Docker Compose.

## 4. Comandos de ejecución

### Suite general

```bash
uv sync --frozen
uv run --no-sync python -B -W error::ResourceWarning -m unittest discover -s tests -t . -v
```

### Integración PostgreSQL

```bash
sudo -v
uv run python tests/integration/ejecutar_postgresql.py --sudo
```

### Validación de aislamiento

```bash
uv run python tests/integration/comprobar_aislamiento.py
```

### Calidad y formato

```bash
uv run ruff check src tests scripts migrations
uv run ruff format --check src tests scripts migrations
```

### Migraciones

```bash
uv run alembic heads
```

Resultado:

```text
0004 (head)
```

## 5. Entorno aislado

La integración utiliza los siguientes servicios:

- PostgreSQL: almacenamiento de datos de prueba.
- Backend: ejecución de la API.
- Mailpit: recepción de correos de recuperación.

Cada ejecución utiliza un proyecto Docker independiente, credenciales de prueba, secretos JWT exclusivos, una red aislada y un volumen propio.

PostgreSQL no publica su puerto directamente en el host. El backend y Mailpit utilizan puertos dinámicos locales.

## 6. Pruebas de negocio

Archivo: `tests/integration/casos_postgresql.py`

| Prueba | Resultado |
|---|---|
| Cadena HTTP y relaciones | Aprobada |
| Correo duplicado | Aprobada |
| Patente duplicada | Aprobada |
| Persistencia tras reinicio | Aprobada |
| Reparación con orden inexistente | Aprobada |
| Unicidad en repositorios | Aprobada |
| Lectura de relaciones | Aprobada |
| Seeder idempotente | Aprobada |

Resultado:

```text
Ran 8 tests in 10.731s
OK
```

## 7. Pruebas de seguridad

Archivo: `tests/integration/casos_seguridad.py`

| Prueba | Resultado |
|---|---|
| Registro, autenticación y persistencia | Aprobada |
| Correo normalizado y único | Aprobada |
| Credenciales inválidas | Aprobada |
| Bearer obligatorio y permisos | Aprobada |
| Persistencia de refresh tras reinicio | Aprobada |
| Rotación y reutilización de refresh | Aprobada |
| Logout idempotente | Aprobada |
| Recuperación de contraseña de un solo uso | Aprobada |

Resultado:

```text
Ran 8 tests in 32.015s
OK
```

## 8. Recuperación de contraseña

Se utiliza la implementación oficial del PR #49.

Características:

- Token JWT firmado mediante HS256.
- Expiración de 10 minutos.
- Persistencia del identificador JTI.
- Consumo de un solo uso.
- Revocación de sesiones anteriores.
- Cambio seguro de contraseña.
- Recepción de correos mediante Mailpit durante las pruebas.

La migración oficial es:

`migrations/versions/0004_recuperacion.py`

### Endpoints verificados

| Método | Endpoint | HTTP |
|---|---|---|
| POST | /auth/recuperacion | 202 |
| POST | /auth/restablecer | 204 |
| POST | /auth/restablecer con token utilizado | 400 |
| POST | /auth/login con contraseña anterior | 401 |
| POST | /auth/login con contraseña nueva | 200 |
| POST | /auth/refresh con token revocado | 401 |
| GET | /auth/me con access anterior | 401 |

La recuperación se verificó mediante solicitudes HTTP, PostgreSQL real y un buzón Mailpit aislado.

El envío de correo SMTP hacia destinatarios reales de producción no fue comprobado.

## 9. Verificación del aislamiento

Archivo: `tests/integration/comprobar_aislamiento.py`

Resultado:

```text
Ran 18 tests in 0.068s
OK
```

Se verificaron las restricciones de configuración, protección de recursos externos, control de errores y limpieza del entorno.

## 10. Suite general

Resultado obtenido el 29 de noviembre de 2026:

```text
Ran 107 tests in 72.951s
OK (skipped=2)
```

- 105 pruebas aprobadas.
- 0 fallos.
- 0 errores.
- 2 pruebas omitidas.

Las pruebas omitidas fueron:

- Reconexión PostgreSQL: requiere `TEST_RECONEXION_DOCKER=1`.
- Recuperación por correo: requiere Mailpit local configurado.

Estas omisiones corresponden a la suite general y no a las 16 pruebas de integración PostgreSQL ejecutadas por separado.

## 11. Calidad y formato

Resultado de Ruff Check:

```text
All checks passed!
```

Resultado de Ruff Format:

```text
80 files already formatted
```

## 12. Limpieza automática

El ejecutor elimina los recursos pertenecientes exclusivamente al proyecto de integración.

Resultado registrado:

```text
Limpieza verificada: sin contenedores, red ni volumen de la prueba.
```

## 13. Archivos de integración

| Archivo | Descripción |
|---|---|
| tests/integration/compose.postgresql.yaml | Entorno Docker aislado |
| tests/integration/ejecutar_postgresql.py | Ejecutor de integración |
| tests/integration/comprobar_aislamiento.py | Pruebas de aislamiento |
| tests/integration/casos_postgresql.py | Pruebas de negocio |
| tests/integration/casos_seguridad.py | Pruebas de seguridad |
| docs/pruebas.md | Documentación y resultados |

## 14. Resultados finales

Fecha: 29 de noviembre de 2026.

| Grupo | Descubiertas | Aprobadas | Fallidas | Errores | Omitidas |
|---|---:|---:|---:|---:|---:|
| Negocio PostgreSQL | 8 | 8 | 0 | 0 | 0 |
| Seguridad PostgreSQL | 8 | 8 | 0 | 0 | 0 |
| Aislamiento | 18 | 18 | 0 | 0 | 0 |
| Suite general | 107 | 105 | 0 | 0 | 2 |
| **Total** | **141** | **139** | **0** | **0** | **2** |

Las 16 pruebas PostgreSQL fueron ejecutadas localmente de forma independiente de GitHub Actions.

## 15. Control de versiones

Repositorio: cnahuelcoy/backend-2026-grupo-06

Rama: `test/postgresql-integracion`

Pull Request: #51

Responsable: Matías Salinas.

Commit de corrección: `3172308`

Se conserva el historial de trabajo de la rama y se incorporan los cambios oficiales de main.

## 16. Conclusión

Se completaron las correcciones solicitadas para el PR #51.

Las 16 pruebas de integración PostgreSQL fueron aprobadas sin fallos, errores ni omisiones. También se verificaron las pruebas de aislamiento, la suite general, Ruff y las migraciones Alembic.

Se obtuvieron 139 pruebas aprobadas de 141 descubiertas, con dos omisiones opcionales y ningún fallo.

Los cambios quedan disponibles para revisión del equipo, sin realizar el merge final ni desplegar en Kubero.


## Informe de cobertura de CI

Desde la raíz, ejecute `uv sync --locked` y `uv run python -m scripts.report_coverage`.
El mismo comando que usa CI genera `coverage.xml` y `coverage-summary.md`.
GitHub Actions muestra la tabla en el resumen de la ejecución y conserva ambos
archivos en el artefacto **coverage**. La tabla informa pruebas aprobadas,
fallos/errores, omisiones y porcentaje de líneas por nivel.

* **Unit** ejercita reglas de autenticación con dependencias en memoria.
* **E2E** recorre flujos completos del taller y de recuperación por correo.
* **Integration** reúne las demás pruebas descubiertas: HTTP, bases de datos,
  migraciones, dependencias y reinicios. Las nuevas clases entran en este grupo
  por defecto. El programa usa una sola vez cada prueba de la suite de CI.

Cada grupo usa archivos de cobertura temporales independientes. La configuración
`patch = ["subprocess"]` instrumenta también los procesos Python locales de la
API. El total cuenta la unión de líneas ejecutadas sobre `src/proyectobackend`;
una línea cubierta por varios niveles cuenta una vez. No se omiten archivos
de ese paquete. Tests, scripts operativos y revisiones de Alembic están fuera
del denominador. Los procesos dentro de Docker se verifican funcionalmente;
sus líneas internas no se atribuyen al proceso Python del host. La batería
Compose independiente documentada arriba conserva su informe separado.

El comando devuelve 1 si falla una prueba y 2 si la cobertura global queda
por debajo del 85 %. En local, las pruebas que requieren servicios externos
pueden aparecer como omitidas. CI configura PostgreSQL, Docker y Mailpit.

## Pruebas unitarias de seguridad

Comando independiente, ejecutado el 29/11/2026 sobre "dce9e4a":

```powershell
uv run --no-sync python -B -W error::ResourceWarning -m unittest tests.test_autenticacion.TestSeguridadAuth -v
```

Resultado: 7 pruebas aprobadas, 0 fallos, 0 errores y 0 omisiones.
Cubren Argon2id, access válido, firma/algoritmo/propósito/expiración inválidos,
claims incompletos, configuración JWT, registro de operador y credenciales
de cuenta inexistente. El repositorio se sustituye con un Mock y los casos
de expiración construyen claims vencidos, sin esperar al reloj.
