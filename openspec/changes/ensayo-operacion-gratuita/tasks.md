# Tasks

## 1. Circuito local

- [x] 1.1 Levantar FastAPI y PostgreSQL con datos sintéticos. Verificar con pruebas que se pueda leer y actualizar un partido y que los cambios persistan al reiniciar.
- [x] 1.2 Resolver la aplicación de la política visual a la pantalla técnica. Implementar la vista mínima React/Vite y verificar que muestra estado, marcador, puntos, última actualización y demora en navegador.
- [x] 1.3 Simular un gol, un final reglamentario válido y un final incompleto. Verificar el recorrido escritura→pantalla y que el final incompleto quede pendiente de puntuar. Documentar cómo reproducir la prueba local.

## 2. Fuente y latencia

- [x] 2.1 Integrar sondeo HTTP de Bzzoiro con credencial de servidor. Probar con respuestas simuladas la lectura de marcador reglamentario, fallos y HTTP 429. Guardar una muestra reproducible de los eventos procesados sin credenciales.
- [x] 2.2 Consultar temporadas de la liga 85 y cotejar la edición efectiva con el fixture oficial. Registrar ID, cobertura y diferencias, o documentar si la edición aún no está disponible.
- [ ] 2.3 Medir un gol y un cierre reales con una referencia temporal verificable. Registrar detección, escritura y visibilidad de marcador y puntos. Informar precisión, comparación con el objetivo de cinco minutos, consumo y casos sin evidencia suficiente.

## 3. Operación alojada y notificaciones

- [ ] 3.1 Revisar el plan de uso de recursos externos según el roadmap. Levantar el entorno aislado aprobado y verificar publicación, conectividad, región, persistencia tras reinicio, cuotas y primer acceso tras inactividad.
- [ ] 3.2 Programar una tarea desde el entorno alojado y registrar ejecución con la computadora de desarrollo apagada. Medir la diferencia entre horario previsto y ejecución.
- [ ] 3.3 Probar Web Push con permiso, página cerrada y una PWA instalada en iPhone. Registrar recepción, demora, desactivación y dispositivos que pudieron probarse.
- [ ] 3.4 Probar reprogramación, reintento y avisos agrupados con dos prodes sintéticos. Verificar que se envíe un aviso por persona y partido y que se omita cuando ya estén guardados todos los pronósticos.

## 4. Recuperación y dictamen

- [ ] 4.1 Respaldar, restaurar en un destino separado y comprobar registros y relaciones. Revertir a una versión conocida y verificar la lectura de los datos. Documentar pasos, tiempos y retención propuesta.
- [ ] 4.2 Entregar el informe con resultados, evidencia, consumo, límites y criterios aún pendientes. Formular un dictamen de avance, avance condicionado o inviabilidad gratuita para C-03.

## Evidencia de ejecución

