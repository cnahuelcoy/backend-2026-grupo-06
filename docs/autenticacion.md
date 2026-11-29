# Autenticación

| Ruta | Uso |
|---|---|
| POST "/auth/registro" | Correo y "password" de 12 a 128 caracteres. Crea un operador; no acepta rol ni estado. |
| POST "/auth/login" | Mismos campos. Devuelve "access_token" y "token_type": "bearer". |
| GET "/auth/me" | Consulta la cuenta usando "Authorization: Bearer <access_token>". |

Las contraseñas usan Argon2id; nunca se devuelven en respuestas ni errores.
Los correos se normalizan y son únicos. Cinco fallos bloquean la cuenta durante
15 minutos; los intentos se guardan en BD mediante un UPDATE atómico.
El error de login es el mismo para cuenta inexistente, inactiva o bloqueada.

El access dura 15 minutos por defecto, configurable entre 1 y 30 mediante
"JWT_ACCESS_MINUTES". Usa HS256 y valida firma, algoritmo, "sub", "exp", "iat",
propósito "access" y "ver" contra la versión actual del usuario activo.
Cambiar la contraseña o desactivar la cuenta invalida sus tokens anteriores.

Todas las operaciones del taller requieren Bearer. Operador y admin pueden
consultar, crear y actualizar; solo admin elimina clientes, vehículos o
reparaciones. Sin identidad válida: 401; sin permiso: 403.
En ambos casos el mensaje es "Acceso bloqueado", sin mencionar el rol.

## Configuración y administrador

Generar "JWT_SECRET_KEY" en el archivo ignorado ".env":

```powershell
uv run --no-sync python scripts/configurar_auth.py
```

Con la imagen construida, aplicar "alembic upgrade head" antes de arrancar.
La revisión "0003" añade intentos y bloqueo sin borrar cuentas ni datos del taller.
Completar "ADMIN_EMAIL" y "ADMIN_PASSWORD" en ".env", nunca en ".env.example".
La contraseña debe tener de 12 a 128 caracteres; usar comillas simples si incluye
"$" o "#" para que Compose la interprete literalmente. Luego reconstruir y recrear:

```powershell
docker compose up -d --build backend
```

Al arrancar crea el admin o sincroniza su contraseña con la configuración;
en PostgreSQL guarda solo el hash. Cambiarla invalida los tokens y sesiones
anteriores. Sin cambios conserva el hash, la versión y el bloqueo de login.
Con "ADMIN_PASSWORD" vacío no crea admin. "docker compose restart" no recarga
los cambios de ".env"; hay que recrear el servicio. En Swagger, usar "/auth/login"
y pegar el "access_token" en "Authorize" (HTTPBearer).

"usuarios" es independiente de "clientes". El login devuelve también
"refresh_token". Envía ese valor en el cuerpo JSON de POST "/auth/refresh"
para obtener un nuevo par de tokens o en POST "/auth/logout" para cerrar la
sesión. El refresh dura hasta siete días desde el login. La base guarda
solo su hash y reutilizar un refresh consumido revoca toda su familia.

Cada login inicia una familia independiente. En un cliente con varias pestañas,
coordina una sola renovación a la vez. Si dos peticiones presentan el mismo
refresh, solo una puede rotarlo. La segunda detecta el uso repetido y revoca la
familia, incluido el sucesor. Para esa familia hace falta iniciar sesión otra vez.

El logout devuelve 204 y revoca la renovación de esa familia. El access ya
emitido sirve hasta su vencimiento. Al restablecer la contraseña, cambia la
versión de los tokens de la cuenta y se revocan sus sesiones: tanto los access
como los refresh anteriores dejan de funcionar en todos los dispositivos.

El transporte JSON anterior sigue disponible para Swagger y clientes de API:
login devuelve el refresh token y refresh/logout lo reciben en el cuerpo JSON.
Para una aplicación de navegador, envía "X-Session-Transport: cookie" en
login, refresh y logout. En ese modo, login entrega el refresh en una cookie
HttpOnly y no lo incluye en el JSON. La cookie dura hasta siete días y la base
guarda solo su hash.

Configura "API_ALLOWED_ORIGINS" como una lista separada por comas de orígenes
explícitos, sin rutas ni comodines. El transporte de navegador solo acepta esos
orígenes. Refresh y logout requieren además que "X-CSRF-Token" coincida con la
cookie legible "csrf_token". El refresh usa Path="/auth" y el CSRF usa
Path="/". Login y refresh devuelven el CSRF también en el encabezado
"X-CSRF-Token", expuesto por CORS para el origen permitido. El cliente
conserva el último valor y lo reenvía en refresh y logout con
"credentials: include", incluso cuando su página está en otro origen. La renovación rota las dos cookies; coordina una
sola renovación a la vez entre pestañas. El logout devuelve 204, revoca la
sesión y elimina las cookies. El access conserva su vencimiento.

