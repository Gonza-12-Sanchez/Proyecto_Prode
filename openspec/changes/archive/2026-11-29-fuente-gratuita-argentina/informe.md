# C-01 · Validación de la fuente deportiva argentina

**Ensayo inicial del 24/11/2026. Dictamen de OpenFootAPI:** no-go para usar en el piloto el flujo argentino gratuito observado de OpenFootAPI. La demo devuelve resultados reales, pero omitió un partido futuro ya programado y su fuente declarada restringe el uso de los datos gratuitos. El plan Starter sigue sin prueba autenticada y sin permiso específico confirmado para PRODE. En ese ensayo inicial ninguna alternativa gratuita acreditó los requisitos. La revisión del 29/11 recomienda avanzar de forma condicional con Bzzoiro Free, según el análisis al final de este informe.

## Alcance oficial

- Temporada de referencia 2026. Apertura y Clausura tienen 16 fechas de 15 partidos y 15 eliminatorias por torneo, **510 partidos** según el formato. El conteo no acredita que todos estén publicados ni que la API los entregue. [Reglamento AFA, arts. 8 y 14](https://assets1.afa.com.ar/2026/BOLETINES/Boletin-Resoluciones-6818---Complementario-01---Reglamento-Torneos-LPF-Primera-2026.pdf) · [Fixture oficial](https://www.ligaprofesional.ar/notas/primera/2025/12/11/fixtures-de-la-temporada-2026/).
- Al momento del ensayo, la LPF programaba Boca–Independiente Rivadavia para el **25/11 a las 21:00 ART**, equivalente a **26/11 a las 00:00 UTC**. Era un solo partido pendiente de octavos. No se identificó una ventana publicada y confirmada de partidos concurrentes para medir goles y finales. [Agenda de octavos](https://www.ligaprofesional.ar/notas/primera/2026/11/11/agenda-de-los-octavos-de-final-2/).
- Si el piloto empieza en 2027, volver a validar fixture y formato de esa edición. La LPF anunció cambios en la fase regular. [Formato anunciado](https://www.ligaprofesional.ar/notas/institucional/2026/10/29/alternativa-superadora-anual).

## Consultas reproducibles a OpenFootAPI

GET a https://openfootapi.com con Accept: application/json y la demo pública Bearer descrita por el proveedor. Usar la clave directamente desde su documentación al reproducir. Se registraron conteos y observaciones puntuales para evaluación, sin cuerpos completos ni credenciales. Los resultados corresponden al plan demo y pueden cambiar. [Documentación](https://openfootapi.com/docs) · [OpenAPI](https://openfootapi.com/openapi.json).

| Hora UTC | Ruta o parámetros | Resultado |
|---|---|---|
| 14:51:46 | /v1/health | HTTP 200. El servicio respondió. |
| 14:51:46 | /v1/matches, competition=comp_liga_profesional_arg, season=2026 | Timeout a 12 s. Sin HTTP en ese intento. |
| 14:51:59 | Mismo filtro de competición, date=2026-11-22 | HTTP 200, 2 registros finalizados. |
| 14:52:46–47 | Mismo filtro, date=2026-05-09 y 2026-05-10 | HTTP 200, 2 y 5 registros. Comparación de marcadores debajo. |
| 14:52:48 | Mismo filtro, date=2026-11-20 | HTTP 200, 1 registro finalizado. |
| 14:52:56 y 14:53:23 | Mismo filtro, date=2026-11-25 y 2026-11-26 | HTTP 200, 0 registros en ambas consultas. Falta el partido oficial ya anunciado, incluso con fecha UTC. |
| 14:52:57 | /v1/competitions | HTTP 200. ARG1 declara Football-Data.co.uk como origen y Free-Open-Data como etiqueta. |
| 14:53:24–25 | Mismo filtro, date=2026-11-23 y luego season=2026 con limit=5 | HTTP 200 en ambas. La consulta de temporada devolvió 5 registros y anunció otro cursor. El contrato reserva la paginación con cursor para Developer. Quedó pendiente conciliar toda la temporada con un acceso habilitado para el plan candidato. |

La prueba directa inicial desde el sandbox falló por DNS. Las consultas HTTP de la tabla se hicieron con red autorizada. Los resultados muestreados incluyen ID de partido y equipos, hora UTC, estado y marcador. Los de mayo y noviembre muestran un rótulo genérico de ronda, Liga Profesional. La muestra no permite separar todas las fases por ese campo. IDs de ejemplo para repetir el contraste: `match_fd_arg1_2026_22012026_aldosivi_defensa_y_justicia`, `match_fd_arg1_2026_09052026_boca_juniors_huracan` y `match_fd_arg1_2026_10052026_river_plate_san_lorenzo`.

| Partido | Referencia oficial | Demo |
|---|---|---|
| Aldosivi–Defensa y Justicia, 22/01 | [0–0 en tiempo reglamentario](https://www.ligaprofesional.ar/notas/primera/2026/01/22/programacion-de-la-fecha-1-4/) | 0–0, finished / FT |
| Boca–Huracán, 09/05 | 1–1 a los 90 y 2–3 tras alargue. [LPF](https://www.ligaprofesional.ar/?p=82885) · [TV Pública](https://www.tvpublica.com.ar/post/boca-no-tuvo-respuesta-ante-huracan-y-quedo-eliminado-del-apertura) | 1–1, finished / FT |
| River–San Lorenzo, 10/05 | 1–1 a los 90, 2–2 tras alargue y 4–3 en penales. [Ficha oficial](https://www.ligaprofesional.ar/ficha-partido?competition=384&match=2634430&season=2026) | 1–1, finished / FT |

Los tres coinciden con el marcador reglamentario. El contrato muestra un solo score.home/away. Falta confirmar que represente siempre los 90 minutos más descuento para toda la edición y que finished corresponda al cierre del partido cuando hay alargue o tanda. Las respuestas de noviembre y enero compartían el mismo updatedAt. Ese campo no permite fechar cuándo apareció un gol o final.

## Condiciones de uso y alternativas

- OpenFootAPI anuncia para Starter 5.000 solicitudes al mes y 60 por minuto. La demo tiene 30 por minuto por dirección y es para pruebas. Cachear y retener datos está permitido por OpenFoot en términos generales, sujeto a las condiciones de la fuente. Se exige trasladar la atribución. La etiqueta Free-Open-Data no documenta un permiso para publicar resultados en PRODE. La fuente argentina declarada destina sus archivos gratis a uso personal o investigación y dirige otros usos a un servicio por suscripción. La página de OpenFoot menciona uso comercial en Pro. Para reconsiderar el plan hace falta un permiso específico de almacenamiento, exhibición pública y uso previsto en la aplicación, o una fuente alternativa con licencia apta. [Planes](https://openfootapi.com/pricing) · [Términos, §7](https://openfootapi.com/terms) · [Política de la fuente](https://football-data.co.uk/contact.php).
- API-Football Free queda descartado para la temporada 2026. La ventana gratuita publicada comprende 2022–2024, con 100 solicitudes al día y 10 por minuto. Pro se publica a USD 19/mes. Antes de evaluar su adopción, comprobar fixture actual, marcador reglamentario, demora y derechos. [Temporadas](https://www.api-football.com/news/post/how-to-get-all-data-from-a-league-with-api-football) · [Cuotas](https://www.api-football.com/news/post/how-to-optimize-api-sports-calls-and-quota-usage) · [Planes](https://www.api-football.com/pricing) · [Términos](https://www.api-football.com/terms).
- Sportmonks Free excluye Argentina. El plan pago anuncia el ID 636 y arranca en EUR 29/mes con facturación mensual. Su documentación distingue el acumulado reglamentario, alargue y tanda por períodos. Comprobarlo en partidos argentinos y obtener claridad sobre persistencia y publicación. [Cobertura](https://www.sportmonks.com/football-api/coverage/) · [Planes](https://www.sportmonks.com/football-api/plans-pricing/) · [Marcadores](https://docs.sportmonks.com/v3/tutorials-and-guides/tutorials/includes/scores) · [Términos](https://www.sportmonks.com/terms-of-service/).
- football-data.org Free no incluye Argentina entre sus doce competiciones y ofrece resultados demorados. [Cobertura](https://www.football-data.org/coverage) · [Planes](https://www.football-data.org/pricing).

## Demora y presupuesto de solicitudes

La demora de eventos en vivo queda **sin medir**. El tiempo de respuesta HTTP sólo describe el transporte. El partido del 25/11 permite observación individual, siempre que exista cobertura habilitada. La prueba decisiva requiere dos o más partidos simultáneos. Para cada gol y final se anotarán partido, hora UTC del evento según una referencia verificable, última consulta sin cambio, primera con cambio y publicación en pantalla. C-02 medirá el tramo sincronización→pantalla. Los eventos sin referencia temporal quedarán fuera del máximo observado y se contarán aparte.

Escenario de dimensionamiento, no medición: 8 horas de operación en un día de pico, 20 días al mes, 1 consulta agregada por intervalo, 2 consultas auxiliares por día para fixture o conciliación y 20 % de margen para reintentos. Fórmula diaria: techo((480 / intervalo en minutos × páginas por ciclo + 2) × 1,20).

| Caso | Base por minuto | Total por día pico | Total en 20 días |
|---|---:|---:|---:|
| 1 página, cada 5 min | 0,2 | 118 | 2.360 |
| 1 página, cada 2 min | 0,5 | 291 | 5.820 |
| 3 páginas, cada 5 min | 0,6 promedio, hasta 3 juntas por ciclo | 348 | 6.960 |

Con lotes de 5 y una fecha de 15 partidos se necesitan 3 páginas si el endpoint retorna toda la fecha. El margen diario no acredita el límite por minuto si hay ráfagas o varias jornadas sincronizadas. El caso de 5 minutos con una página entra en la cuota mensual, pero el intervalo por sí solo consume hasta casi todo el objetivo de latencia y deja poco margen al origen y a la pantalla. Repetir el cálculo con el endpoint y la ventana reales.

## Decisión y casos para C-07 / C-02

| Criterio | Estado |
|---|---|
| Liga argentina 2026 y resultados finales de muestra | Verificado en demo para los casos de la tabla. |
| Fixture vigente completo y fases | Falla puntual observada para un partido futuro. Conciliación completa y casos de reprogramación pendientes. |
| Marcador 90 y final fiables | Coincidencias en tres casos. Semántica general y transición durante alargue o tanda pendientes. |
| Cuota, demora total y derechos | Cuota modelada. Demora sin medir. Permiso de uso inapropiado o sin acreditar para la fuente gratuita observada. |

Para C-07, conservar como casos de verificación: final 0–0, final con 90 minutos distinto de alargue/tanda, marcador incompleto que debe quedar pendiente y reprogramación que actualiza el partido sin duplicarlo. Los dos últimos son criterios pendientes de corroborar con ejemplos reales del proveedor elegido. Para C-02, medir el tramo desde la primera detección hasta que se ve el cambio en pantalla y contrastarlo con el margen restante. La intervención excepcional de RN-16 cubre incidentes puntuales.

Para desbloquear la elección, probar una fuente licenciada si se autoriza evaluar un plan pago, o acordar un cambio de alcance si costo cero sigue siendo la condición principal. Con un acceso Starter ya habilitado y una aclaración del proveedor sobre origen, licencia y cobertura, se puede repetir el ensayo. La validación de C-01 seguía abierta al concluir ese ensayo inicial.


## Ensayo exploratorio de otras ligas (24/11/2026)

Pruebas de lectura para comparar opciones de costo cero. La temporada argentina sigue siendo el alcance de C-01. Estas pruebas no cierran su tarea de latencia ni eligen la liga del piloto.

| Proveedor y consulta | Evidencia observada |
|---|---|
| OpenLigaDB, GET /getmatchdata/bl1/2026 | HTTP 200 sin clave, 306 registros: 90 finalizados y 216 con horario futuro al momento de la consulta. Werder Bremen–Hamburgo (83243) devolvió 4–0 con After90Minutes, incluido el gol del descuento según la crónica oficial. |
| OpenLigaDB, GET /getmatchdata/bl1/2026/11 | HTTP 200 sin clave, 9 partidos. Los horarios y cruces de la jornada coincidieron con el fixture oficial. Cuatro partidos empiezan el sábado 28/11 a las 11:30 ART (14:30 UTC). |
| football-data.org, GET /v4/competitions | HTTP 200 sin token. El catálogo público incluye los códigos PL y BL1. |
| football-data.org, GET /v4/competitions/PL/matches?season=2026 y su equivalente BL1 | HTTP 403 en ambas peticiones sin token. Queda pendiente probar el fixture y los resultados con una clave gratuita habilitada. El 403 no mide cobertura del plan. |

Referencias: [OpenLigaDB](https://api.openligadb.de/index.html), [fixture y horarios oficiales](https://products.bundesliga.com/fixtures), [crónica oficial de Bremen–Hamburgo](https://www.bundesliga.com/de/bundesliga/news/sv-werder-bremen-hamburger-sv-spieltag-10-spielbericht-highlights-40102), [cobertura](https://www.football-data.org/coverage) y [plan gratis de football-data.org](https://www.football-data.org/pricing).

OpenLigaDB solicita consultar cambios por jornada y descargar los partidos al detectar un cambio. Para una comparación justa de latencia, observar esos cuatro partidos de Bundesliga en ambas APIs, con la misma referencia temporal y el plan gratuito de football-data.org autenticado. Registrar último sondeo sin cambio, primero con cambio y hora del evento. Quedan sin medir la demora en vivo y la llegada al navegador. football-data.org describe su plan gratis como demorado.


### Frecuencia acordada y protocolo de comparación

Se evaluarán OpenLigaDB y football-data.org Free con una cadencia inicial de un minuto durante los partidos, ajustable después de medir la demora de origen. Durante la prueba se consulta la Bundesliga en ambos servicios para comparar los mismos encuentros. Sigue pendiente la decisión sobre la liga y el proveedor que se usarán en el piloto.

1. Antes del partido, contrastar los identificadores y horarios de la jornada 11 en OpenLigaDB y football-data.org, si este último tiene un token gratuito habilitado. Usar los IDs de cada fuente por separado y reconciliar por equipos y hora UTC.
2. Durante los partidos, sondear cada minuto. En OpenLigaDB usar GET /getlastchangedate/bl1/2026/11 y descargar GET /getmatchdata/bl1/2026/11 al detectar cambios, respetando sus condiciones de uso. En football-data.org pedir juntos los partidos de Bundesliga del día con su lista de competencia y las fechas UTC correspondientes. El token se carga localmente como FOOTBALL_DATA_TOKEN y se envía como X-Auth-Token. Registrar fecha UTC, estado HTTP y cuota disponible cuando el proveedor la informe.
3. Para cada gol y final, anotar la hora de una referencia verificable, la última consulta sin el cambio y la primera que lo refleja en cada fuente. Si la referencia carece de hora verificable, registrar el evento sin asignarle una demora. Comparar la primera detección con cinco minutos y dejar el tramo hasta pantalla separado para el ensayo operativo.
4. Para una sola liga, una lista por minuto durante dos horas usa 120 consultas base en football-data.org. Consultas de fixture y revisiones puntuales se hacen aparte. Centralizar el sondeo para calendario y prodes. Ante HTTP 429, esperar la renovación de la cuota antes de reintentar. Fuera de la ventana de partidos, refrescar el fixture con menor frecuencia.

Ventana prevista: cuatro partidos de Bundesliga el 28/11/2026 a las 11:30 ART, sujeta a la programación oficial. Al preparar el ensayo no se detectó un token de football-data.org configurado en el entorno. La prueba pública de OpenLigaDB está disponible. El usuario ejecutó la prueba autenticada de Premier League desde PowerShell. La captura de salida confirma que GET /v4/competitions/PL/matches devolvió 380 partidos. La evidencia acredita acceso al listado, sin verificar cada partido ni su demora. Una segunda captura del usuario confirma que el listado autenticado de Bundesliga (GET /v4/competitions/BL1/matches) devolvió 306 partidos, el mismo total observado en OpenLigaDB. Se verificó acceso a ambos listados, pero el conteo no comprueba igualdad de registros ni latencia. Queda pendiente la medición en vivo con ambas fuentes.

Referencias: [uso de OpenLigaDB](https://www.openligadb.de/en/terms-of-use), [partidos por competición](https://docs.football-data.org/general/v4/competition.html), [cabeceras de autenticación y cuota](https://docs.football-data.org/general/v4/lookup_tables.html).


### Prueba de preparación (25/11/2026)

Desde la raíz del repositorio, ejecutar el [script de medición](medir-apis.ps1) en PowerShell. Si `FOOTBALL_DATA_TOKEN` está disponible, se toma del entorno. Si falta, el script lo pide por consola con entrada oculta. El CSV se genera en la carpeta temporal y guarda proveedor, hora UTC de respuesta, ID, equipos, hora del partido, estado y marcador.

```powershell
& .\openspec\changes\archive\2026-11-29-fuente-gratuita-argentina\medir-apis.ps1 -Jornada 10
& .\openspec\changes\archive\2026-11-29-fuente-gratuita-argentina\medir-apis.ps1 -Jornada 11
# Durante los partidos, una muestra por minuto durante aproximadamente 2 h 20 min
& .\openspec\changes\archive\2026-11-29-fuente-gratuita-argentina\medir-apis.ps1 -Jornada 11 -Muestras 140
```

`-SoloOpenLiga` permite probar sin token. Para medir la demora de un gol, comparar la hora UTC en que cambió el marcador en el CSV con una referencia en vivo que tenga hora de reloj. El minuto de juego por sí solo no basta. El CSV deja vacío un resultado incompleto y registra la primera observación que refleja cada cambio.

| Evidencia | Resultado |
|---|---|
| OpenLigaDB, jornada 10 | 9 partidos. Bremen–Hamburgo importado como `FINALIZADO`, marcador `4-0`, ID `83243`, inicio `2026-11-22T16:30:00Z`. |
| OpenLigaDB, jornada 11 | 9 partidos y 4 simultáneos en `2026-11-28T14:30:00Z`. Dos sondeos antes de los partidos devolvieron 9 filas por muestra, con 60 segundos de diferencia. |
| PowerShell 5.1 y 7 | Normalización y sondeo combinado simulados superados. Se comprobó que el CSV no contiene el token. |
| football-data.org | La captura del ensayo autenticado del 25/11/2026 a las 19:03 UTC muestra 18 filas: 9 de cada API. Coinciden los cruces y horarios UTC de la jornada 11, con variantes de nombres e IDs. Los partidos futuros aparecen con el marcador vacío. Queda pendiente medir la demora en vivo. |
| Comparación de resultados, jornada 10 | La captura autenticada del 25/11/2026 a las 19:06 UTC muestra 18 filas, 9 por API. Al cotejar equipos y horarios UTC, coinciden los nueve marcadores finales. Ejemplos: Bremen–Hamburgo 4–0 y Schalke–Stuttgart 0–0. OpenLigaDB y football-data.org usan respectivamente FINALIZADO y FINISHED en el CSV. |

En esa etapa, C-01 tenía 8 de 9 tareas verificadas. Los sondeos previos al partido prueban el procedimiento y no miden el tiempo de actualización de goles o finales.

### Sondeo en vivo de Bundesliga y Premier League (28/11/2026)

Ensayo con cuatro partidos de Bundesliga programados a las 14:30 UTC y dos de Premier League a las 15:00 UTC. OpenLigaDB se consultó para Bundesliga desde las 14:32 UTC y football-data.org para ambas ligas desde las 14:42 UTC, aproximadamente una vez por minuto. Las observaciones se registraron en CSV locales sin credenciales. [Fixture de Bundesliga](https://products.bundesliga.com/fixtures) · [Fixture de Premier League](https://www.premierleague.com/en/news/4675097/all-380-fixtures-for-2026-27).

| Observación | Último sondeo previo UTC | Primera detección UTC |
|---|---|---|
| Köln–Elversberg 1–0 en OpenLigaDB | 14:37:32, marcador vacío | 14:38:33 |
| Köln–Elversberg 1–0 en football-data.org | 14:43:06, 0–0 | 14:44:05 |
| Leeds–Coventry y Manchester United–Brentford en football-data.org | 15:05:05, `TIMED` | 15:06:05, `IN_PLAY` y 0–0 |
| Manchester United–Brentford 0–1 en football-data.org | 15:24:06, 0–0 | 15:25:05 |

Las primeras detecciones del 1–0 difieren en 5 min 32 s. El [relato de Sky Sport](https://sport.sky.de/fussball/koeln-vs-elversberg/live/563399) confirma el gol en el minuto 8. La página muestra el minuto de juego y el ensayo carece de hora verificable del evento para estimar su demora absoluta. La primera detección de `IN_PLAY` en Premier ocurrió 6 min 5 s después del horario programado. El [relato de The Guardian](https://www.theguardian.com/football/live/2026/nov/28/manchester-united-v-brentford-leeds-v-coventry-and-more-saturday-football-clockwatch-live#block-6b0aed268f0873ed65051819) ya informaba el minuto 3 de Manchester United–Brentford a las 15:03 UTC. El texto confirma que el juego estaba en marcha antes de la actualización de la API y permite comparar con la hora de publicación del relato.

The Guardian anunció el 0–1 de Brentford a las 15:19 UTC, con precisión de un minuto. La primera detección de football-data.org excedió los cinco minutos desde esa publicación, antes de agregar el tramo hasta la pantalla. [Relato de The Guardian](https://www.theguardian.com/football/live/2026/nov/28/manchester-united-v-brentford-leeds-v-coventry-and-more-saturday-football-clockwatch-live).

football-data.org devolvió temporalmente `TIMED` con marcador vacío para partidos que ya habían devuelto `IN_PLAY`. Se observó en los cuatro partidos de Bundesliga a las 14:53:05 UTC y en los dos de Premier a las 15:09:04 UTC. En OpenLigaDB, el marcador de Köln–Elversberg pasó directamente de 1–0 a 3–0 entre las muestras de las 15:09:42 y 15:10:43 UTC. El sondeo no obtuvo una detección individual del 2–0 en esa fuente.

En esa fase, la tarea 2.3 todavía requería medir la competición argentina. El tramo hasta la pantalla de PRODE corresponde a C-02.

#### Seguimiento de Manchester United–Brentford

La referencia es la hora de publicación de The Guardian, con precisión de un minuto. El sondeo de football-data.org tuvo una cadencia de aproximadamente un minuto.

| Evento | Publicación del relato UTC | Primera detección en la API UTC | Diferencia observada |
|---|---|---|---|
| 0–1 de Brentford | 15:19 | 15:25:05 | Entre 5 y 6 min aproximadamente |
| 0–2 de Brentford | 15:32 | 15:38:05 | Entre 5 y 6 min aproximadamente |
| Entretiempo, 0–2 | 15:49 | 16:05:05, `PAUSED` | Entre 15 y 16 min aproximadamente |
| Segundo tiempo, 0–2 | 16:07, relato del minuto 46 | 16:09:04, `IN_PLAY` | Entre 1 y 2 min aproximadamente |
| 0–3 de Brentford | 16:40 | 16:47:05 | Entre 6 y 7 min aproximadamente |
| 0–4 de Brentford | 16:50 | 16:57:05 | Entre 6 y 7 min aproximadamente |
| Final, 0–4 | 16:55 | 17:00:12, `FINISHED` | Entre 4 y 5 min aproximadamente |

Después de `PAUSED`, la API devolvió `TIMED` sin marcador en las tres consultas de 16:06:05 a 16:08:04 UTC. La primera muestra posterior con `IN_PLAY` y 0–2 fue a las 16:09:04 UTC. La última muestra con 0–2 antes de detectar el tercer gol llegó a las 16:46:05 UTC. [Relato en vivo de The Guardian](https://www.theguardian.com/football/live/2026/nov/28/manchester-united-v-brentford-leeds-v-coventry-and-more-saturday-football-clockwatch-live).

Antes del cuarto gol, la última consulta todavía devolvía 0–3 a las 16:56:04 UTC. La última muestra con 0–4 e `IN_PLAY` llegó a las 16:59:05 UTC. Las primeras detecciones de los cuatro goles superaron los cinco minutos desde su publicación en el relato. Para el estado final, la precisión de un minuto de esa referencia deja el umbral de cinco minutos dentro del intervalo posible.

En el partido simultáneo de Premier, The Guardian publicó el 3–0 de Leeds–Coventry a las 16:24 UTC. Football-data.org devolvía 2–0 a las 16:28:04 y mostró el 3–0 a las 16:29:04 UTC. El relato publicó el final a las 16:52 UTC y la API lo marcó `FINISHED` por primera vez a las 16:57:05 UTC. La precisión de un minuto del relato deja el umbral de cinco minutos dentro del intervalo posible en ambos casos.

#### Comparación de los cuatro finales de Bundesliga

Los CSV del 28/11/2026 registran la primera consulta que mostró cada final. Los horarios están en UTC.

| Partido y marcador final | OpenLigaDB | football-data.org | Ventaja observada de OpenLigaDB |
|---|---|---|---|
| Köln–Elversberg, 5–0 | 16:21:04 | 16:28:05 | 7 min 1 s |
| Hamburgo–Bayern, 0–0 | 16:23:05 | 16:28:05 | 5 min |
| Mainz–Union Berlin, 2–1 | 16:24:06 | 16:29:05 | 4 min 59 s |
| Paderborn–Schalke, 8–1 | 16:28:07 | 16:33:05 | 4 min 58 s |

Los cuatro marcadores finales coincidieron. Los cuatro volvieron a aparecer como `TIMED`, con marcador vacío, en muestras posteriores de football-data.org. A las 16:38:05 UTC se observó ese retroceso en los cuatro partidos en la misma consulta.

El relato publicó el final de Hamburgo–Bayern a las 16:23 UTC y OpenLigaDB lo mostró ese mismo minuto. La referencia sólo informa horas y minutos. Para el 1–0 de Köln–Elversberg hay una ventaja entre las primeras detecciones de las APIs de 5 min 32 s y una referencia al minuto 8 de juego, sin hora de reloj del gol. Estos resultados dejan pendiente una medición continua de goles de OpenLigaDB frente a referencias con hora verificable. [Relato en vivo de The Guardian](https://www.theguardian.com/football/live/2026/nov/28/manchester-united-v-brentford-leeds-v-coventry-and-more-saturday-football-clockwatch-live) · [Relato de Köln–Elversberg](https://sport.sky.de/fussball/koeln-vs-elversberg/live/563399).

**Conclusión del ensayo:** OpenLigaDB detectó antes los cuatro finales muestreados de Bundesliga y el sondeo saltó un marcador intermedio en uno de los partidos. football-data.org Free entregó los listados de ambas ligas, superó cinco minutos desde la publicación del relato para los cuatro goles de Manchester United–Brentford y devolvió retrocesos de estado en Bundesliga. La evidencia corresponde a las ligas europeas ensayadas. La medición de la LPF se documenta más abajo. C-02 comprobará la demora hasta la pantalla de PRODE.


### Guardado y publicación de datos para el piloto (25/11/2026)

| Proveedor | Guardado en PostgreSQL | Calendario y marcadores públicos |
|---|---|---|
| OpenLigaDB | ODbL 1.0 permite copiar y conservar datos. Los términos de acceso recomiendan una caché central. | Permite mostrar los datos con atribución visible y permite el uso comercial bajo ODbL. Si la vista pública se genera a partir de una base derivada, revisar si aplican las obligaciones de compartir esa base o sus cambios en formato legible por máquina. |
| football-data.org Free | La documentación menciona la caché como solución para reducir consultas. Los términos publicados no aclaran un plazo de retención ni el guardado de una temporada completa. Confirmar con el proveedor antes de usar PostgreSQL como repositorio duradero de resultados. | Los términos contemplan la atribución en la aplicación, limitan la clave a una aplicación y a un dominio web, e indican que después de cancelar la suscripción no se pueden seguir mostrando los datos obtenidos. Confirmar cómo aplica al nivel Free, al calendario público y a los rankings históricos. |

Fuentes oficiales: [licencia de OpenLigaDB](https://www.openligadb.de/en/license), [términos de acceso de OpenLigaDB](https://www.openligadb.de/en/terms-of-use), [ODbL 1.0, §§ 4.3–4.6](https://opendatacommons.org/licenses/odbl/1-0/), [términos de football-data.org, §§ 2.3, 7.1 y 9.1–9.2](https://www.football-data.org/about) y [documentación de caché de football-data.org](https://www.football-data.org/docs/latest/index.html).

Propuesta para PRODE: guardar sólo ID y origen del partido, equipos, horario, estado, marcador y fecha de sincronización. Mantener separados los datos del proveedor de cuentas, pronósticos y puntos. Mostrar la fuente de los partidos junto al calendario. Usar texto para los equipos y omitir escudos y fotos hasta comprobar sus permisos.

Si se elige football-data.org, pedir confirmación por escrito sobre estos cuatro puntos: guardar esos campos en PostgreSQL, publicarlos en el dominio de PRODE con atribución, mantener el historial mientras el plan Free siga activo y qué datos o rankings se pueden mostrar después de cancelar o migrar. La verificación de términos no elige el proveedor ni reemplaza la medición de latencia.

### Validación de Bzzoiro para la Liga Profesional (28/11/2026)

La consulta autenticada de la liga `85`, temporada `1635`, devolvió 507 partidos únicos de 30 equipos. Al conciliar torneo, jornada, local y visitante coincidieron los 480 cruces de las fases regulares publicadas por la LPF, 240 del Apertura y 240 del Clausura. Se normalizaron variantes de nombres, tildes y la errata «Central Cordboa». Los 503 partidos marcados `finished` tenían dos valores de marcador y 54 terminaron 0–0. Los cuatro cuartos pendientes coincidieron con los cruces y horarios publicados. La programación de semifinales y final del Clausura quedaba por publicar al tomar la muestra. [Fixture oficial de la temporada](https://www.ligaprofesional.ar/notas/primera/2025/12/11/fixtures-de-la-temporada-2026/) · [Programación oficial de cuartos](https://www.ligaprofesional.ar/notas/primera/2026/11/25/agenda-para-cuartos/).

En 23 eliminatorias terminadas, la API devolvió el incidente `FT` para el marcador a los 90 minutos más descuento. Siete llegaron al alargue y tres a penales. En cuatro casos el marcador general difería del reglamentario. River–San Lorenzo (`223924`) estaba 1–1 al final del segundo tiempo, 2–2 al final del alargue y 4–3 en la tanda. La ficha oficial confirma los tres valores. Conviene habilitar el cálculo de puntos cuando coincidan un estado `finished` y un incidente `FT` válido. Si el marcador está incompleto o hay discrepancias, se conserva pendiente de confirmación. [Ficha oficial de River–San Lorenzo](https://www.ligaprofesional.ar/ficha-partido?competition=384&match=2634430&season=2026).

El registro `654310` indicó que fue reemplazado por `654437` para Boca–Independiente Rivadavia. El fixture de temporada sólo incluyó el reemplazo. Esta relación permite actualizar el horario o la referencia al proveedor conservando el partido y los pronósticos de PRODE. La LPF sirve para confirmar cruces, horarios y resultados reglamentarios ante una discrepancia.

La licencia de Bzzoiro permite almacenar datos para uso interno y mostrarlos en aplicaciones propias. Según el proveedor, combina fuentes públicas, terceros y cálculos propios. La documentación no identifica qué tercero alimenta los resultados de LPF o Libertadores ni garantiza su demora. El permiso publicado para datos y las condiciones para escudos y fotos son independientes. [Licencia de datos de Bzzoiro, §§ 2, 5, 6, 7 y 11](https://sports.bzzoiro.com/docs/api-license/).

El plan gratuito de fútbol documenta 7.500 consultas por día y una caché en vivo de 10 a 30 segundos. Una consulta de la lista de la liga cada 30 segundos supone 120 consultas por hora y 480 en una ventana de cuatro horas, más consultas puntuales por incidentes y reintentos. El sondeo se comparte entre partidos activos y usuarios. [Límites y caché](https://sports.bzzoiro.com/docs/conventions/#rate-limits).

#### Método de medición de Palmeiras–Estudiantes

Se observó el evento `643013` de Libertadores por HTTP, con dos sondeos desplazados entre sí y una cadencia prevista de 30 segundos por captura. Se guardaron estado, período, marcador, tipo de respuesta de caché y hora de recepción del recolector en UTC. El sondeo principal ya estaba activo antes del inicio. El segundo registró también `last_updated` del listado en vivo y los incidentes relevantes al cambiar el estado o marcador. La resta entre `last_updated` y la primera recepción mide la antigüedad de esa marca al recibirla. El intervalo entre dos muestras delimita cuándo el cliente pudo observar el cambio. La hora de 0221 es la hora publicada por el relato, con precisión de un minuto. El gol de la API trae minuto de juego sin hora de reloj.

El detalle ya devolvía un incidente `Second half` con `minute: 90` durante el segundo tiempo. El estado seguía `inprogress` y el minuto del partido era 52 en la muestra del gol. El incidente no acredita el cierre. La comprobación de la liquidación usa `finished` y el marcador del incidente específico `FT`.

| Evento | Referencia ART | `last_updated` ART | Primera recepción ART | Observación |
|---|---|---|---|---|
| Inicio, 0–0 | 17:03 según ge | Sin muestra comparable | 17:07:36.833 | Hueco de casi nueve minutos entre muestras de la captura principal. |
| Entretiempo, 0–0 | 17:53 en 0221 | 17:56:21 | 17:56:50.633 | Unos 3–4 min desde la publicación. Hubo un hueco de sondeo de 9 min 52 s. |
| Inicio del segundo tiempo | 18:13 en 0221 | 18:12:20 | 18:12:50.852 | 30,85 s desde la marca de Bzzoiro en la misma captura. |
| Gol de Ramón Sosa, 1–0 | 18:20 en 0221 | 18:19:21 | 18:19:51.038 | 30,04 s desde la marca de Bzzoiro. Esa captura todavía mostraba 0–0 a las 18:19:21.026. |
| Cierre, 1–0 | 19:06 en 0221 | 19:05:17 | 19:05:33.096 | Entre la marca de Bzzoiro y la primera detección en la captura principal pasaron 16,10 s. La captura con la marca y el incidente `FT` registró el final a las 19:05:52.018, 35,02 s después de su marca. |

En las primeras 206 respuestas de la captura principal hubo 206 HTTP 200. El viaje HTTP tuvo mediana de 302 ms y percentil 95 de 438 ms. La consulta que recibió el primer final demoró 294 ms. La captura complementaria registró un intento sin respuesta HTTP. Las respuestas de caché y el intervalo de consulta explican por qué medir sólo la duración HTTP deja fuera la mayor parte del tiempo observado. [Inicio reportado por ge](https://ge.globo.com/futebol/times/palmeiras/noticia/2026/11/28/camera-enrosca-em-taca-inflavel-ee-atrasa-o-inicio-da-final-da-libertadores-veja-o-video.ghtml) · [Minuto a minuto de 0221](https://www.0221.com.ar/estudiantes/estudiantes-vs-palmeiras-minuto-minuto-todo-la-final-la-copa-libertadores-n137753).

La captura complementaria conservó el 1–0 `finished` en cinco observaciones consecutivas, hasta las 19:07:52 ART. Una consulta directa a 0221 a las 19:09 verificó el título con el resultado final y su marca editorial de publicación a las 19:06. El centro de partidos de CONMEBOL seguía mostrando el horario programado en la respuesta consultada. La evidencia disponible ubica el gol y el cierre cerca de la publicación del relato. La demora desde el instante preciso en cancha queda sin medir.

**Conclusión del ensayo de Libertadores.** Bzzoiro quedó como candidata principal para el piloto. Los ensayos de LPF que figuran a continuación aportan la medición de la competición objetivo. C-02 debe instrumentar el tiempo desde la detección hasta la actualización del calendario y el prode. El objetivo es que el cambio llegue a la pantalla en menos de cinco minutos y reducir la demora observada todo lo posible. El sondeo principal quedó preparado para los cuatro partidos de cuartos del 28 y 29 de noviembre. Una edición posterior requiere cotejar su propio fixture. [Agenda oficial de cuartos](https://www.ligaprofesional.ar/notas/primera/2026/11/25/agenda-para-cuartos/).

#### Seguimiento de Vélez–Independiente con Promiedos (28/11/2026)

Se observó la ficha pública de Promiedos (`eijiief`) cada 20 segundos y el evento de Bzzoiro (`655522`) aproximadamente cada 30 segundos por captura. Se guardaron las horas UTC de recepción, el estado, el marcador y los incidentes relevantes. La captura base de Bzzoiro empezó antes del partido. La primera muestra comparable de Promiedos llegó a las 21:08:31 ART (minuto 50, 0–0). El inicio, el entretiempo y la reanudación ya habían ocurrido cuando arrancó la comparación. La referencia mide cuándo el sondeo pudo observar un cambio en la ficha pública de Promiedos. El minuto de juego y la hora de respuesta HTTP son campos distintos.

[Ficha de Promiedos](https://www.promiedos.com.ar/game/velez-sarsfield-vs-independiente/eijiief) · [Programación y reglamento de cuartos](https://www.ligaprofesional.ar/notas/primera/2026/11/25/agenda-para-cuartos/).

| Cambio | Primera recepción de Promiedos (ART) | Primera recepción de Bzzoiro (ART) | Diferencia observada |
|---|---:|---:|---:|
| Inicio del suplementario, 0–0 | 21:57:55.972 | 21:59:00.535 | Bzzoiro 64,56 s después |
| Gol de Sebastián Valdez, 0–1 | 21:59:37.504 | 21:59:30.870 | Bzzoiro 6,63 s antes |

Promiedos ya mostraba **fin de los 90 minutos, 0–0** a las 21:52:10.962. Es un evento distinto del inicio del suplementario. Bzzoiro ya devolvía el incidente `FT` 0–0 al consultarlo después de la muestra de las 21:59:12.936. Esa lectura no fija la primera disponibilidad del incidente. La captura de Promiedos se detuvo a las 22:09:26, antes del empate de Vélez y del cierre, de modo que esos cambios carecen de tiempos comparables.

Bzzoiro devolvió ambos partidos en juego en **87 respuestas de la misma consulta de liga**, de 22:02:02.909 a 22:45:32.623 ART. Hubo comparación con Promiedos para el gol inicial de River durante ese solapamiento y para el gol de Valdez antes del inicio de Instituto–River. La ventana no capturó cambios simultáneos con Promiedos en los dos cruces.

En el control posterior, Bzzoiro entregó **0–0 en `FT`, 1–1 en `ET` y 1–3 en `PEN`**. El club local confirmó que ambos goles fueron en el suplementario y que Independiente ganó la tanda. Se observó `finished` con período `FT` antes de que el listado pasara a `PEN`. Para los puntos se valida el incidente reglamentario y para mostrar cómo se resolvió la serie se comprueban los campos correspondientes. [Crónica oficial de Vélez](https://aws.velez.com.ar/futbol/notas/2026/11/29/011555_velez-1-1-independiente-1-3).


#### Seguimiento de Instituto–River con Promiedos (28/11/2026)

Primeras detecciones de Promiedos (`eijijdi`, cada 20 segundos) y Bzzoiro (`656512`, cada 30 segundos en dos capturas desplazadas). La comparación simultánea empezó a las 22:10:46 ART, con 0–0 en Promiedos. Bzzoiro ya había registrado el comienzo a las 22:02:02.909 ART. No se midió la diferencia de la detección del inicio entre ambos servicios.

| Cambio | Primera recepción de Promiedos (ART) | `last_updated` de Bzzoiro (ART) | Primera recepción de Bzzoiro (ART) | Diferencia observada |
|---|---:|---:|---:|---:|
| 0–1 de Gonzalo Montiel, 13′ | 22:12:48.678 | 22:13:16 | 22:13:58.696 | 70,02 s después de Promiedos |
| Entretiempo, 0–1 | 22:46:40.204 | 22:47:11 en la captura complementaria | 22:48:04.406 en la captura principal | 84,20 s después de Promiedos |
| Inicio del segundo tiempo, 0–1 | 23:03:15.640 | 23:03:13 | 23:03:29.801 | 14,16 s después de Promiedos |
| Final, 0–1 | 23:52:40.418 | 23:53:12 | 23:53:30.969 | 50,55 s después de Promiedos |

Promiedos todavía mostraba 0–0 a las 22:12:28.378. La captura de Bzzoiro que registró primero el gol mostraba 0–0 a las 22:13:28.669. Entre `last_updated` de Bzzoiro y su primera recepción pasaron 42,70 s, incluyendo el intervalo entre muestras y las respuestas de caché. Los intervalos de consulta limitan la precisión de la comparación. Las marcas no identifican el instante del gol en cancha. [Ficha de Promiedos](https://www.promiedos.com.ar/game/instituto-ac-cordoba-vs-river-plate/eijijdi) · [Programación oficial de la LPF](https://www.ligaprofesional.ar/notas/primera/2026/11/25/agenda-para-cuartos/).

Promiedos seguía en `Segundo Tiempo` a las 23:52:20.140 y Bzzoiro en `inprogress` a las 23:53:00.941. En Bzzoiro pasaron 18,97 s entre `last_updated` y la primera recepción del estado `finished`. En esa primera lectura, `/events/656512/incidents/` aún no entregaba el incidente específico `FT`. La consulta de las 23:54:39.790 ya lo devolvía con el 0–1 reglamentario. Es una comprobación posterior y delimita cuándo lo confirmamos, con la primera disponibilidad del incidente sin medir. Si se requiere el incidente para liquidar puntos, reintentar antes de resolver el prode. [Pospartido oficial de River](https://www.riverplate.com/matches/2026-11-28-liga-profesional-argentina-instituto-river-plate/post-match/goals).

La mayor diferencia de esta muestra fue de 84,20 s en el entretiempo. El gol y el estado final llegaron 70,02 s y 50,55 s después de Promiedos, respectivamente. Este ensayo acredita observación en vivo de un partido de LPF y deja pendiente medir la demora desde cancha hasta la pantalla y cuantificar el comportamiento con una ventana más amplia de cambios simultáneos.

#### Dictamen de factibilidad y traspaso a C-02 (29/11/2026)

**Avance condicional con Bzzoiro Free.** La edición LPF 2026 tiene cobertura acreditada de los 480 cruces de fase regular y de las eliminatorias publicadas al tomar la muestra. Se verificaron reprogramación, resultado reglamentario, alargue y tanda. La página oficial de la LPF queda como referencia para cotejar fixture y resolver discrepancias. Promiedos fue la referencia de observación en vivo. El ensayo no usó sus datos como alimentación del producto.

En los eventos comparables de LPF, la mayor diferencia fue de **84,20 s** respecto a Promiedos (entretiempo de Instituto–River). El gol de River y el estado final llegaron 70,02 s y 50,55 s después, respectivamente. El `FT` apto para puntuar se confirmó en una consulta posterior, **119,37 s** después de detectar el cierre en Promiedos. La diferencia máxima de estado deja **215,80 s** hasta el umbral de 300 s al usar la detección en Promiedos como punto de partida. Para confirmar el cierre apto para puntuar, el margen observado desde esa misma referencia fue de **180,63 s**. Son márgenes de la muestra. La demora previa a la publicación de Promiedos y el tramo hasta la pantalla requieren instrumentación en C-02.

Con una lista de liga cada 30 segundos, el pico base es de **2 consultas por minuto**, incluso con varios partidos en juego. Una ventana de cuatro horas usa 480 consultas. Como escenario de dimensionamiento, 15 cruces con hasta tres consultas de incidentes y tres de detalle por partido agregan 90. Con un 20 % adicional para reintentos son **684 consultas por día** y **20.520 en 30 ventanas**, frente a la cuota de **7.500 por día**. El agregado mensual expresa consumo y la cuota se reinicia diariamente. [Cuotas de Bzzoiro](https://sports.bzzoiro.com/docs/conventions/#rate-limits).

C-02 debe registrar recepción, persistencia y publicación del cambio en calendario y prode. El estado final y el marcador reglamentario apto para calcular puntos pueden llegar por separado. El objetivo operativo sigue siendo **menos de cinco minutos desde el evento hasta la pantalla**. Si cambia la edición del piloto, cotejar el fixture de esa edición cuando esté publicado.

## Bzzoiro Sports Data para PRODE

**Revisión del 29/11/2026.** La recomendación de C-01 es avanzar con la API HTTP v2 de Bzzoiro Free para el ensayo C-02. La elección se basa en cobertura argentina comprobada con acceso gratuito, datos suficientes para calcular puntos, margen de cuota y mediciones de actualización en partidos reales. La prueba de producción sigue condicionada al tiempo hasta la pantalla y al cotejo de la edición que se use en el piloto.

### Qué cubre para el MVP

El **fixture** es el calendario de partidos de una competición. Identifica los cruces, local y visitante, torneo, fase o jornada y, cuando están confirmados, fecha y hora. Puede cambiar después de publicarse. PRODE lo usa para mostrar qué partidos se juegan y determinar cuándo cierra el pronóstico de cada uno. El marcador y el estado se actualizan durante y después del partido.

| Necesidad | Recurso de Bzzoiro | Evidencia y uso en PRODE |
|---|---|---|
| Calendario | `GET /api/v2/events/?season_id=1635` | En la muestra de LPF 2026 se conciliaron 480 cruces de fase regular y los cuatro cuartos publicados. Importar toda la paginación, guardar fechas en UTC y mostrar hora argentina. Usar torneo, fase y jornada al agrupar. |
| Cambios de horario o estado | Detalle del evento, `replaced_by` y `GET /api/v2/fixtures/changes/` | En Boca–Independiente Rivadavia se verificó el vínculo entre el partido original y el reemplazo. Mantener el ID de PRODE y sus pronósticos al actualizar el vínculo con el proveedor. El registro incremental de cambios está documentado, con alcance de hasta siete días hacia atrás. Queda por probar su uso ante una interrupción y combinarlo con un cotejo completo cuando corresponda. |
| Marcadores en curso | `GET /api/v2/events/live/?league_id=85` | El mismo sondeo devolvió dos encuentros en juego en 87 respuestas. Si un partido deja de aparecer en la lista, el ensayo usa su detalle para confirmar el estado. |
| Marcador para puntuar | `GET /api/v2/events/{id}/` e `/incidents/` | En 23 eliminatorias revisadas se encontró el marcador reglamentario. Vélez–Independiente fue 0–0 tras 90 minutos más descuento, 1–1 tras alargue y 1–3 en penales. Para calcular puntos se requiere `finished` y un incidente `FT` válido. |

La API v2 usa un token y documenta filtros de liga y temporada. La tabla pública de Bzzoiro clasifica la LPF 2026 como **Advanced** y publica cobertura por tipo de dato. Esa tabla describe lo que reporta el proveedor. El cotejo de 480 cruces se hizo por separado con el fixture oficial. [Documentación de fútbol](https://sports.bzzoiro.com/docs/football/) · [Partidos, estados y reprogramaciones](https://sports.bzzoiro.com/docs/football/events/) · [Cobertura declarada](https://sports.bzzoiro.com/football-coverage/).

### Ventajas, límites y alternativas

- **Costo y margen de consultas.** Free publica **7.500 solicitudes diarias por cuenta**. El escenario de C-01 estima **684** en un día de cuatro horas de seguimiento, con consultas puntuales de incidentes y detalle y margen para reintentos. Eso consume aproximadamente **9 %** de la cuota diaria antes de sumar la actualización periódica del fixture. La cuota se reinicia a medianoche UTC y existe un límite adicional por IP en rutas cacheadas. El backend puede compartir una sola consulta entre usuarios, guardar la credencial en el servidor y respetar `Retry-After` ante HTTP 429. [Cuotas, cabeceras y caché](https://sports.bzzoiro.com/docs/conventions/#rate-limits).
- **Actualización observada.** En Instituto–River, recibimos el gol y el estado final 70,02 s y 50,55 s después de detectarlos en Promiedos. El `FT` apto para puntuar se confirmó en una consulta posterior, 119,37 s después de detectar el cierre en Promiedos. En Vélez–Independiente el gol de Valdez apareció primero en nuestra captura de Bzzoiro, con 6,63 s de diferencia dentro del intervalo de sondeo. La caché documentada del listado en vivo es de 10 a 30 s. La hora de publicación en pantalla y el retraso antes de aparecer en Promiedos quedan fuera de estas cifras. [Caché documentada](https://sports.bzzoiro.com/docs/conventions/#caching) · [Ficha de Instituto–River](https://www.promiedos.com.ar/game/instituto-ac-cordoba-vs-river-plate/eijijdi).
- **Origen y disponibilidad.** Bzzoiro LLC declara que combina fuentes públicas, terceros y procesamiento propio. No publica el proveedor específico de los resultados de LPF ni un compromiso de disponibilidad o demora. La página de estado ayuda a investigar incidentes del servicio. Para una discrepancia de fixture o resultado, usar la publicación oficial de la LPF y conservar el último dato confirmado hasta resolverla. [Licencia, §§ 7 y 11](https://sports.bzzoiro.com/docs/api-license/) · [Términos, § 6](https://sports.bzzoiro.com/docs/terms/) · [Estado operativo](https://sports.bzzoiro.com/status/).
- **Uso de los datos.** La licencia v4.0 permite guardar datos para uso interno y mostrarlos dentro de la aplicación. Restringe publicarlos como un dataset o feed independiente. Si termina el acceso, contempla conservar datos para análisis, auditoría o reproducibilidad y seguir usando resultados derivados. La exhibición pública del historial bruto después de terminar el acceso queda por aclarar si se prevé una migración. Escudos y fotos tienen condiciones propias. [Licencia, §§ 2–6 y 14](https://sports.bzzoiro.com/docs/api-license/).
- **Por qué quedó primera.** OpenFootAPI Starter quedó con cobertura de la LPF y permisos sin acreditar en C-01. football-data.org Free publica marcadores demorados y su cobertura gratuita no incluye la LPF. API-Football Free publica 100 solicitudes diarias y restringe temporadas, con una cuota inferior al escenario de 684. Su plan Pro queda como alternativa paga si verificamos con la misma metodología cobertura, demora y derechos. La página de precios consultada el 29/11 muestra USD 16 al mes para Pro, frente a los USD 19 anotados el 24/11. El ensayo no comparó la fiabilidad de los planes pagos en vivo. [OpenFootAPI](https://openfootapi.com/pricing) · [football-data.org, cobertura y planes](https://www.football-data.org/coverage) · [football-data.org, demora](https://www.football-data.org/pricing) · [API-Football](https://www.api-football.com/pricing).
- **Alcance de C-02.** Empezar con la API HTTP que ya se probó. El WebSocket requiere un complemento y la cobertura depende del partido. Medir los tramos recepción, persistencia y actualización visible tanto del marcador como de los puntos. Cotejar el fixture de la edición elegida y respetar el objetivo de menos de cinco minutos desde el evento hasta la pantalla. [Cobertura del WebSocket](https://sports.bzzoiro.com/docs/websocket/football/) · [Acceso al WebSocket](https://sports.bzzoiro.com/docs/websocket/).

### Qué evidencia conservar

| Archivo o grupo | Valor para C-01 |
|---|---|
| `informe.md` y `tasks.md` | Entregables del cambio. El informe conserva método, resultados, referencias y decisión. El checklist registra los criterios verificados. |
| `muestras.csv` y los dos `*-instituto-river-2026-11-28.jsonl` | Evidencia principal del sondeo de liga, la concurrencia y la comparación en vivo de Instituto–River. Conservar localmente mientras haga falta reproducir las mediciones. |
| `promiedos-velez-independiente-2026-11-28.jsonl` y `bzzoiro-velez-independiente-2026-11-28.jsonl` | Respaldan los tiempos del gol y del suplementario, además del registro del incidente `FT`. Se eliminó la captura corta duplicada de Bzzoiro para este partido. |
| `bzzoiro-fixture-2026.json` y `bzzoiro-lpf-oficial-2026.html` | Instantáneas para repetir el cotejo exacto. Son opcionales si sólo se necesita el informe. Si se quiere repetir la comparación original, una consulta futura podría devolver un fixture actualizado. Guardar las copias localmente. |
| `bzzoiro-palmeiras-2026-11-28-tiempos.jsonl` | Evidencia de la prueba complementaria de Libertadores. Opcional para decidir sobre LPF y útil para revisar las cifras de esa final. |

El informe puede compartirse como resumen de los ensayos. Para una revisión técnica alcanza con las filas necesarias para reproducir las diferencias de tiempo y el conteo del fixture. Las capturas y descargas completas se conservan fuera del repositorio, en %LOCALAPPDATA%\PRODE-Bzzoiro-2026-11-28\evidencia-c01. El CSV principal permanece en la carpeta PRODE-Bzzoiro-2026-11-28. [Condiciones de uso y redistribución de Bzzoiro](https://sports.bzzoiro.com/docs/api-license/).