- **1.1 · 10/12/2026.** Dos pruebas pasaron con PostgreSQL 17.10 en un clúster temporal. Se comprobó que el marcador persiste después de reiniciar PostgreSQL y recrear la aplicación. Una escritura sin credencial válida o con goles inválidos conserva el dato previo. [Instrucciones de prueba](../../../ensayo/README.md)
- **1.2 y 1.3 · 10/12/2026.** Chromium mostró los tres estados desde FastAPI y PostgreSQL. Se inspeccionaron escritorio y móvil a 1440 × 900 y 390 × 844. Pasaron tres pruebas de navegador, siete de backend y la compilación de TypeScript/Vite. Un fallo simulado conserva el último marcador y señala la interrupción. [Cómo reproducirlo](../../../ensayo/README.md#monitor-de-partidos)
- **2.1 · 10/12/2026.** Pasaron 21 pruebas de backend, dos de navegador con API simulada y la compilación de la interfaz. Las pruebas de sondeo cubren marcador en vivo, cierre reglamentario, final incompleto, fallos y HTTP 429. Se verificó que el sondeo de FastAPI guarda el marcador en PostgreSQL y que el GET devuelve los puntos. El formato del incidente `FT` se ensayó con datos simulados y queda por corroborar en la próxima consulta autenticada. [Muestra reproducible](../../../ensayo/muestras/bzzoiro-simulado.jsonl) · [Instrucciones de ensayo](../../../ensayo/README.md#sondeo-de-bzzoiro)
- **2.2 · Consulta autenticada del 10/12/2026.** La liga `85` devolvió Primera LPF 2026, ID `1635`, marcada como vigente. El filtro por 2026 y 2027 sólo mostró la edición 2026. Al momento de la consulta, la edición 2027 queda sin cobertura comprobable ni fixture del proveedor para cotejar. [Ficha de la liga](https://sports.bzzoiro.com/leagues/85/) · [Endpoint de temporadas](https://sports.bzzoiro.com/docs/football/leagues/#seasons)
- **2.2 y 2.3 · Consulta autenticada del 23/12/2026.** La liga `85` sigue con 20 temporadas publicadas y la más nueva es Primera LPF 2026 (ID `1635`, vigente vía `/leagues/85/season/`). No hay temporada 2027; el rango `2027-01-01` a `2027-12-31` devolvió `count: 0` eventos. La ficha pública también lista hasta Primera LPF 2026. La LPF sorteó el fixture 2027 el 22/12/2026: el Apertura arranca el fin de semana del 24/01/2027 (30 fechas, sin fechas entre semana). Sin edición 2027 publicada por el proveedor no hay fixture para cotejar ni partido para la medición 2.3.
- **2.3 · Preparación del 10/12/2026.** El listado autenticado de la liga `85` para el 12 de diciembre devolvió el evento `657128`, `notstarted`, a las 22:00 UTC. Coincide con la hora oficial de Rosario Central–River y con el ID enlazado desde la ficha pública de la liga. La búsqueda pública también había indexado una ficha con localía invertida que no salió en el listado autenticado de esa fecha. Queda pendiente observar el gol y el cierre en vivo. [Protocolo de medición](../../../ensayo/README.md#medición-de-un-partido-real) · [Programación oficial](https://www.ligaprofesional.ar/notas/primera/2026/12/07/rosario-central-river-la-gran-final)
- **2.3 · Lectura previa al partido del 10/12/2026.** El monitor mostró Rosario Central–River como programado. El GET local a través de Vite devolvió fuente `bzzoiro`, los equipos correctos y ningún punto de prueba. PostgreSQL registró la actualización a las 17:43:24 UTC. Esta comprobación acredita la conexión del monitor con el partido real. La demora de un gol y del cierre reglamentario se medirá durante el partido.
- **2.3 · Captura preparada el 10/12/2026.** Una prueba en Chromium con respuestas simuladas registró el gol, el final pendiente y los puntos confirmados con marcas UTC, omitiendo lecturas repetidas. Queda pendiente capturar los cambios y la referencia independiente durante el partido. [Captura en navegador](../../../ensayo/README.md#medición-de-un-partido-real)
- **3.1 · Publicación del 23/12/2026.** Frontend en Cloudflare Pages (`https://proyecto-prode.pages.dev`, build Vite con `VITE_C02_API_URL`), API FastAPI en Render Free (`https://prode-ensayo-api.onrender.com`, región Virginia) y PostgreSQL en Supabase Free (`exygskhvynwpawdexag`, `us-east-1`, session pooler con TLS). GET publicado devuelve el partido sintético; CORS sólo permite el origen de Pages. Un PUT autenticado cambió a `en_juego` 1–0 a las 20:23:59 UTC y el valor persistió tras reiniciar el servicio de Render. Quedan pendientes la medición del primer acceso tras inactividad y el registro de cuotas.
- **4.1 · Prueba local parcial del 10/12/2026.** El respaldo de PostgreSQL tardó 0,321 s y la restauración más la lectura por FastAPI, 0,356 s. Se recuperaron una fila, cuatro restricciones y el 2–1 con tres puntos. El origen conservó la actualización posterior a 3–1. Quedan pendientes la reversión de una versión y la comprobación en el entorno alojado. [Prueba reproducible](../../../ensayo/README.md#recuperación-local)
