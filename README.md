# Proyecto Backend - Taller Mecánico

## Panel web

Interfaz para computador en **http://localhost:8000/panel/**, servida por la API.
Requiere iniciar sesión como operador o administrador. El operador consulta,
crea y edita; el administrador también elimina clientes, vehículos y reparaciones.
Sobre una base ya preparada, reconstruir con `docker compose up -d --build backend`.
Instrucciones en [frontend/README.md](frontend/README.md).

Proyecto orientado al desarrollo de una API REST para apoyar la gestión de un taller mecánico.

## Problema a trabajar

Los talleres mecánicos pequeños suelen registrar la información de sus clientes, vehículos, órdenes de trabajo y reparaciones de forma manual o poco organizada. Esto dificulta el seguimiento de los trabajos realizados, el estado de las reparaciones y el historial de cada vehículo.

El proyecto busca centralizar esta información en un sistema que permita gestionarla de manera más ordenada y eficiente.

## Integrantes

| Nombre | Correo institucional | Responsabilidad |
|---|---|---|
| **Carlos Nahuelcoy** | cnahuelcoy2026@alu.uct.cl | Clientes, integración, Docker y documentación. |
| **Gonzalo Albornoz** | galbornoz2026@alu.uct.cl | Reparaciones y seeders. |
| **Rodrigo Sevilla** | rsevilla2026@alu.uct.cl | Vehículos y migraciones con Alembic. |
| **Matías Salinas** | matias.salinas2026@alu.uct.cl | Órdenes de trabajo y pruebas automatizadas. |

## Módulos del sistema

El sistema se divide en cuatro módulos principales:

- **Clientes:** registro y administración de los datos de los clientes.
- **Vehículos:** gestión de los vehículos asociados a cada cliente.
- **Órdenes de Trabajo:** registro y seguimiento de los trabajos realizados a los vehículos.
- **Reparaciones:** administración de las reparaciones asociadas a cada orden de trabajo.

Los módulos se relacionan de la siguiente manera:

`Cliente → Vehículo → Orden de Trabajo → Reparación`

## Estructura del proyecto

El proyecto está organizado por capas para separar las responsabilidades del sistema.

```text
backend-2026-grupo-06/
├── docs/
│   ├── diagramas/
│   │   ├── arquitectura-capas.svg
│   │   ├── erd-postgresql.svg
│   │   └── uml-dominio.svg
│   ├── migraciones.md
│   ├── pruebas.md
│   ├── seeders.md
│   └── solicitudes.http
├── migrations/
│   ├── versions/
│   │   ├── 0001_esquema_inicial.py
│   │   ├── 0002_usuarios_sesiones.py
│   │   └── 0003_intentos_login.py
│   ├── env.py
│   └── script.py.mako
├── scripts/
│   └── seed_db.py
├── src/
│   └── proyectobackend/
│       ├── database/
│       ├── domain/
│       ├── models/
│       ├── repositories/
│       ├── routers/
│       ├── schemas/
│       ├── services/
│       └── main.py
├── tests/
│   ├── __init__.py
│   ├── soporte_api.py
│   ├── test_clientes.py
│   ├── test_integracion.py
│   └── test_revision_final.py
├── .dockerignore
├── .env.example
├── .gitignore
├── alembic.ini
├── compose.yaml
├── Dockerfile
├── pyproject.toml
├── README.md
└── uv.lock
```

**Organización principal:**

- `routers/`: recibe las solicitudes HTTP y entrega las respuestas.
- `routers/dependencies.py`: compone los cuatro servicios para inyectarlos con
  `Depends`. Permite sustituirlos mediante `app.dependency_overrides` en pruebas.
- `schemas/`: define los DTO y las validaciones con Pydantic.
- `domain/`: contiene las entidades y reglas del dominio.
- `services/`: implementa la lógica de negocio.
- `repositories/`: administra el acceso a los datos.
- `models/`: define los modelos de SQLAlchemy.
- `database/`: configura la conexión a la base de datos.
- `migrations/`: contiene las migraciones de Alembic.
- `scripts/`: permite cargar datos iniciales.
- `tests/`: contiene las pruebas automatizadas.
- `docs/`: contiene documentación técnica y solicitudes HTTP de prueba.

## Arquitectura

El backend utiliza una arquitectura por capas basada en el siguiente flujo:

