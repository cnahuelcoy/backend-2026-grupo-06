# Validación de la imagen para Kubero UCT

El workflow Backend CI ejecuta Ruff, comprueba el formato, construye Docker,
ejecuta las pruebas con PostgreSQL temporal y exige 85 % de cobertura del backend.
El reporte XML queda en el artefacto "coverage".

En GitHub, protege "main" y exige el check "Validate backend" y una revisión
antes del merge. Primero deja que se ejecute el workflow en el PR para que el
check aparezca al configurar la regla.

Al integrar en "main", el workflow vuelve a validar y publica en GHCR
exactamente la imagen probada, etiquetada con el SHA completo. La referencia
aparece en el resumen del job "Publish validated image". Kubero debe tener
permiso de lectura del paquete si es privado.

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
set -eu
/app/.venv/bin/alembic current
/app/.venv/bin/alembic upgrade 0004
/app/.venv/bin/alembic current --check-heads
/app/.venv/bin/alembic check
```

Verify the log reports revision 0004 and no pending schema differences.
If the job fails, keep the current release serving and investigate with the
database owner. Once it succeeds, configure the recovery signing key, SMTP
settings and public HTTPS URL described in [autenticacion.md](autenticacion.md).
Roll the app to the verified SHA, check readiness and exercise login and
recovery with a team test account. Restore the usual deployment settings after
verification. If the new app fails, restore the previous image and preserve the
two nullable recovery columns. Coordinate any database rollback separately.
