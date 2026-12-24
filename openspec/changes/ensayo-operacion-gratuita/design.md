# Design

## Context

El repositorio contiene documentación y herramientas de investigación. El [modelo lógico del MVP](../../../discovery/modelo-de-datos.md) orienta C-04. C-02 prepara un circuito aislado con datos de prueba y aprovecha la validación previa de Bzzoiro Free en la LPF 2026. La edición efectiva del piloto y su cobertura siguen por verificar. [Informe de C-01](../archive/2026-11-29-fuente-gratuita-argentina/informe.md)

## Goals / Non-Goals

- Reproducir el mismo circuito de prueba en local y en un entorno alojado, con evidencia suficiente para recomendar una configuración.
- Medir la demora del marcador y de los puntos de prueba, el comportamiento de las tareas programadas y la recuperación del entorno.
- El ensayo usa un alcance acotado a partidos, pronósticos sintéticos y avisos de prueba. El esquema de producción, las cuentas de jugadores, el dominio público y la experiencia del MVP se definen en sus respectivos cambios.

## Decisions

1. **Circuito local.** Vite muestra una pantalla técnica con estado de API y base, marcador, puntos de prueba, última actualización y estado de demora. FastAPI lee PostgreSQL, que conserva la muestra y sus marcas de tiempo. Un evento sintético permite verificar que el gol se guarda, se ve y sobrevive al reinicio. Un final con marcador reglamentario válido permite comprobar los puntos. Una segunda muestra con final incompleto comprueba el estado pendiente.
2. **Fuente y medición.** FastAPI concentra el sondeo con el token en el servidor. Comenzar el ensayo con la cadencia de 30 segundos de C-01 durante los partidos y registrar peticiones reales, paginación, reintentos y cuota. Ante HTTP 429, respetar `Retry-After`. Cotejar las temporadas de la liga 85 y el fixture publicado de la edición efectiva del piloto. Registrar en UTC la referencia del evento, primera recepción, escritura y visibilidad en navegador. Para los puntos, registrar también la primera recepción del final reglamentario válido. Medir los tramos y reportar cuántos casos cumplen el objetivo de cinco minutos. Si la referencia tiene precisión limitada, indicar el intervalo o la diferencia respecto de la publicación y dejar la demora absoluta como pendiente.
3. **Alojamiento.** Definido el 21/12/2026 para 3.1: **Cloudflare Pages + Render Free + Supabase (PostgreSQL + Auth + Cron)**, alineado con la recomendación del Discovery R5 para el MVP. Revisar cuotas, región, conectividad y permisos de ensayo vigentes antes de crear recursos externos o publicar. Medir el primer acceso tras la inactividad y distinguirlo de una prueba con procesos activos. Las pruebas publicadas usan datos sintéticos y recursos aislados. Neon queda como alternativa de base si Supabase deja un criterio sin cumplir (espacio, pausa o conectividad). [Alternativas del Discovery](../../../discovery/discovery.md#86-combinaciones-de-despliegue-y-recomendación-por-etapa)
4. **Tareas y Web Push.** Probar un disparador alojado que pueda invocar al ejecutor aunque la computadora de desarrollo esté apagada. Registrar la hora prevista, la ejecución y la recepción observable. Probar en dispositivos compatibles el permiso, la página cerrada, la instalación en iPhone, la baja, la reprogramación y el reintento. Usar un usuario ficticio y un identificador único por usuario y partido para verificar que dos prodes pendientes generen un aviso agrupado. Comprobar que un pronóstico guardado a tiempo evita el aviso si ya no quedan pendientes.
5. **Recuperación.** Respaldar la base de ensayo, restaurar en un destino separado y comparar registros y relaciones. Medir el tiempo y el punto recuperado. Probar la reversión de la aplicación a una versión conocida y verificar que lea los datos restaurados. Registrar pasos, retención propuesta y resultado en el informe.

## Risks / Trade-offs

- **Edición del piloto sin cobertura comprobada.** Ejecutar el ensayo local con datos sintéticos. Si la API aún no publica la edición, registrar qué falta cotejar y dejar abierto ese criterio.
- **Demora del proveedor, arranque en frío o referencia incompleta.** Registrar los tramos por separado y medir el acceso tras inactividad. Identificar las muestras que permiten comprobar el objetivo completo.
- **Cuotas o entrega Push insuficientes.** Registrar consumos, fallos de entrega y resultado por dispositivo. Estimar viabilidad gratuita a partir de esa evidencia.

## Migration Plan

Ejecutar el circuito local, revisar el plan de publicación y levantar el entorno aislado de ensayo cuando corresponda. Conservar los pasos para restaurar la base, volver a la versión anterior y comprobar el funcionamiento tras la recuperación.

### Stack definido para revisión de 3.1 (21/12/2026)

1. **Monitor (Cloudflare Pages).** Publicar el build estático de `ensayo/frontend` en Cloudflare Pages Free y apuntarlo a la URL pública de FastAPI. Al quedar en orígenes distintos, configurar CORS explícitamente para el origen de Pages (y callbacks de Auth cuando corresponda en el MVP). Verificar cuotas vigentes de compilación y despliegue antes de crear el proyecto. [Límites de Pages](https://developers.cloudflare.com/pages/platform/limits/) · [CORS en FastAPI](https://fastapi.tiangolo.com/tutorial/cors/)
2. **API (Render Free).** Ejecutar FastAPI en un único Web Service gratuito en Virginia. Medir una lectura con el servicio activo y otra tras al menos 15 minutos sin tráfico. Render publica alrededor de un minuto de arranque y 750 horas mensuales por workspace. El sondeo en el proceso de FastAPI se interrumpe al suspenderse el servicio. [Render Free](https://render.com/docs/free) · [Regiones](https://render.com/docs/regions)
3. **Persistencia (Supabase Free).** Probar un proyecto Supabase Free aislado en Norte de Virginia para reducir la distancia entre API y base. Usar TLS y el pooler en modo sesión si el servicio sólo dispone de IPv4. Registrar conectividad, cuotas y el marcador antes y después de un reinicio de FastAPI. Supabase documenta 500 MB por proyecto, pausa por baja actividad durante siete días y ausencia de backups automáticos en Free. Los registros y las credenciales del ensayo quedan en el servidor. [Regiones de Supabase](https://supabase.com/docs/guides/platform/regions) · [Conexión](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Facturación](https://supabase.com/docs/guides/platform/billing-on-supabase) · [Pausa](https://supabase.com/docs/guides/platform/free-project-pausing)
4. **Ejecución programada (Supabase Cron).** Para comprobar el disparo con la computadora apagada en 3.2, probar Supabase Cron con una marca de tiempo sintética y consultar su historial desde otra sesión. Registrar horario UTC previsto y hora de inicio observada. La prueba de entrega Web Push debe medir también la llegada al dispositivo. Render Cron tiene un mínimo mensual de USD 1 por tarea. [Supabase Cron](https://supabase.com/docs/guides/cron) · [Render Cron](https://render.com/docs/cronjobs)

*Estado:* plan de recursos revisado y **aprobado por el usuario el 23/12/2026** para ejecutar 3.1 (creación de cuentas/recursos aislados y publicación). Sin recursos creados al momento de aprobar.

### Plan 3.3 — Web Push en el ensayo (24/12/2026)

Decisiones acordadas con el usuario el 24/12/2026 para 3.3:

- **Alcance de dispositivos.** La prueba se hace con Chrome en Android y Chrome/Edge en Windows, con la pestaña cerrada y con el navegador cerrado. La PWA instalada en iPhone queda pendiente de dispositivo y se registra así en la evidencia. La prueba de permiso, baja y demora se hace sobre el entorno publicado.
- **Protocolo y credenciales.** Web Push estándar con VAPID (P-256), sin cuentas externas ni costo. Claves VAPID generadas localmente: la pública se compila en Cloudflare Pages (`VITE_C02_VAPID_PUBLIC_KEY`, no es secreto) y la privada queda en el entorno de Render (`C02_VAPID_PRIVATE_KEY`, base64url sin cabeceras PEM). El subject es un `mailto:` con formato válido (`C02_VAPID_SUBJECT`). Las suscripciones y los envíos se autorizan con un token de ensayo propio (`C02_PUSH_TOKEN`), que el tester pega una vez en la PWA y se guarda en `localStorage`; `C02_WRITE_TOKEN` no circula en el navegador. Las comparaciones usan `compare_digest`.
- **Backend (`ensayo/backend`).** Dependencia `pywebpush` (se verifica compatibilidad con el Python del ensayo y el de Render). El envío corre fuera del event loop (endpoint `def` o `to_thread`), con `timeout` y `ttl` explícitos y `vapid_claims` nuevo por envío (`pywebpush` lo muta). Las tablas se crean en el `lifespan` como `c02_partido`, sin migraciones manuales:
  - `c02_push_suscripcion`: `id`, `usuario`, `endpoint` único, `p256dh`, `auth`, `user_agent`, `creada_en`, `baja_en`. El alta es upsert por `endpoint`; si la fila estaba dada de baja, limpia `baja_en` y actualiza claves, usuario y `user_agent`.
  - `c02_push_envio`: `id`, `suscripcion_id`, `clave_idempotencia` (no nula), `tipo`, `intento`, `enviado_en`, `status_code`, `error`, `UNIQUE (clave_idempotencia, suscripcion_id, intento)`. En 3.3 la clave identifica al envío de prueba; en 3.4 derivará de usuario, partido, tipo y revisión horaria.
  - Endpoints con Bearer `C02_PUSH_TOKEN`: `POST /api/ensayo/push/suscripcion`, `POST /api/ensayo/push/baja` y `POST /api/ensayo/push/probar`. El de prueba envía un aviso con estampa UTC y registra el código por suscripción; `enviado_en` se registra justo antes de invocar el envío.
  - El `endpoint` debe ser `https://` y de un servicio de push conocido (FCM, Mozilla, Apple, WNS). Nunca se registran en logs el `endpoint` completo ni `p256dh`/`auth`. Un 404/410 del servicio da de baja la suscripción; un 403 se registra como error sin dar de baja.
  - CORS suma `POST` y cabeceras `Authorization` y `Content-Type` para el origen de Pages, sin credenciales.
- **Frontend (`ensayo/frontend`).** PWA mínima: `manifest.webmanifest` (standalone, íconos PNG 192/512 y `apple-touch-icon` 180), `public/sw.js` (`push` con `waitUntil`, `try/catch` al parsear y notificación siempre visible; `notificationclick` enfoca o abre la app) servido con `_headers` para evitar caché agresiva, y sección "Avisos de prueba" en la pantalla técnica con campo de token, Activar avisos y Dar de baja. En el tap de Activar se llama `Notification.requestPermission()` de forma sincrónica antes de cualquier `await` (exigencia de iOS). La clave pública VAPID se convierte de base64url a `Uint8Array`. Se detecta soporte y, en iOS sin instalar, se explica que hay que agregar a inicio.
- **Verificación.** Pruebas de backend con envío simulado (alta y re-alta, auth, validación de endpoint, 404/410 y 403, CORS) y de navegador con permiso y suscripción simulados. Pruebas reales en Android/Chrome y Chrome/Edge en Windows con la página cerrada y el navegador cerrado: se registran hora de envío UTC, recepción y demora, la baja y los dispositivos no probados (iPhone pendiente).

## UI Mockups

Decision: no (excepción solicitada por el usuario para C-02, 10/12/2026).

La pantalla técnica es descartable. Su marcador y su panel de estado pueden servir como referencia para la política visual que trabaja C-06. Usamos como referencias la jerarquía del [marcador de Sofascore](https://www.sofascore.com/football) y la visibilidad de estados y métricas de [Grafana](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/state-timeline/) y [Vercel](https://vercel.com/docs/observability).