`Cliente HTTP → Router → Service → Repository → Base de datos`

Esta separación permite mantener las rutas independientes de la lógica de negocio y del almacenamiento.

La persistencia se realiza mediante SQLAlchemy, utilizando PostgreSQL en Docker y SQLite como alternativa para desarrollo local y pruebas.

Un ejemplo de recorrido es "PATCH /ordenes-trabajo/1" con
`{"kilometraje_ingreso": 30000}`, sobre una base de prueba con el seeder:

| Paso | Archivo dentro de src/proyectobackend/ |
|---|---|
| Valida el DTO y recibe el PATCH | schemas/orden_trabajo_schemas.py y routers/orden_trabajo_routers.py |
| Inyecta OrdenTrabajoService | routers/dependencies.py |
| Comprueba la orden y sus reglas | services/orden_trabajo_services.py, método actualizar |
| Guarda los campos enviados y detecta conflictos | repositories/orden_trabajo_repositorio.py, método actualizar |

El router devuelve 200 con la orden, 404 si no existe y 409 si hay un conflicto.
El recorrido de login, refresh y recuperación, junto con las responsabilidades de cada capa,
se detalla en [Arquitectura y seguridad](docs/arquitectura.md).
El PATCH también valida Bearer en "routers/auth_dependencies.py" antes de ejecutar el servicio.

## Diagramas del sistema

### UML de clases

Representa las entidades del taller, Usuario y Sesion, y las responsabilidades de seguridad.

![UML de clases](docs/diagramas/uml-dominio.svg)

### Diagrama entidad-relación

Muestra las tablas, claves y relaciones, incluidos usuarios, sesiones y recuperación hasta "0004".

![Diagrama entidad-relación](docs/diagramas/erd-postgresql.svg)

### Arquitectura por capas

Muestra el recorrido de una solicitud desde la API hasta PostgreSQL.

![Arquitectura por capas](docs/diagramas/arquitectura-capas.svg)

## Dependencias actuales

El proyecto utiliza las siguientes dependencias y tecnologías:

- Python >= 3.13
- FastAPI >= 0.141.1
- Pydantic >= 2.13.5
- SQLAlchemy >= 2.1.4
- Uvicorn >= 0.52.4
- Alembic >= 1.16
- Psycopg >= 3.3.6
- PostgreSQL 17
- SQLite
- Docker y Docker Compose
- unittest (biblioteca estándar de Python)

La gestión de dependencias y del entorno del proyecto se realiza mediante `uv`.

## Instalación y ejecución con Docker

El proyecto utiliza Docker Compose para ejecutar tres contenedores para FastAPI, PostgreSQL 17 y Adminer.

### Requisitos

- Git
- Docker Desktop con Docker Compose

### Configuración

Clonar el repositorio:

```powershell
git clone https://github.com/cnahuelcoy/backend-2026-grupo-06.git
cd backend-2026-grupo-06
```

Crear el archivo de variables de entorno:

```powershell
Copy-Item .env.example .env
```

Configurar las variables de `.env`:

| Variable | Uso |
|---|---|
| POSTGRES_USER | Usuario de PostgreSQL. |
| POSTGRES_PASSWORD | Contraseña propia; este Compose admite directamente letras, números y guiones. |
| POSTGRES_DB | Nombre de la base del taller. |
| JWT_SECRET_KEY | Secreto aleatorio de firma, generado por el comando siguiente. |
| JWT_ACCESS_MINUTES | Duración del access, de 1 a 30 minutos; por defecto 15. |
| ADMIN_EMAIL | Correo del administrador, configurado solo en `.env`. |
| ADMIN_PASSWORD | Contraseña inicial del admin; vacía no crea la cuenta. Solo su hash se guarda en PostgreSQL. |

No publicar `.env`. La API recibe `DATABASE_URL` desde Compose; no necesita
configurarse por separado. Para ejecutar con Docker no hace falta instalar
Python ni `uv` en el computador.

### Iniciar el proyecto por primera vez

Con Docker Desktop iniciado, ejecutar en este orden sobre una base nueva:

```powershell
docker run --rm -v "${PWD}:/workspace" -w /workspace python:3.13-slim python scripts/configurar_auth.py
docker compose build backend
docker compose up -d --wait db
docker compose run --rm backend uv run --no-sync alembic upgrade head
docker compose run --rm backend uv run --no-sync python scripts/seed_db.py
docker compose up -d backend
docker compose ps
```

