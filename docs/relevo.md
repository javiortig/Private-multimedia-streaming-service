# Relevo del orquestador

## Abrir el proyecto

El repositorio está en `/home/javier/proyectos/multimedia-privado`. Abre esa carpeta en Codex o ejecuta `make orquestar` desde ella. Usa GPT‑6.2 Sol con esfuerzo `xhigh` para el orquestador, el implementador y el revisor. `make modelo` comprueba la configuración efectiva del proyecto. Contrasta también el modelo y el esfuerzo del chat. Javier mantiene el control de las prioridades, la apertura remota, las fuentes y el gasto.

## Estado al cierre

**H5 cerrado el 15 de diciembre de 2026 con el ensayo privado validado por decisión de Javier.** Se restauraron una invitada, su petición de T1, 65 segundos de progreso y las reservas SQLite. El coordinador emitió cero órdenes nuevas tras reiniciar. *Sintel* y los cuatro primeros episodios de *Pioneer One* se adquirieron e importaron en la misma instancia. Por HTTPS en Tailscale, Moonfin para Android guardó *Sintel* en 87,743 segundos y Firefox en el ordenador reanudó en 87,74. La retirada del permiso de red impidió el acceso del ordenador y la revocación de Ana invalidó su token previo. La referencia de las pruebas remotas es `d6d7125`. La instalación y el coordinador quedan activos con acceso privado para los dos dispositivos de Javier. [Pruebas y cierre de H5](plan.md#ejecución-de-h5).

**H3 y H4 siguen aceptados en el laboratorio con fuentes sintéticas.** H3 quedó acreditado en `b640955` desde una instancia nueva. E1 arrancó después de la autoaprobación de T1. Ana activó E3 al 10 % y un proceso nuevo confirmó la captura sin duplicarla. La ventana conjunta con Luis añadió E6 y dejó fuera T2. H4 acreditó petición autoaprobada, descarga e importación de película. Consulta el [resultado de H3](precarga.md#aceptación-con-servicios-reales) y el [resultado de H4](adquisicion.md#aceptación-de-la-autoaprobación).

La evidencia privada de primera ejecución de H3 está en `.local/h3/validacion/evidencia.json`. La prueba de autoaprobación de H4 está en `.local/h4/autoaprobacion/evidencia.json`. Los informes de `aceptacion` conservan la repetición de H3 y la petición previa de H4 que se aprobó manualmente. En otra máquina, usa los resúmenes versionados y repite la aceptación en instancias de ensayo nuevas.

## Dónde está el contexto

| Si necesitas | Consulta |
| --- | --- |
| Alcance aprobado, estado de los hitos y decisiones del propietario | [Tablero](plan.md) y [contrato del servidor](arquitectura.md) |
| Diseño de H6, comparación con la guía y criterios de aceptación | [Adquisición de contenido](plan.md#h6--adquisición-de-contenido) |
| Trabajo del implementador, del revisor y del integrador | [Guía de colaboración](colaboracion.md) y el historial de Git |
| Regla de tres episodios, evidencia y límites de Sonarr | [Precarga](precarga.md), `make probar-h3` y `make probar-coordinador` |
| Prueba de adquisición y autoaprobación de película | [Adquisición](adquisicion.md) y `.local/h4/autoaprobacion/evidencia.json` |
| Cierre del piloto privado y evidencia de restauración y acceso | [Pruebas de H5](plan.md#ejecución-de-h5) |
| Comprobaciones de documentación | `make comprobar-docs` y [criterio de revisión](colaboracion.md#documentación-en-cada-cambio) |

El laboratorio básico usa Moonfin en 18096 y Seerr en 15055. La instancia H3 habitual usa Moonfin en 18596, Seerr en 18555 y Sonarr en 18589. H4 usa Moonfin en 18496, Seerr en 18455 y Radarr en 18478. Consulta su estado con `make estado`, `make estado-h3` y `make estado-h4`. Cada instancia guarda sus credenciales por separado dentro de `.local/`. El remoto de GitHub es público. Publica cuando Javier lo encargue y mantén fuera de Git las credenciales y trazas locales.

## Decisiones que conserva el siguiente chat

- Los invitados buscan, piden y reproducen en Moonfin. Seerr aprueba automáticamente las nuevas solicitudes de películas y temporadas para las cuentas privadas. Jellyfin sirve la biblioteca.
- Para series, el coordinador autorizado tiene una ventana de tres posiciones, umbral inclusivo del 10 %, unión de espectadores y exclusión de episodios disponibles, en cola, sin emitir o de temporadas sin aprobar. La simulación y el ensayo de adquisición de película son recorridos distintos.
- En H3 el coordinador es la única vía automática de captura. Seerr conserva la autoaprobación y Sonarr mantiene la cola y la importación. La prueba usa una serie y una fuente sintética. Para el piloto hay que ampliar el catálogo, configurar la fuente que elija Javier y decidir cómo supervisar el proceso.
- Javier eligió ordenador y móvil, pidió una sola arquitectura de acceso para piloto y versión final y cerró H5 con el ensayo privado de Tailscale y Caddy para HTTPS validado. La apertura a otros invitados requiere su autorización.
- Javier autorizó estudiar y ensayar fuentes gratuitas y pidió priorizar las de catálogo amplio. El ensayo acreditó *Sintel* de Blender Foundation y E1–E4 de *Pioneer One* desde Internet Archive. Las condiciones y las demás candidatas están en el [tablero](plan.md#fuentes-gratuitas-para-h5).
- Usa un solo chat de coordinación por hito. Javier abre el chat del siguiente hito con el prompt que entrega el integrador al cierre.
- Los agentes entregan el cambio, la prueba reproducible, los resultados y lo pendiente. El integrador conserva los criterios, las decisiones y las pruebas en Git para que una sesión nueva pueda retomar el trabajo con los archivos pertinentes.

## Primer encargo técnico pendiente

Javier dio el visto bueno al diseño de [H6 · Adquisición de contenido](plan.md#h6--adquisición-de-contenido). La implementación y la aceptación del laboratorio H6 quedan pendientes. El primer encargo es crear una instancia aislada y comparar la cobertura útil de colecciones amplias, mientras se prepara el recorrido con fuentes sintéticas y gestores sin los títulos de prueba. A partir de esa evidencia se eligen las ediciones del ensayo real y se verifica el recorrido completo, incluidos los títulos sin ficha o sin edición. Javier conserva las decisiones sobre las fuentes nuevas que se habiliten en su servicio, las invitaciones y el acceso remoto.

## Prompt para el siguiente chat

```text
Ejecuta H6, Adquisición de contenido, en /home/javier/proyectos/multimedia-privado, con Javier como propietario. Usa GPT-6.2 Sol con razonamiento xhigh y comprueba el selector del chat. Lee AGENTS.md, docs/relevo.md, el apartado H6 de docs/plan.md y docs/arquitectura.md. Contrasta Git y los laboratorios con make estado, make estado-h3, make estado-h4 y make modelo. H5 quedó cerrado con el ensayo privado validado. H6 tiene el diseño acordado y la implementación pendiente.

El resultado que Javier pide es que cualquier cuenta invitada habilitada pueda solicitar cualquier película o temporada sin aprobación manual. Conserva Moonfin, Moonbase y Seerr para títulos con ficha. Para los que carezcan de ella, ofrece una vía autenticada que registre título, tipo, año si se conoce y temporada cuando corresponda. Comprueba la experiencia en el navegador del ordenador y en Moonfin para Android. El invitado debe poder consultar si su petición espera identificación o una edición, está en cola o ya se puede reproducir. Una petición en espera debe avanzar cuando aparezca una edición compatible.

Empieza por un proyecto Compose H6 con puertos de loopback, volúmenes y estado propios. Reutiliza H3–H5 y avanza con datos sintéticos mientras comparas Feature Films, Classic TV y la National Screening Room. Mide cobertura útil por títulos únicos y registra identidad de catálogo, procedencia, archivo, permiso, atribución, tamaño y pistas por edición. Evalúa Prowlarr para índices compatibles y la importación directa para catálogos con descarga por HTTPS. Lleva a Javier la recomendación de fuentes antes de habilitarlas en su servicio. Mantén el acceso de H5 limitado a sus dos dispositivos hasta que Javier decida ampliarlo.

Conserva Radarr para películas. Da de alta en Sonarr una serie nueva a partir de su petición y mantén al coordinador como única vía automática de captura. Conserva el primer episodio emitido, el umbral del 10 %, la ventana de tres y los límites por temporada. Comparte las adquisiciones concurrentes, reconcilia tras reinicios y comprueba el espacio de disco y los enlaces duros del recorrido BitTorrent.

La revisión empieza con gestores sin los títulos de ensayo y usa dos invitados. Acredita con servicios reales una película y una temporada de dos fuentes, desde la autoaprobación hasta la importación y reproducción. Repite una petición con el segundo invitado y reinicia con una descarga en curso para comprobar que solo hay una adquisición. Verifica una petición con ficha pero sin edición, otra sin ficha y el avance automático de la primera al aparecer una edición. Comprueba la ventana de series y deja un comando reproducible, los resultados y lo pendiente. Distingue las pruebas reales de las simuladas y guarda la evidencia sensible en .local/.

Mantén la ejecución y las decisiones de H6 en un solo chat. Cuando se cumpla la aceptación, actualiza docs/plan.md y docs/relevo.md, guarda el cierre en Git local, ejecuta make relevo y pega el prompt completo del siguiente hito en la respuesta final. Publica en GitHub solo si Javier lo encarga.
```
