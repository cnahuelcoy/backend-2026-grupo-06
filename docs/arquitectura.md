# Arquitectura y seguridad

"src/proyectobackend/main.py" conecta las rutas y sus dependencias.

| Carpeta | Responsabilidad |
|---|---|
| "routers/" y "schemas/" | Recibir solicitudes, validar datos y devolver respuestas HTTP. |
| "services/" | Coordinar las operaciones del taller y la autenticación. |
| "domain/" | Definir entidades y reglas. |
| "repositories/", "models/" y "database/" | Consultar y guardar datos con SQLAlchemy. |
| "security/" | Verificar contraseñas con Argon2id y gestionar access JWT. |

## Recorridos del código

Los archivos siguientes están dentro de "src/proyectobackend/".

- **Actualizar una orden**. "routers/orden_trabajo_routers.py" recibe el PATCH. "routers/auth_dependencies.py" valida el Bearer y "routers/dependencies.py" entrega el servicio. "services/orden_trabajo_services.py" comprueba las reglas y "repositories/orden_trabajo_repositorio.py" guarda los campos enviados y detecta conflictos.
- **Login y sesiones**. "routers/auth.py" llama a "services/auth_service.py", que usa los repositorios de usuario y sesión y las herramientas de "security/". El refresh viaja en JSON y se guarda como hash. Cada renovación lo reemplaza y reutilizarlo revoca su familia.
- **Recuperación**. "routers/recuperacion.py" delega en "services/recuperacion_service.py", que firma el JWT y envía el correo por SMTP. "repositories/recuperacion_repository.py" consume el permiso, cambia el hash y revoca las sesiones en una transacción.

## Datos y permisos

"usuarios" y "clientes" son independientes. Cada usuario puede tener varias sesiones. La migración "0004" agrega el identificador y la fecha de solicitud de recuperación a "usuarios".

Las rutas del taller requieren Bearer. Operador y admin pueden consultar, crear y actualizar. DELETE requiere admin. Logout revoca el refresh y el access conserva su caducidad. El modo navegador usa refresh en cookie HttpOnly y CSRF en cookie legible y
encabezado. CORS permite orígenes explícitos. Los detalles HTTP están en
"routers/auth.py" y "security/http_config.py".

Los [diagramas del README](../README.md#diagramas-del-sistema) muestran estas relaciones y responsabilidades.