La API y el seeder requieren el esquema de PostgreSQL en la revisión actual.
El modo `--verificar` solo consulta los datos.

Se esperan dos registros iniciales por tabla. El seeder se puede repetir sin
duplicarlos. En una base existente, revisar las migraciones antes de aplicar
estos pasos; no borrar el volumen. Para revisar fallos de arranque:

```powershell
docker compose logs --tail 50 backend db
```

### Acceder a la API

- **API:** http://localhost:8000
- **Swagger/OpenAPI:** http://localhost:8000/docs

Desde Swagger se pueden consultar los endpoints, revisar los esquemas y realizar solicitudes directamente desde el navegador.

### Ver la base desde Adminer

```powershell
docker compose up -d db adminer
```

Abre http://localhost:8080 y selecciona "PostgreSQL". Usa "db" como servidor,
el usuario y la contraseña de PostgreSQL de ".env", y "POSTGRES_DB" como base.
Abre el esquema "public" para consultar las tablas y los registros del seeder.
El visor está disponible en este equipo y requiere las credenciales de PostgreSQL.

Para contrastar con el cliente creado en Swagger, ejecuta en Adminer:

```sql
SELECT current_database();
SELECT id, nombre, apellido FROM public.clientes ORDER BY id;
```

Reinicia solo el visor con "docker compose restart adminer" y vuelve a consultar.
Los registros se guardan en el volumen de PostgreSQL.


Verificación local del 29/11/2026 en el proyecto aislado "taller-visor-qa":
Adminer aceptó el login PostgreSQL y mostró las tablas. Tras recrear el
contenedor de la API, los dos clientes conservaron exactamente sus datos y
las cuatro tablas del taller mantuvieron dos registros cada una. La API
volvió a responder 200 y Adminer siguió permitiendo consultar la base.

### Consultar PostgreSQL desde VS Code o pgAdmin

Crear una conexión **PostgreSQL** y abrir las tablas del esquema `public`:

| Campo | Valor |
|---|---|
| Host | `127.0.0.1` |
| Puerto | `15432` |
| Base de datos | `POSTGRES_DB` de `.env` |
| Usuario | `POSTGRES_USER` de `.env` |
| Contraseña | `POSTGRES_PASSWORD` de `.env` |

La API y Swagger usan `8000:8000`. PostgreSQL publica `15432:5432`;
la API se conecta internamente a `db:5432`.
El archivo SQLite `taller_mecanico.db` es una base distinta.

En la extensión de PostgreSQL de VS Code, crear la conexión con esos valores,
expandir "public" y abrir una consulta SQL. Ejecutar también desde pgAdmin si
se prefiere ese visor; no abrir el archivo SQLite para consultar PostgreSQL.

```sql
SELECT current_database(), current_user;
SELECT (SELECT count(*) FROM clientes) AS clientes,
       (SELECT count(*) FROM vehiculos) AS vehiculos,
       (SELECT count(*) FROM ordenes_trabajo) AS ordenes,
       (SELECT count(*) FROM reparaciones) AS reparaciones;
```

Una instalación nueva con el seeder devuelve 2 por tabla. La base del equipo
puede tener más registros. Comprobar también "GET /clientes" en Swagger.
Evidencias en [docs/retroalimentacion.md](docs/retroalimentacion.md).

### Detener el proyecto

```powershell
docker compose down
```

Los datos de PostgreSQL se conservan en un volumen persistente.

En ejecuciones posteriores, cuando la base ya esté preparada, basta con:

```powershell
docker compose up -d
```

## Migraciones de base de datos

El proyecto utiliza Alembic para administrar las migraciones. La migración inicial `0001` crea las tablas de clientes, vehículos, órdenes de trabajo y reparaciones, incluyendo sus relaciones y restricciones.

Para comprobar las migraciones:

```powershell
docker compose exec backend uv run --no-sync alembic current
docker compose exec backend uv run --no-sync alembic check
```

Se espera `0003 (head)` y `No new upgrade operations detected.`. Las revisiones `0002` y `0003` añaden usuarios, sesiones y control de intentos de login. Ver [autenticación y creación del administrador](docs/autenticacion.md).

