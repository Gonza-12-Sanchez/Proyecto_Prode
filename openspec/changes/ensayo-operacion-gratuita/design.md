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
3. **Alojamiento.** Evaluar primero la ruta del borrador con Render Static, FastAPI en Render y PostgreSQL gestionado en Supabase. Revisar cuotas, región, conectividad y permisos de ensayo antes de publicar. Medir el primer acceso tras la inactividad y distinguirlo de una prueba con procesos activos. Las pruebas publicadas usan datos sintéticos y recursos aislados. Un proveedor alternativo se evalúa si la primera ruta deja un criterio sin cumplir. [Alternativas del Discovery](../../../discovery/discovery.md#86-combinaciones-de-despliegue-y-recomendación-por-etapa)
4. **Tareas y Web Push.** Probar un disparador alojado que pueda invocar al ejecutor aunque la computadora de desarrollo esté apagada. Registrar la hora prevista, la ejecución y la recepción observable. Probar en dispositivos compatibles el permiso, la página cerrada, la instalación en iPhone, la baja, la reprogramación y el reintento. Usar un usuario ficticio y un identificador único por usuario y partido para verificar que dos prodes pendientes generen un aviso agrupado. Comprobar que un pronóstico guardado a tiempo evita el aviso si ya no quedan pendientes.
5. **Recuperación.** Respaldar la base de ensayo, restaurar en un destino separado y comparar registros y relaciones. Medir el tiempo y el punto recuperado. Probar la reversión de la aplicación a una versión conocida y verificar que lea los datos restaurados. Registrar pasos, retención propuesta y resultado en el informe.

## Risks / Trade-offs

- **Edición del piloto sin cobertura comprobada.** Ejecutar el ensayo local con datos sintéticos. Si la API aún no publica la edición, registrar qué falta cotejar y dejar abierto ese criterio.
- **Demora del proveedor, arranque en frío o referencia incompleta.** Registrar los tramos por separado y medir el acceso tras inactividad. Identificar las muestras que permiten comprobar el objetivo completo.
- **Cuotas o entrega Push insuficientes.** Registrar consumos, fallos de entrega y resultado por dispositivo. Estimar viabilidad gratuita a partir de esa evidencia.

## Migration Plan

Ejecutar el circuito local, revisar el plan de publicación y levantar el entorno aislado de ensayo cuando corresponda. Conservar los pasos para restaurar la base, volver a la versión anterior y comprobar el funcionamiento tras la recuperación.

### Propuesta de entorno alojado para revisión

1. **Monitor y API.** Publicar el build de `ensayo/frontend` en Render Static y FastAPI en un único servicio gratuito en Virginia. Probar una regla de reescritura de `/api/ensayo/*` al servicio de FastAPI con la misma ruta. Medir una lectura con el servicio activo y otra tras al menos 15 minutos sin tráfico. Render publica alrededor de un minuto de arranque y 750 horas mensuales por workspace. El sondeo en el proceso de FastAPI se interrumpe al suspenderse el servicio. [Render Free](https://render.com/docs/free) · [Regiones](https://render.com/docs/regions) · [Reescrituras](https://render.com/docs/redirects-rewrites)
2. **Persistencia.** Probar un proyecto Supabase Free aislado en Norte de Virginia para reducir la distancia entre API y base. Usar TLS y el pooler en modo sesión si el servicio sólo dispone de IPv4. Registrar conectividad, cuotas y el marcador antes y después de un reinicio de FastAPI. Supabase documenta 500 MB por proyecto y pausa por baja actividad durante siete días. Los registros y las credenciales del ensayo quedan en el servidor. [Regiones de Supabase](https://supabase.com/docs/guides/platform/regions) · [Conexión](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Facturación](https://supabase.com/docs/guides/platform/billing-on-supabase) · [Pausa](https://supabase.com/docs/guides/platform/free-project-pausing)
3. **Ejecución programada.** Para comprobar el disparo con la computadora apagada, probar Supabase Cron con una marca de tiempo sintética y consultar su historial desde otra sesión. Registrar horario UTC previsto y hora de inicio observada. La prueba de entrega Web Push debe medir también la llegada al dispositivo. Render Cron tiene un mínimo mensual de USD 1 por tarea. [Supabase Cron](https://supabase.com/docs/guides/cron) · [Render Cron](https://render.com/docs/cronjobs)

## UI Mockups

Decision: no (excepción solicitada por el usuario para C-02, 10/12/2026).

La pantalla técnica es descartable. Su marcador y su panel de estado pueden servir como referencia para la política visual que trabaja C-06. Usamos como referencias la jerarquía del [marcador de Sofascore](https://www.sofascore.com/football) y la visibilidad de estados y métricas de [Grafana](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/state-timeline/) y [Vercel](https://vercel.com/docs/observability).
