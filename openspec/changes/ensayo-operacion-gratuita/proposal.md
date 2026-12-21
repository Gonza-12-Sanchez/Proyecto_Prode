# Proposal

## Why

[C-01](../archive/2026-11-29-fuente-gratuita-argentina/informe.md) habilitó Bzzoiro Free por HTTP para el ensayo con la Liga Profesional. Antes de elegir la base técnica del MVP, necesitamos medir el recorrido hasta la pantalla y comprobar que una combinación gratuita puede operar, enviar recordatorios y recuperarse de un fallo.

## What Changes

- Probar un circuito aislado con React/Vite, FastAPI y PostgreSQL, primero en local con datos sintéticos y luego en un entorno alojado de ensayo.
- Medir la demora del marcador y de los puntos de prueba hasta la pantalla, consultar la cobertura de la edición del piloto y registrar el consumo real de Bzzoiro.
- Comparar la persistencia tras reinicios, la conectividad, las tareas programadas, el arranque en frío y las cuotas del entorno alojado. Probar Web Push con la página cerrada y en una PWA instalada en iPhone.
- Ensayar respaldo, restauración en un destino separado y reversión de una versión. Entregar evidencia y un dictamen de factibilidad para C-03.

## Capabilities

### New Capabilities

Este cambio produce un ensayo desechable y evidencia de factibilidad para el MVP.

### Modified Capabilities

Las reglas vigentes del MVP se usan como criterios del ensayo.

## Impact

Los resultados orientan C-03, la sincronización de C-07, los recordatorios de C-13 y la preparación del piloto en C-16. Render para web/API y Supabase PostgreSQL son candidatos de ensayo. La selección final depende de la evidencia. El despliegue y los cambios externos requieren revisión previa según el [roadmap](../../../CHANGES.md#c-02-ensayo-operacion-gratuita).