Si las tablas ya existían sin historial de Alembic, respaldar y revisar el esquema siguiendo [migraciones.md](docs/migraciones.md#si-la-base-ya-fue-creada-con-create_all).

Más información en [docs/migraciones.md](docs/migraciones.md).

## Datos iniciales (Seeders)

El proyecto incluye un seeder que carga dos clientes, dos vehículos, dos órdenes de trabajo y dos reparaciones relacionadas.

Para ejecutarlo con Docker:

```powershell
docker compose exec backend uv run --no-sync python scripts/seed_db.py
```

Para verificar los registros:

```powershell
docker compose exec backend uv run --no-sync python scripts/seed_db.py --verificar
```

El seeder está preparado para ejecutarse nuevamente sin duplicar sus datos iniciales. También permite comprobar el rollback ante un error controlado.

Estas pruebas y los datos utilizados se explican en [docs/seeders.md](docs/seeders.md).

### Carga ampliada de datos

Para cargar 25 registros ficticios por entidad:

```powershell
docker compose exec backend uv run --no-sync python scripts/seed_db.py --ampliada
```

La carga conserva las dos semillas básicas y agrega los registros restantes hasta completar 25 semillas por entidad, sin generar duplicados.

Para verificar los registros y sus relaciones:

```powershell
docker compose exec backend uv run --no-sync python scripts/seed_db.py --ampliada --verificar
```


## Pruebas automatizadas

El proyecto utiliza `unittest`. Los resultados por nivel y la cobertura del commit
validado se publican en el resumen de GitHub Actions y su artefacto "coverage".

Las pruebas comprueban las operaciones de los cuatro módulos, validaciones de datos, códigos de respuesta HTTP, filtros, ordenamiento, paginación, relaciones entre entidades y persistencia después de reiniciar la API.

Para ejecutarlas localmente se requiere Python 3.13 o superior y `uv`.

Desde la raíz del repositorio, instalar las dependencias:

```powershell
uv sync --frozen
```

Ejecutar las pruebas:

```powershell
uv run --no-sync python -B -W error::ResourceWarning -m unittest discover -s tests -t . -v
```

**Resultado de la verificación en Windows con la prueba Docker habilitada:**

```text
Ran 103 tests

OK
```

Por defecto, la suite usa SQLite temporal o servicios sustituidos. El caso de
reinicio con Docker es opcional y usa contenedores aislados; ver docs/pruebas.md.

También se pueden ejecutar desde Docker:

```powershell
docker compose exec backend uv run --no-sync python -B -m unittest discover -s tests -t . -v
```

Para ejecutar solo las comprobaciones de paginación y concurrencia:

```powershell
uv run --no-sync python -m unittest tests.test_paginacion_sql tests.test_concurrencia_ordenes -v
```

El detalle y la activación del caso Docker están en [docs/pruebas.md](docs/pruebas.md).
Registro, login, JWT y permisos están en [autenticacion.md](docs/autenticacion.md).
Refresh, recuperación, CI y despliegue institucional siguen en sus tarjetas.

## Pruebas HTTP con REST Client

El archivo [docs/solicitudes.http](docs/solicitudes.http) contiene **60 solicitudes HTTP** para probar los endpoints de Clientes, Vehículos, Órdenes de Trabajo y Reparaciones.

Utilizamos la extensión **REST Client** de VS Code como alternativa a Postman. Las solicitudes incluyen casos correctos, errores de validación y comprobaciones de reglas de negocio.

### Ejecutar las solicitudes

**1. Iniciar una API temporal**

Con Python y `uv` instalados, ejecutar desde la raíz del proyecto:

```powershell
uv run --no-sync python -B scripts/probar_api_local.py
```

La terminal mostrará una dirección como esta:

```text
URL: http://127.0.0.1:62977
```

El puerto se asigna automáticamente y puede cambiar en cada ejecución.
El comando prepara un admin de prueba y su token en `docs/.env`, ignorado por Git.
REST Client lee ese Bearer automáticamente; se elimina al cerrar la prueba.

**2. Configurar la dirección en REST Client**

Abrir `docs/solicitudes.http` y reemplazar temporalmente:

```http
@baseUrl = http://127.0.0.1:1
```

por la URL indicada en la terminal.

**3. Enviar las solicitudes**

Mantener la API funcionando y utilizar **Send Request** en VS Code. Las solicitudes deben ejecutarse en orden, ya que algunas utilizan los ID creados anteriormente.

Al terminar, restaurar `@baseUrl = http://127.0.0.1:1` y presionar Enter en la terminal para cerrar la API temporal.

Esta forma de probar utiliza una base SQLite independiente, sin modificar PostgreSQL.

## Endpoints de la API

La API implementa operaciones REST sobre los cuatro módulos.

| Método | Endpoint | Descripción |
|---|---|---|
| POST | `/clientes` | Crear cliente. |
| GET | `/clientes` | Listar clientes. |
| GET | `/clientes/{cliente_id}` | Consultar cliente por ID. |
| PATCH | `/clientes/{cliente_id}` | Actualizar cliente. |
| DELETE | `/clientes/{cliente_id}` | Eliminar cliente. |
| POST | `/vehiculos/` | Crear vehículo. |
| GET | `/vehiculos/` | Listar vehículos. |
| GET | `/vehiculos/{vehiculo_id}` | Consultar vehículo por ID. |
| PATCH | `/vehiculos/{vehiculo_id}` | Actualizar vehículo. |
| DELETE | `/vehiculos/{vehiculo_id}` | Eliminar vehículo. |
| POST | `/ordenes-trabajo` | Crear orden de trabajo. |
| GET | `/ordenes-trabajo` | Listar órdenes de trabajo. |
| GET | `/ordenes-trabajo/{orden_id}` | Consultar orden por ID. |
| PATCH | `/ordenes-trabajo/{orden_id}` | Actualizar orden de trabajo. |
| POST | `/reparaciones/` | Crear reparación. |
| GET | `/reparaciones/` | Listar reparaciones. |
| GET | `/reparaciones/{reparacion_id}` | Consultar reparación por ID. |
| PATCH | `/reparaciones/{reparacion_id}` | Actualizar reparación. |
| DELETE | `/reparaciones/{reparacion_id}` | Eliminar reparación. |

Los detalles de cada endpoint, sus parámetros, DTO y respuestas HTTP están disponibles en Swagger.

### Filtrado, ordenamiento y paginación

Clientes filtra por nombre exacto sin distinguir mayúsculas; Órdenes, por estado.
SQL aplica filtro, orden y paginación, con desempate por ID ascendente.
"pagina" empieza en 1 y "limite" admite de 1 a 100. "total" y "total_paginas"
se calculan sobre los resultados filtrados. Una página fuera de rango devuelve
"items" vacío; sin coincidencias, los totales son 0.

Ejemplo de consulta de clientes:

```http
GET /clientes?nombre=ana&ordenar_por=apellido&direccion=asc&pagina=1&limite=10
```

Ejemplo de consulta de órdenes de trabajo:

```http
GET /ordenes-trabajo?estado=pendiente&ordenar_por=fecha_ingreso&direccion=desc&pagina=1&limite=10
```

### Validaciones y reglas de negocio

Entre las principales reglas implementadas se encuentran:

- El correo electrónico de un cliente no puede repetirse.
- La patente de un vehículo debe ser única.
- Un vehículo debe estar asociado a un cliente existente.
- Una orden de trabajo debe estar asociada a un vehículo existente.
- Una reparación debe pertenecer a una orden de trabajo existente.
- Una orden finalizada no puede volver a un estado anterior.
- No se puede eliminar un cliente que tenga vehículos asociados.
- No se puede eliminar un vehículo que tenga órdenes de trabajo asociadas.
- Los kilometrajes y costos no pueden ser negativos.
- La fecha de una reparación no puede ser futura.

La API utiliza códigos HTTP como `200`, `201`, `204`, `400`, `404`, `409` y `422`, según el resultado de cada operación.

## Documentación de la API

FastAPI genera automáticamente la documentación interactiva mediante Swagger/OpenAPI.

Con el backend funcionando, se puede acceder a:

**http://localhost:8000/docs**

Desde esta interfaz se pueden consultar los modelos de entrada y salida, ejecutar endpoints y comprobar sus respuestas.

## Defensa y evidencias

El [recorrido de defensa](docs/defensa.md) reúne la demostración de 10 minutos,
las evidencias y las comprobaciones para cerrar "v1.0".
