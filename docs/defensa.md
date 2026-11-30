# Preparación de la defensa

## Recorrido de 10 minutos

| Tiempo | Qué mostrar |
|---|---|
| 0–1 min | Problema del taller y relación cliente, vehículo, orden y reparación. |
| 1–2 min | Correcciones de I y II en "retroalimentacion.md". |
| 2–3 min | Capas y recorrido de PATCH en "arquitectura.md". |
| 3–5 min | Login en Kubero, 401 sin token, consulta con 200 y eliminación rechazada al operador con 403. |
| 5–7 min | Recuperación con cuenta de prueba, correo recibido, cambio 204 y segundo uso rechazado con 400. Login anterior rechazado y nuevo aceptado. |
| 7–8 min | Pruebas unitarias, integración y E2E con sus resultados y cobertura. |
| 8–9 min | CI fallido y corregido, imagen GHCR por SHA y pod listo de Kubero. |
| 9–10 min | Persistencia tras reinicio, reversión y preguntas sobre decisiones del equipo. |

Usar máximo 15 diapositivas. Cada integrante debe ensayar el recorrido
completo porque la persona que expone se sortea.

## Evidencias disponibles

- [Pruebas y comandos](pruebas.md), incluidos los siete casos unitarios aislados.
- [CI, producción, persistencia y reversión](ci-kubero.md).
- [Correcciones recibidas](retroalimentacion.md) y [arquitectura](arquitectura.md).
- [Swagger de producción](https://taller-mecanico.inf.uct.cl/docs).
- PR integrados por Carlos (#52, #56 y #60), Rodrigo (#48, #49, #50, #53 y #55),
  Salinas (#51 y #54) y Gonzalo (#57, #58 y #59).

Los PR acreditan integración. La revisión de los cinco commits significativos
por integrante debe usar el tramo definido por el docente y el contenido de los
commits, además del número.

## Antes de crear v1.0

1. Integrar el PR de evidencias #61 cuando su CI corregido esté aprobado.
2. Anotar el SHA de main y verificar su imagen en GHCR y el pod de Kubero.
3. Ensayar el segundo uso del JWT y los tokens de sesiones anteriores con una
   cuenta de prueba. Guardar capturas con secretos ocultos.
4. Contrastar las observaciones de I y II con el informe completo recibido.
5. Ensayar con cronómetro y crear el tag "v1.0" sobre ese main validado.

Estas comprobaciones cierran la preparación. El ensayo de todos los
integrantes y las diapositivas todavía requieren revisión del equipo.
