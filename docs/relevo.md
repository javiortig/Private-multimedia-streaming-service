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

Presenta a Javier el primer lote para ampliar el catálogo privado. Prioriza colecciones amplias de películas y series del [inventario de H5](plan.md#fuentes-gratuitas-para-h5), como Feature Films y Classic TV de Internet Archive, y contrasta sus fichas con el titular o distribuidor. Para cada edición seleccionada registra identificador de catálogo, autor, URL, licencia, atribución, tamaño y pistas. El resultado debe poder reproducirse con un comando en una instancia de ensayo y acreditar la petición, importación y reproducción en Moonfin de las ediciones incluidas. El registro indica por qué quedó fuera cualquier edición sin permiso verificable o sin correspondencia en los gestores. Javier mantiene el control de las fuentes, las invitaciones y el alcance del piloto.

## Prompt para el siguiente chat

```text
Asume la coordinación técnica del siguiente hito de /home/javier/proyectos/multimedia-privado con Javier como propietario. Usa GPT-6.2 Sol y razonamiento xhigh. Lee AGENTS.md, docs/relevo.md y docs/plan.md. Contrasta la rama, el entorno y el modelo con make estado, make estado-h3, make estado-h4 y make modelo, y comprueba el modelo del chat.

H5 se cerró con el ensayo privado validado. Moonfin funciona por HTTPS con Tailscale y Caddy en los dos dispositivos de Javier. La restauración, la adquisición de Sintel y Pioneer One, la reanudación del móvil al ordenador y la revocación ya están acreditadas. Javier conserva la decisión sobre nuevas invitaciones, fuentes y apertura del piloto.

Presenta a Javier una primera ampliación del catálogo privado. Prioriza colecciones amplias de películas y series del inventario de H5. Verifica por edición la licencia, la procedencia y la correspondencia con Seerr y Sonarr o Radarr. Registra el identificador de catálogo, autor, URL, licencia, atribución, tamaño y pistas. Para el lote acordado, deja un comando y evidencia de petición, importación y reproducción desde Moonfin en una instancia aislada. Registra las ediciones descartadas por derechos o metadatos y mantén el acceso limitado a los dos dispositivos mientras Javier decide si lo amplía.

Mantén la coordinación en un solo chat durante todo el hito. Al cerrar, actualiza docs/plan.md y docs/relevo.md, guarda el cierre en Git, verifica el prompt con make relevo y pega su texto completo en tu respuesta final.
```
