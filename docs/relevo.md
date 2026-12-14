# Relevo del orquestador

## Abrir el proyecto

El repositorio está en `/home/javier/proyectos/multimedia-privado`. Abre esa carpeta en Codex o ejecuta `make orquestar` desde ella. Usa GPT‑6.2 Sol con esfuerzo `xhigh` para el orquestador, el implementador y el revisor. `make modelo` comprueba la configuración efectiva. Javier mantiene el control de las prioridades, la apertura remota, las fuentes y el gasto.

## Estado al cierre

**H3 y H4 aceptados en el laboratorio.** H3 quedó acreditado en `b640955` desde una instancia nueva. E1 arrancó después de la autoaprobación de T1. Ana activó E3 al 10 % y un proceso nuevo confirmó la captura sin duplicarla. La ventana conjunta con Luis añadió E6 y dejó fuera T2. H4 acreditó petición autoaprobada, descarga e importación de película. Consulta el [resultado de H3](precarga.md#aceptación-con-servicios-reales) y el [resultado de H4](adquisicion.md#aceptación-de-la-autoaprobación).

La aceptación deja evidencia privada en `.local/h3/aceptacion/evidencia.json` y `.local/h4/aceptacion/evidencia.json`. En este equipo se conserva el informe H3 de primera ejecución en `.local/h3/validacion/evidencia.json`. En otra máquina, usa los resúmenes versionados y ejecuta los comandos de aceptación para esa instalación.

## Dónde está el contexto

| Si necesitas | Consulta |
| --- | --- |
| Alcance aprobado, estado de los hitos y decisiones del propietario | [Tablero](plan.md) y [contrato del servidor](arquitectura.md) |
| Trabajo del implementador, del revisor y del integrador | [Guía de colaboración](colaboracion.md) y el historial de Git |
| Regla de tres episodios, evidencia y límites de Sonarr | [Precarga](precarga.md), `make probar-h3` y `make probar-coordinador` |
| Prueba de adquisición de película y sus datos | [Adquisición](adquisicion.md) y `.local/h4/aceptacion/evidencia.json` tras un ensayo completado |
| Comprobaciones de documentación | `make comprobar-docs` y [criterio de revisión](colaboracion.md#documentación-en-cada-cambio) |

El laboratorio básico usa Moonfin en 18096 y Seerr en 15055. La instancia H3 habitual usa Moonfin en 18596, Seerr en 18555 y Sonarr en 18589. H4 usa Moonfin en 18496, Seerr en 18455 y Radarr en 18478. Consulta su estado con `make estado`, `make estado-h3` y `make estado-h4`. Cada instancia guarda sus credenciales por separado dentro de `.local/`. El remoto de GitHub es público. Publica cuando Javier lo encargue y mantén fuera de Git las credenciales y trazas locales.

## Decisiones que conserva el siguiente chat

- Los invitados buscan, piden y reproducen en Moonfin. Seerr aprueba automáticamente las nuevas solicitudes de películas y temporadas para las cuentas privadas. Jellyfin sirve la biblioteca.
- Para series, el coordinador autorizado tiene una ventana de tres posiciones, umbral inclusivo del 10 %, unión de espectadores y exclusión de episodios disponibles, en cola, sin emitir o de temporadas sin aprobar. La simulación y el ensayo de adquisición de película son recorridos distintos.
- En H3 el coordinador es la única vía automática de captura. Seerr conserva la autoaprobación y Sonarr mantiene la cola y la importación. La prueba usa una serie y una fuente sintética. Para el piloto hay que ampliar el catálogo, configurar la fuente que elija Javier y decidir cómo supervisar el proceso.
- Antes de abrir H5, Javier debe decidir los dispositivos, el acceso y la fuente autorizada. El piloto requiere una prueba de restauración y revocación de invitado.
- Los agentes entregan el cambio, la prueba reproducible, los resultados y lo pendiente. El integrador conserva los criterios, las decisiones y las pruebas en Git para que una sesión nueva pueda retomar el trabajo con los archivos pertinentes.

## Primer encargo técnico pendiente

Para preparar H5, presenta a Javier las decisiones sobre dispositivos, acceso remoto y primera fuente autorizada. Mientras toma esas decisiones, el primer encargo técnico reproducible es una copia y restauración en otro proyecto Compose. Debe recuperar una cuenta invitada, una petición y su estado, el progreso de reproducción y el registro SQLite del coordinador. El revisor valida esos resultados en la instancia restaurada sin cambiar los datos del laboratorio activo.

Después, prueba una película y una serie con la fuente que Javier haya elegido. Conserva el flujo de una sola aplicación, la reserva de disco y la distinción entre petición aprobada, cola y disponibilidad. La exposición remota queda para cuando estén validados el acceso desde los dispositivos elegidos y la revocación del invitado.

## Prompt para el siguiente chat

```text
Asume la coordinación técnica de /home/javier/proyectos/multimedia-privado con Javier como propietario. Trabaja con GPT-6.2 Sol y razonamiento xhigh. Lee AGENTS.md, docs/relevo.md y docs/plan.md. Verifica la rama, los laboratorios y el modelo con make estado, make estado-h3, make estado-h4 y make modelo.

H3 y H4 ya están aceptados en el laboratorio con fuentes sintéticas. Prepara H5 con Javier. Presenta las decisiones sobre dispositivos, acceso remoto y primera fuente autorizada. Propón el encargo del implementador y la prueba del revisor para restaurar en una instancia aislada una cuenta invitada, una petición, el progreso de reproducción y el estado del coordinador. Pide la decisión de Javier antes de habilitar una fuente nueva o abrir el acceso remoto. Registra las pruebas y qué falta para abrir el piloto.

Al cerrar el hito, actualiza el tablero y el relevo, verifica el prompt con make relevo y pega su texto completo en tu respuesta final para que Javier pueda abrir el chat siguiente.
```
