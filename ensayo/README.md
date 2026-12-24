# Ensayo local de C-02

Este backend usa una base PostgreSQL dedicada al ensayo. Por defecto carga un partido sintético. Usá Python 3.12 y PostgreSQL 17 para reproducir la prueba realizada.

- [`backend/`](backend/) contiene FastAPI, la integración con Bzzoiro, las dependencias y las pruebas de Python.
- [`frontend/`](frontend/) contiene el monitor React/Vite, la captura de latencia y sus pruebas en Chromium.
- [`muestras/`](muestras/) contiene datos de prueba reproducibles.

## Pruebas

Instalá las dependencias de `ensayo/backend/requirements.txt` en un entorno virtual. Los tests necesitan `initdb` y `pg_ctl` en `PATH`. En Windows podés indicar la carpeta de binarios mediante `PRODE_TEST_PG_BIN`.

```powershell
$env:PRODE_TEST_PG_BIN = 'C:/Program Files/PostgreSQL/17/bin'
python -m pytest -q ensayo/backend/tests
```

La prueba crea un clúster temporal, lo inicia en loopback con un puerto libre y lo detiene al terminar. Comprueba que el marcador guardado siga disponible después de reiniciar PostgreSQL y volver a iniciar la aplicación.

## API

Configurá `C02_DATABASE_URL` con la URL de una base vacía dedicada al ensayo y `C02_WRITE_TOKEN` con un secreto de prueba. Para levantar la API desde la raíz del repositorio, ejecutá `python -m uvicorn ensayo.backend.api:app_from_env --factory`.

- `GET /api/ensayo/partido` devuelve el partido y el último marcador guardado.
- `PUT /api/ensayo/partido` actualiza el estado y los goles. Recibe `Authorization: Bearer <token>` y un cuerpo como `{"estado":"en_juego","goles_local":1,"goles_visitante":0}`.

## Web Push del ensayo

El backend de avisos es opcional: si faltan `C02_PUSH_TOKEN`, `C02_VAPID_PRIVATE_KEY` o `C02_VAPID_SUBJECT`, la API sigue funcionando y los endpoints de push responden 503. Las tablas `c02_push_suscripcion` y `c02_push_envio` se crean al iniciar la aplicación. Las respuestas y los logs no incluyen el endpoint completo, `p256dh`, `auth` ni credenciales; a lo sumo el host.

- `POST /api/ensayo/push/suscripcion` registra o actualiza una suscripción (`usuario`, `suscripcion.endpoint`, `suscripcion.keys.p256dh`, `suscripcion.keys.auth`, `user_agent` opcional). Solo acepta endpoints `https://` de servicios de push conocidos y, si la suscripción estaba dada de baja, la reactiva.
- `POST /api/ensayo/push/baja` marca la baja por `endpoint` y responde `{"dada_de_baja": true|false}`; repetir la baja no cambia el estado.
- `POST /api/ensayo/push/probar` envía un aviso de prueba a las suscripciones activas de `usuario` con VAPID, `ttl=600`, `timeout=10` y `Urgency: high` (prioridad alta para Android en Doze), y registra cada intento. Un 404 o 410 del servicio da de baja la suscripción; otros errores quedan registrados sin darla de baja.

Los tres endpoints requieren `Authorization: Bearer <C02_PUSH_TOKEN>`.

## Sondeo de Bzzoiro

Para seguir un partido de la LPF, configurá `C02_BZZOIRO_TOKEN` como secreto del proceso de FastAPI y `C02_BZZOIRO_EVENTO` con el ID del partido en Bzzoiro. Arrancá la API con un solo proceso y durante la ventana que querés medir. El monitor usa el mismo GET. Mientras espera la primera respuesta válida, el GET responde 503 y en este modo el PUT manual queda deshabilitado. Los registros de Bzzoiro se guardan separados del partido sintético.

FastAPI consulta la lista en vivo de la liga 85 y busca el detalle del evento cuando sale de esa lista. El intervalo entre sondeos es de al menos 30 segundos y HTTP 429 amplía la espera según `Retry-After`. Cada ciclo registra en UTC la recepción, la escritura si hubo un cambio, las peticiones y la cuota devuelta. El final habilita puntos cuando el incidente `FT` aporta ambos goles reglamentarios. Ante un fallo, el monitor conserva el último dato guardado.

