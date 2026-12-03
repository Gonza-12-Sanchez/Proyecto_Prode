# PRODE · Modelo de datos del MVP

Propuesta de modelo lógico para PostgreSQL. Describe qué guardar y cómo se relaciona en el MVP. Los cambios del [roadmap](../CHANGES.md) definirán los contratos, las restricciones, los índices y las migraciones. Las reglas vigentes están en el [Discovery](discovery.md#7-reglas-de-negocio-aprobadas).

## Liga, temporada y fase

**Liga** es la competición que seguimos, por ejemplo, la Liga Profesional Argentina. **Temporada** es una edición concreta de esa liga, por ejemplo, la de 2026. **Fase** es una parte de la temporada, como el Apertura, el Clausura o una etapa de sus eliminatorias. Usamos `Liga` y `Temporada` para nombrar lo que en el primer diagrama llamábamos `Competición` y `Edición`.

Una liga puede tener varias temporadas. Cada prode pertenece a una sola temporada. El piloto usará la que esté vigente cuando empiece.

## Diagrama entidad-relación

```mermaid
erDiagram
    LIGA ||--o{ TEMPORADA : tiene
    TEMPORADA ||--o{ FASE : contiene
    FASE ||--o{ PARTIDO : agrupa
    EQUIPO ||--o{ PARTIDO : juega_de_local
    EQUIPO ||--o{ PARTIDO : juega_de_visitante
    PARTIDO ||--o{ RESULTADO : registra_versiones
    TEMPORADA ||--o{ PRODE : delimita
    USUARIO ||--o{ PRODE : crea
    PRODE ||--o{ INVITACION : tiene
    PRODE ||--o{ MEMBRESIA : tiene
    USUARIO ||--o{ MEMBRESIA : participa
    MEMBRESIA ||--o{ PRONOSTICO : guarda
    PARTIDO ||--o{ PRONOSTICO : recibe
    PRONOSTICO ||--o| PUNTAJE : obtiene
    RESULTADO ||--o{ PUNTAJE : fundamenta
    USUARIO ||--o| PREFERENCIA_DE_AVISO : configura
    USUARIO ||--o{ SUSCRIPCION_PUSH : registra
    USUARIO ||--o{ RECORDATORIO : recibe
    PARTIDO ||--o{ RECORDATORIO : motiva
    EJECUCION_DE_SINCRONIZACION ||--o{ CAMBIO_DEL_PROVEEDOR : registra
    PARTIDO ||--o{ CAMBIO_DEL_PROVEEDOR : recibe
    USUARIO ||--o{ INTERVENCION_SOBRE_EL_RESULTADO : realiza
    PARTIDO ||--o{ INTERVENCION_SOBRE_EL_RESULTADO : registra
```

Por ejemplo, `PRODE ||--o{ MEMBRESIA` indica que **cada membresía pertenece a un solo prode** y que **un prode puede tener varias membresías**. `PRONOSTICO ||--o| PUNTAJE` indica que un pronóstico puede estar pendiente de puntuar y luego tener un único puntaje vigente.

## Qué guarda cada entidad

| Entidad | Datos principales | Para qué sirven |
|---|---|---|
| **Liga** | ID y nombre. | Identifica la competición a la que pertenecen las temporadas. |
| **Temporada** | ID, liga y etiqueta de temporada. | Separa el fixture y los prodes de cada año deportivo. |
| **Fase** | ID, temporada, nombre y relación con la fase principal cuando corresponda. | Ubica el partido en Apertura, Clausura o una etapa de sus eliminatorias. |
| **Equipo** | ID interno, identificador en Bzzoiro y nombre. | Identifica al mismo club en distintos partidos. El ID externo también permite pedir el escudo cuando corresponda. |
| **Partido** | ID interno, referencia de Bzzoiro, fase, jornada si corresponde, local, visitante, horario vigente, estado y última sincronización. | Es el registro común del calendario y los prodes. Un cambio de horario actualiza ese encuentro. |
| **Resultado** | Partido, marcador de 90 minutos más descuento, origen, estado de validación y fecha. Si se muestran alargue y tanda, se guardan separados. | Permite identificar qué versión del marcador se usó para puntuar y conservar las correcciones. |
| **Usuario** | Identificador estable de Supabase Auth y alias visible. | Une la cuenta de acceso con la actividad en PRODE. El correo y las credenciales quedan a cargo de Auth. |
| **Prode** | Nombre, creador, temporada, alcance de fases, reglas vigentes, fecha de creación y estado. | Identifica el grupo privado y los partidos que entran según su alcance. |
| **Invitación** | Prode, referencia del enlace o código y estado. | Permite validar el ingreso al grupo. |
| **Membresía** | Usuario, prode y fecha de ingreso. | Permite comprobar el acceso y desde qué momento se pueden sumar puntos. |
| **Pronóstico** | Membresía, partido, goles previstos del local y visitante, fecha de guardado. | Registra qué marcador eligió esa persona para ese partido en ese prode. |
| **Puntaje** | Pronóstico, versión del resultado que se usó y puntos asignados. | Permite explicar los puntos de un partido y recalcular el ranking si el resultado cambia. |
| **Preferencia de aviso** | Usuario, avisos habilitados y minutos de anticipación. | Guarda la elección de recibir recordatorios. La anticipación inicial definida es de 30 minutos. |
| **Suscripción Push** | Usuario, dirección de entrega, claves de la suscripción y estado. | Identifica el navegador o dispositivo autorizado. Estos datos se guardan con acceso restringido. |
| **Recordatorio** | Usuario, partido, estado y fecha de envío. | Registra el aviso agrupado por usuario y partido y permite deduplicar reintentos. |
| **Ejecución de sincronización** | Tipo de tarea, horas de inicio y fin, estado y resumen de fallos. | Permite revisar cuándo se actualizó el fixture, qué falló y qué se puede reintentar. |
| **Cambio del proveedor** | Ejecución, partido, evento externo y valores relevantes recibidos. | Da trazabilidad a reprogramaciones y cambios de estado o marcador. |
| **Intervención sobre el resultado** | Partido, autor, motivo, evidencia, fecha y valores anterior y nuevo. | Deja constancia de una corrección excepcional o de su retiro por personal autorizado. |

## Reglas que debe sostener el modelo

- **Identidad del partido.** El ID interno se conserva al reprogramar un encuentro, incluso si Bzzoiro lo vincula a otro ID. El calendario y los prodes consultan el mismo registro. Se conserva la referencia externa previa cuando hace falta conciliar una reprogramación.
- **Alcance y membresía.** Cada persona tiene una membresía por prode y puede puntuar por los partidos futuros que le correspondan desde su ingreso. Al primer partido se fijan la temporada, las fases y las reglas. Los cruces oficiales agregados y las reprogramaciones siguen entrando según ese criterio.
- **Pronósticos.** Hay un marcador guardado por membresía y partido. FastAPI comprueba permisos y aplica el horario vigente con hora de servidor. Si se guarda una jornada y parte de ella ya cerró, se guardan los pronósticos válidos de encuentros abiertos y se informa cada rechazo. Los pronósticos ajenos se muestran a los miembros autorizados después del inicio.
- **Resultados, puntos y ranking.** Sólo se puntúa un final con marcador reglamentario válido y completo. Son 3 puntos por exacto, 1 por acertar sólo el ganador o el empate y 0 si falla. Un partido pendiente de validar queda sin puntaje. Al corregir el resultado se recalcula el puntaje vigente sin duplicarlo. El ranking se obtiene de esos puntajes por prode. Ordena por puntos, luego por exactos y comparte posición si persiste el empate.
- **Recordatorios.** Antes del envío, el servidor aplica el horario vigente y comprueba en qué prodes sigue faltando un pronóstico. Genera un único aviso lógico por persona y partido, agrupando los prodes pendientes.
- **Acceso a los datos.** El calendario expone los datos deportivos públicos. FastAPI valida identidad y membresía para pronósticos y datos privados. Los tokens del proveedor y las credenciales de base quedan en el entorno del servidor.

## Cómo llegan y se usan los datos

Una tarea programada del backend consulta Bzzoiro y guarda en PostgreSQL los cambios validados. El frontend lee la API de PRODE para mostrar el mismo fixture en el calendario y dentro de cada prode. Si Bzzoiro falla, se conserva el último dato conocido junto con su hora de actualización y se señala la demora cuando corresponda.

C-02 mide cuánto tarda un cambio en llegar a pantalla y prueba la persistencia y restauración. C-04 define el esquema base. C-05 y C-07 a C-10 desarrollan identidad, sincronización y juego. C-13 y C-14 detallan recordatorios, supervisión e intervención excepcional.

[Evidencia de C-01](../openspec/changes/archive/2026-11-29-fuente-gratuita-argentina/informe.md)
