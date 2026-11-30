# Validación de la imagen para Kubero UCT

El workflow Backend CI ejecuta Ruff, comprueba el formato, construye Docker,
ejecuta las pruebas con PostgreSQL temporal y exige 85 % de cobertura del backend.
El reporte XML queda en el artefacto "coverage".

En GitHub, protege "main" y exige el check "Validate backend" y una revisión
antes del merge. Primero deja que se ejecute el workflow en el PR para que el
check aparezca al configurar la regla.

Al integrar en "main", el workflow vuelve a validar y publica en GHCR
exactamente la imagen probada, etiquetada con el SHA completo. La referencia
aparece en el resumen del job "Publish validated image". En Kubero UCT el paquete debe estar publicado con acceso público.

## Autodespliegue de taller-mecanico

Al publicar, CI también actualiza la etiqueta `latest`. Después de la primera
publicación de esa etiqueta, selecciónala una vez en Kubero y comprueba que el
pod queda listo. Guarda el token de Kubero como secreto de Actions
`KUBERO_TOKEN` y crea la variable de Actions `KUBERO_AUTODEPLOY` con valor
`true`. Desde el próximo merge validado, CI pedirá el reinicio de la app
`taller-mecanico` en el pipeline del mismo nombre y fase `production`.
Un HTTP 200 confirma la solicitud. Comprueba después Swagger y el estado del
pod. Puedes volver al SHA anterior desde Kubero si necesitas revertir.

Para la clase, usar esa referencia en Kubero, configurar PostgreSQL y los
secretos del backend, aplicar "alembic upgrade head" y comprobar el puerto
interno 8000, HTTPS y el acceso con y sin token.


## Release gate for password recovery (0004)

Before merging the recovery PR, coordinate with the database owner. Record the
current app image SHA and take a restorable PostgreSQL backup. Pin the running
workload to that SHA and disable automatic restarts/image updates, including
the repository variable `KUBERO_AUTODEPLOY`, until migration verification is
complete. Keep the previous pods serving traffic.

After CI publishes the approved commit image, run one short-lived migration
job in the application namespace using that **exact SHA image**, the same
database network access and the existing `DATABASE_URL` secret. Override the
job command (working directory `/app`) with:

```sh
sh /app/scripts/migrate_release.sh
```

Verify the log reports revision 0004 and no pending schema differences.
If the job fails, keep the current release serving and investigate with the
database owner. Once it succeeds, configure the recovery signing key, SMTP
settings and public HTTPS URL described in [autenticacion.md](autenticacion.md).
Roll the app to the verified SHA, check readiness and exercise login and
recovery with a team test account. Restore the usual deployment settings after
verification. If the new app fails, keep healthy pods serving and choose a rollback image
verified to start on revision 0004. A previous image that enforces an exact
Alembic head may refuse to start. Coordinate any database rollback separately.


## Comprobación de producción del 29/11/2026

La API está en "https://taller-mecanico.inf.uct.cl", con PostgreSQL en revisión
"0004". El CI de "dce9e4a" (#60) terminó aprobado:
https://github.com/cnahuelcoy/backend-2026-grupo-06/actions/runs/46325724129

Pruebas HTTP realizadas sin mostrar secretos:

| Caso | Resultado |
|---|---|
| API, Swagger, login, identidad y clientes | 200 |
| Identidad sin Bearer | 401 |
| CORS del origen institucional | 200 con origen explícito |
| CORS de origen ajeno | 400 sin autorización CORS |
| Login en modo cookie | 200, refresh HttpOnly y Secure |
| Refresh con CSRF incorrecto | 403 |
| Refresh válido | 200 y rotación de refresh y CSRF |
| Logout | 204 y eliminación de cookies |
| Refresh después de logout | 401 |

El equipo también recibió el correo SMTP y obtuvo 204 al restablecer la
contraseña desde Swagger. El segundo uso y la invalidación de sesiones
deben conservar su evidencia de prueba, sin tokens visibles.

En Kubero se configuraron "REFRESH_COOKIE_SECURE=true",
"REFRESH_COOKIE_SAMESITE=lax" y el origen institucional explícito. La prueba
de cookies se hizo con un cliente HTTP y almacén de cookies. La interacción
visual de un frontend sigue pendiente de ensayo.

### Reversión

Antes de desplegar, anotar el SHA de la imagen que funciona y la revisión
Alembic. Si falla una imagen con el mismo esquema, fijar en Kubero ese SHA
anterior, actualizar y comprobar pod listo, logs y GET "/". Con "latest"
volverá a cambiar la imagen al publicar, por lo que la reversión usa un SHA.

Para una base en "0004", elegir una imagen que incluya esa migración.
El SHA "32f6ff618ad18864b4fee5d206853fb2d539d071" incluye "0004".
La imagen del #48 exige exactamente "0003" y no debe usarse para revertir
una base en "0004". Cambios de esquema requieren un respaldo restaurable
y un procedimiento específico antes de bajar la revisión.

### Persistencia y fallo controlado

El 29/11 se reinició la API en Kubero. El pod cambió de
"web-78f6b9fc6c-785nd" a "web-7b99bbc44c-rcvpd" y quedó listo.
Se compararon los cuatro listados del taller antes y después mediante una
huella SHA-256 calculada sobre JSON normalizado. Los datos fueron idénticos
y el login posterior devolvió 200.

En el PR #61 se introdujo temporalmente una aserción fallida en "5b6b16c".
La ejecución de abajo falló exactamente en esa prueba y el job de publicación
quedó omitido. La prueba temporal se retiró en el commit siguiente.
https://github.com/cnahuelcoy/backend-2026-grupo-06/actions/runs/46327224812

El PR #61 conserva ambas ejecuciones para demostrar fallo y corrección.
La versión con el fallo permanece fuera de main.