La [muestra simulada](muestras/bzzoiro-simulado.jsonl) recorre un marcador en juego, HTTP 429 y un final cuyo 2–1 reglamentario difiere del 3–1 general. Se reproduce con `python -m pytest -q ensayo/backend/tests/test_bzzoiro.py -k reproduce_muestra`. El ensayo autenticado debe corroborar los campos del incidente en el partido observado y medir la demora real. [Documentación de partidos](https://sports.bzzoiro.com/docs/football/events/) · [Cuotas y cabeceras](https://sports.bzzoiro.com/docs/conventions/#rate-limits)

### Medición de un partido real

La final del Clausura 2026, Rosario Central–River, está programada para el sábado 12 de diciembre a las 19:00 de Argentina (22:00 UTC). El listado autenticado de la liga 85 consultado el 10 de diciembre devolvió el evento `657128`, marcado `notstarted`. Su ID y hora coinciden con el fixture público del proveedor. [Programación oficial de la LPF](https://www.ligaprofesional.ar/notas/primera/2026/12/07/rosario-central-river-la-gran-final) · [Fixture público del proveedor](https://sports.bzzoiro.com/leagues/85/)

1. Comprobá el acceso con `C02_BZZOIRO_TOKEN` y guardá el ID confirmado en `C02_BZZOIRO_EVENTO`. Arrancá el monitor antes del partido para que pueda detectar cambios sobre una lectura previa.
2. Para cada gol y para el final, registrá el último instante sin cambio y el primero con cambio en una referencia independiente. Anotá su origen, zona horaria y resolución. Si medís desde una transmisión o un relato, registrá la demora respecto de esa observación y conservá el minuto del partido como dato separado.
3. Cruzá la referencia con `recibido_en` y `escrito_en` del servidor. Registrá en UTC cuándo aparece el marcador en el navegador y, por separado, cuándo aparecen los puntos. Si la hora de referencia queda acotada entre dos observaciones, informá el intervalo de demora y comparalo con 300 segundos.
4. Sumá `peticiones`, guardá los HTTP 429 y la cuota restante que el proveedor informe. Al terminar, detené el sondeo y conservá el resultado con los logs del ensayo libres de credenciales. Si el partido termina sin goles, elegí otro encuentro para esa medición.

Con FastAPI y Vite activos, ejecutá desde la raíz del repositorio estas líneas en una segunda PowerShell. La ruta del navegador corresponde a la instalación local del ensayo.

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = (Resolve-Path 'tmp/c02-playwright').Path
node ensayo/frontend/captura-latencia.mjs | Tee-Object -FilePath tmp/c02-navegador.jsonl
```

Chromium en segundo plano registra `visible_en` en UTC junto con el estado, el marcador y los puntos, al observar un cambio en la pantalla. Ignora las lecturas repetidas y las interrupciones de conexión. Guardá por separado las horas de la referencia independiente. Detené la captura con `Ctrl+C` al cerrar el ensayo.

## Monitor de partidos

Con la API escuchando en `127.0.0.1:8000`, ejecutá `npm ci` y `npm run dev` en `ensayo/frontend`. Vite muestra la dirección local del monitor y reenvía las lecturas a FastAPI. La pantalla se actualiza cada cinco segundos y también tiene un botón para volver a consultar.

Para recorrer los tres estados con la aplicación abierta, enviá estas muestras a la API desde PowerShell con el token de escritura configurado en el entorno:

```powershell
$partido = 'http://127.0.0.1:8000/api/ensayo/partido'
$headers = @{ Authorization = "Bearer $env:C02_WRITE_TOKEN" }
$muestras = @(
    '{"estado":"en_juego","goles_local":1,"goles_visitante":0}',
    '{"estado":"finalizado","goles_local":null,"goles_visitante":null}',
    '{"estado":"finalizado","goles_local":2,"goles_visitante":1}'
)
foreach ($muestra in $muestras) {
    Invoke-RestMethod -Uri $partido -Method Put -Headers $headers -ContentType 'application/json' -Body $muestra
    Read-Host 'Revisá la pantalla y presioná Enter para continuar'
}
```

La API de este ensayo interpreta los goles de un final como marcador reglamentario de prueba. El pronóstico fijo es 2–1. El monitor muestra un gol, un final pendiente y tres puntos cuando se confirma el 2–1. La demora mostrada va desde la escritura hasta que el navegador detecta el cambio, con ambos servicios en la misma máquina.

`npm run build` comprueba TypeScript y compila la interfaz. Para ejecutar las pruebas en navegador desde `ensayo/frontend`, instalá Chromium con `npx playwright install chromium --only-shell` y ejecutá `npm test`. Para incluir la prueba del circuito real, arrancá la API sobre una base sintética y configurá `C02_SMOKE_TOKEN` con el token de escritura de esa API. Esa prueba cambia el marcador del partido sintético.

## Recuperación local

Ejecutá `python -m pytest -q -s ensayo/backend/tests/test_partido.py -k restaura_un_respaldo` con los binarios de PostgreSQL configurados. La prueba genera un volcado lógico con `pg_dump --format=custom`, lo restaura con `pg_restore --single-transaction` en una segunda base vacía del mismo clúster y arranca FastAPI contra el destino. Compara todas las filas y restricciones y comprueba que el origen conserva la escritura hecha después de la copia. El circuito actual tiene una tabla y carece de relaciones entre tablas. [Manual de pg_dump](https://www.postgresql.org/docs/17/app-pgdump.html) · [Manual de pg_restore](https://www.postgresql.org/docs/17/app-pgrestore.html)

Para el ensayo alojado queda pendiente repetir el procedimiento con un destino separado, reiniciar la versión anterior usando su referencia de despliegue y validar el marcador recuperado por GET. Como punto de partida para la retención del ensayo, conservar las dos últimas copias verificadas y generar una antes de cada cambio de versión. Ajustar esa retención con los tiempos y el almacenamiento del entorno elegido.
