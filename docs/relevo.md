# Relevo del orquestador

## Abrir el proyecto

El repositorio está en `/home/javier/proyectos/multimedia-privado`. Abre esa carpeta en Codex o ejecuta `make orquestar` desde ella. Usa GPT‑6.2 Sol con esfuerzo `xhigh` para el orquestador, el implementador y el revisor. `make modelo` comprueba la configuración efectiva del proyecto. Contrasta también el modelo y el esfuerzo del chat. Javier mantiene el control de las prioridades, la apertura remota, las fuentes y el gasto.

## Estado al cierre

**Preparación de H5 registrada el 14 de diciembre de 2026.** El piloto sigue pendiente. El primer registro quedó en `c7ed3a5` en `main`. Pasaron `make estado`, `make estado-h3`, `make estado-h4`, `make modelo`, `make comprobar-docs` y los 10 casos de `make probar-coordinador`. El chat usó GPT‑6.2 Sol con `xhigh`. Jellyfin y Seerr dieron HTTP 200 en los tres laboratorios. En H3 seguían activos Sonarr, la fuente sintética y ambos qBittorrent. En H4, Radarr, ambos qBittorrent y la fuente de la instancia habitual estaban detenidos. La restauración y la revocación están pendientes de ensayo. El [tablero de H5](plan.md#preparación-de-h5--14-de-diciembre-de-2026) incluye las condiciones de apertura y los resultados de la búsqueda de fuentes gratuitas.

**H3 y H4 siguen aceptados en el laboratorio con fuentes sintéticas.** H3 quedó acreditado en `b640955` desde una instancia nueva. E1 arrancó después de la autoaprobación de T1. Ana activó E3 al 10 % y un proceso nuevo confirmó la captura sin duplicarla. La ventana conjunta con Luis añadió E6 y dejó fuera T2. H4 acreditó petición autoaprobada, descarga e importación de película. Consulta el [resultado de H3](precarga.md#aceptación-con-servicios-reales) y el [resultado de H4](adquisicion.md#aceptación-de-la-autoaprobación).

La evidencia privada de primera ejecución de H3 está en `.local/h3/validacion/evidencia.json`. La prueba de autoaprobación de H4 está en `.local/h4/autoaprobacion/evidencia.json`. Los informes de `aceptacion` conservan la repetición de H3 y la petición previa de H4 que se aprobó manualmente. En otra máquina, usa los resúmenes versionados y repite la aceptación en instancias de ensayo nuevas.

## Dónde está el contexto

| Si necesitas | Consulta |
| --- | --- |
| Alcance aprobado, estado de los hitos y decisiones del propietario | [Tablero](plan.md) y [contrato del servidor](arquitectura.md) |
| Trabajo del implementador, del revisor y del integrador | [Guía de colaboración](colaboracion.md) y el historial de Git |
| Regla de tres episodios, evidencia y límites de Sonarr | [Precarga](precarga.md), `make probar-h3` y `make probar-coordinador` |
| Prueba de adquisición y autoaprobación de película | [Adquisición](adquisicion.md) y `.local/h4/autoaprobacion/evidencia.json` |
| Decisiones, encargos y condiciones de apertura del piloto | [Preparación de H5](plan.md#preparación-de-h5--14-de-diciembre-de-2026) |
| Comprobaciones de documentación | `make comprobar-docs` y [criterio de revisión](colaboracion.md#documentación-en-cada-cambio) |

El laboratorio básico usa Moonfin en 18096 y Seerr en 15055. La instancia H3 habitual usa Moonfin en 18596, Seerr en 18555 y Sonarr en 18589. H4 usa Moonfin en 18496, Seerr en 18455 y Radarr en 18478. Consulta su estado con `make estado`, `make estado-h3` y `make estado-h4`. Cada instancia guarda sus credenciales por separado dentro de `.local/`. El remoto de GitHub es público. Publica cuando Javier lo encargue y mantén fuera de Git las credenciales y trazas locales.

## Decisiones que conserva el siguiente chat

- Los invitados buscan, piden y reproducen en Moonfin. Seerr aprueba automáticamente las nuevas solicitudes de películas y temporadas para las cuentas privadas. Jellyfin sirve la biblioteca.
- Para series, el coordinador autorizado tiene una ventana de tres posiciones, umbral inclusivo del 10 %, unión de espectadores y exclusión de episodios disponibles, en cola, sin emitir o de temporadas sin aprobar. La simulación y el ensayo de adquisición de película son recorridos distintos.
- En H3 el coordinador es la única vía automática de captura. Seerr conserva la autoaprobación y Sonarr mantiene la cola y la importación. La prueba usa una serie y una fuente sintética. Para el piloto hay que ampliar el catálogo, configurar la fuente que elija Javier y decidir cómo supervisar el proceso.
- Javier eligió ordenador y móvil y pidió una sola arquitectura de acceso para piloto y versión final. La propuesta pendiente de aprobación es Tailscale privado con Caddy para HTTPS. Registra la autorización antes de habilitar la vía de ensayo.
- Javier pidió investigar fuentes gratuitas. Se proponen *Sintel* de Blender Foundation y E4–E7 de *SideWays*. La correspondencia de *SideWays* con los catálogos de Seerr y Sonarr está pendiente. Las demás candidatas, sus condiciones y los enlaces comprobados están en el [tablero](plan.md#fuentes-gratuitas-para-h5). Registra el alcance que autorice Javier antes de habilitar la primera fuente.
- Los agentes entregan el cambio, la prueba reproducible, los resultados y lo pendiente. El integrador conserva los criterios, las decisiones y las pruebas en Git para que una sesión nueva pueda retomar el trabajo con los archivos pertinentes.

## Primer encargo técnico pendiente

Ejecuta el encargo de copia y restauración de H3 sintético del [tablero](plan.md#encargos-propuestos), mientras Javier decide la vía remota y la fuente. Usa un origen desechable y restaura en un proyecto Compose vacío con volúmenes, carpeta de estado y puertos de loopback propios. El revisor debe recuperar una cuenta invitada, la misma petición y su estado, el punto de reanudación y las reservas SQLite. Debe arrancar un proceso nuevo con el estado restaurado y acreditar que al repetir el evento el coordinador emite cero órdenes nuevas y Sonarr conserva una captura por episodio probado. El revisor ejecuta su prueba en un destino nuevo. El integrador repite el recorrido después de integrar y guarda el resultado.

Completa el ensayo local de revocación y conserva sus resultados. Con la autorización de Javier para la fuente, prueba una película y una serie en Moonfin, incluida la reserva de disco. La comprobación de HTTPS desde los dispositivos elegidos y una red exterior requiere autorización para habilitar la vía de ensayo. Javier decide después si se abre el piloto a invitados.

## Prompt para el siguiente chat

```text
Retoma la coordinación de H5 en /home/javier/proyectos/multimedia-privado con Javier como propietario. Usa GPT-6.2 Sol y razonamiento xhigh. Lee AGENTS.md, docs/relevo.md y la preparación de H5 en docs/plan.md. Contrasta la rama, los laboratorios y el modelo con make estado, make estado-h3, make estado-h4 y make modelo, y comprueba el modelo del chat.

H3 y H4 están aceptados con fuentes sintéticas. Implementa y revisa el ensayo de restauración descrito en el tablero. Parte de un origen H3 de ensayo y restaura la copia en un proyecto Compose vacío, con puertos de loopback, volúmenes y rutas propios. Comprueba con servicios reales y una sesión nueva de Moonfin que el invitado conserva su identidad y permisos, la misma petición con su estado y el punto de reanudación. Comprueba la integridad y las reservas SQLite y acredita cero órdenes nuevas al repetir el evento tras reiniciar el coordinador. Haz la revisión en un destino nuevo y registra la prueba de revocación y sus resultados.

Javier eligió ordenador y móvil y pidió mantener la misma vía remota en el piloto y en la versión final. Confirma la propuesta de Tailscale privado con Caddy y registra la autorización antes de habilitar la vía de ensayo. El tablero recoge la búsqueda de fuentes gratuitas. Las primeras candidatas son Sintel y E4–E7 de SideWays. Comprueba el encaje de la serie en Seerr y Sonarr y registra la autorización de Javier para la fuente antes de habilitarla. Completa el ensayo de película y serie y la comprobación de HTTPS y revocación en ambos dispositivos. Lleva a Javier la decisión de abrir el piloto con los resultados y lo pendiente.

Al cerrar H5, actualiza docs/plan.md y docs/relevo.md, guarda el cierre en Git, verifica el prompt con make relevo y pega su texto completo en la respuesta final.
```