"REFRESH_COOKIE_SAMESITE" acepta "lax", "strict" o "none"; "none" requiere
"REFRESH_COOKIE_SECURE=true". En producción con HTTPS, configura
"REFRESH_COOKIE_SECURE=true".

Referencia: [ejemplo del profesor](https://github.com/DrSolonius/JWT_auth_backend/tree/feat/aprobacion-cuentas-admin).

## Usuarios de evaluación

Las cuentas de acceso son independientes de los clientes ficticios del taller.
Ni la carga básica ni `--ampliada` crean usuarios, contraseñas o sesiones.
La cantidad de 25 corresponde a las entidades del taller.

Antes de crear cuentas, acordar el entorno de evaluación, su URL y los roles
necesarios. Para comprobar los permisos existentes pueden utilizarse una
cuenta de operador y una de administrador, dedicadas a la evaluación.

1. Preparar una contraseña distinta y aleatoria de entre 12 y 128 caracteres
   para cada cuenta, guardada en un gestor de contraseñas. No reutilizar las
   contraseñas públicas de los ejemplos de Swagger.
2. Para el operador, abrir `/docs` en el entorno acordado y ejecutar
   `POST /auth/registro` con su correo y contraseña. Se espera `201`,
   `rol: operador` y `activo: true`. No enviar un campo `rol`. Si responde
   `409`, comprobar la cuenta existente antes de intentar otra creación.
3. Para el administrador, configurar `ADMIN_EMAIL` y `ADMIN_PASSWORD` en el
   `.env` local privado o en los secretos del despliegue y seguir el arranque
   descrito en «Configuración y administrador». Revisar primero qué cuenta
   administra esa configuración: el arranque puede cambiar su contraseña,
   activarla y asignarle el rol admin. No sustituir una cuenta del equipo sin
   haber acordado ese cambio. La cuenta resultante debe tener `rol: admin`.
4. Iniciar sesión con cada cuenta mediante `POST /auth/login` y comprobar
   `GET /auth/me` con su Bearer: identidad correcta, rol esperado y cuenta
   activa. Consultar `/clientes` para comprobar el acceso al taller. Para
   probar permisos de eliminación, usar exclusivamente registros temporales:
   el operador recibe `403` y el administrador puede eliminarlos.
5. Compartir la URL del entorno, el correo, el rol y la contraseña mediante el
   canal privado acordado con el evaluador. No incluir contraseñas, tokens,
   hashes ni archivos `.env` en documentación, capturas, commits o PR.

La base guarda el hash Argon2id de cada contraseña. Usar HTTPS en el entorno
remoto; las credenciales de las pruebas locales no deben reutilizarse allí.
Registrar como evidencia solo el entorno, los roles comprobados, la fecha y
los códigos de respuesta, sin secretos.

Este procedimiento no acredita que las cuentas ya estén creadas: esa
preparación debe verificarse en el entorno de evaluación acordado.

## Recuperar una cuenta

Configure `RESET_JWT_SECRET` con al menos 32 bytes aleatorios y una clave
distinta de `JWT_SECRET_KEY`. Configure `RESET_SMTP_HOST`, `RESET_SMTP_PORT`,
`RESET_SMTP_FROM` y, si el servidor los exige, `RESET_SMTP_USER` y
`RESET_SMTP_PASSWORD`. El transporte utiliza STARTTLS de forma predeterminada.
Aplique `alembic upgrade head` antes de iniciar la versión nueva.

Configure `RESET_PUBLIC_URL` con la URL HTTPS del despliegue. En desarrollo
el valor predeterminado es `http://localhost:8000`. El enlace del correo abre
Swagger y el código se envía en el cuerpo de la solicitud.

Un POST a `/auth/recuperacion` con el correo devuelve 202. Se emite como máximo
un permiso por cuenta cada cinco minutos. El correo contiene un código válido
durante diez minutos. Envíelo junto con la contraseña nueva a
`/auth/restablecer`. Un 204 indica que se requiere un nuevo login.

Para la prueba de extremo a extremo, use exclusivamente un buzón local aislado:

```powershell
docker run --rm -d --name taller-mailpit -p 127.0.0.1::1025 -p 127.0.0.1::8025 axllent/mailpit:v1.27
$env:RESET_SMTP_PORT = (docker port taller-mailpit 1025).Split(':')[-1]
$env:MAILPIT_HTTP_PORT = (docker port taller-mailpit 8025).Split(':')[-1]
uv run python -m unittest tests.test_recuperacion_correo
docker stop taller-mailpit
```
