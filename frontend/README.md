# Panel web del taller

Frontend integrado en `src/proyectobackend/static/`, servido por FastAPI en **http://localhost:8000/panel/**. Sin dependencias de frontend. Incluido en el paquete Python y Docker.

## Ejecutar

Preparar `.env`, base y migraciones siguiendo el README principal. Sobre una base ya preparada:

```powershell
docker compose up -d --build backend
```

Abrir `/panel/` en el mismo servidor de la API. No usar Live Server ni un servidor estático independiente. No hace falta ampliar CORS.

## Acceso

- Login obligatorio con cuenta existente. El rol se consulta en `/auth/me`, no se elige en la pantalla.
- Operador: consultar, crear y editar en los cuatro módulos.
- Administrador: lo anterior y eliminar clientes, vehículos y reparaciones. La API no permite eliminar órdenes.
- El backend verifica permisos en cada operación. Sin Bearer válido no entrega datos.
- Para preparar cuentas, seguir `docs/autenticacion.md`. No se incluyen credenciales.
- Access y refresh quedan solo en memoria de cada pestaña mediante el transporte JSON de la API. La renovación se coordina para evitar solicitudes duplicadas. Recargar exige iniciar sesión nuevamente. Cerrar sesión revoca el refresh y limpia la vista.
- No se guardan tokens, contraseñas ni datos del taller en localStorage/sessionStorage. Usar HTTPS al desplegar remotamente.

## Alcance

Diseño para computador; búsqueda local, filtro de estado, creación, edición y eliminaciones con confirmación para admin. Consulta todas las páginas de clientes y órdenes. No incluye registro, recuperación ni gestión de cuentas desde el panel.

## Validación

```powershell
uv sync --frozen
uv run --no-sync python -B -m unittest discover -s tests -t .
```

Comprobar login con ambos roles en un entorno aislado y sin sesión. No probar eliminaciones sobre datos reales.
